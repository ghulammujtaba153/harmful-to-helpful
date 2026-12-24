import pytest

from agent.agent import run_episode
from agent.envs import MockEnv
from agent.llm import LLMReply
from drift.grammar import IDENTITY, make_grammar
from drift.mfr import align, learn_new, old_stats
from memory.bank import (LeakageError, game_key, Memory, MemoryBank, Retriever, add_scripts, build_from_run,
                         render_memory)
from memory.conditions import MemoryCondition
from memory.embed import HashEmbedder


def scripted_run(split="train", n=6, fail_every=3):
    """Play MockEnv games with a scripted policy; record results/trajectories like the runner."""
    env, results, trajs = MockEnv(n_games=n * 3), [], []
    for i, game in enumerate(env.list_games(split, n=n)):
        o = env.reset(game)
        plan = [f"go to {env._src}", "dance", f"take {env._obj} from {env._src}", f"go to {env._dst}",
                f"move {env._obj} to {env._dst}"]
        if i % fail_every == fail_every - 1:
            plan = plan[:2]
        tr = []
        for k, a in enumerate(plan):
            prev = o.text
            o = env.step(a)
            tr.append({"step": k, "obs": prev, "raw": f"Think: step {k}\nAction: {a}", "action": a,
                       "rejected": o.rejected, "next_obs": o.text})
        eid = f"{split}|{game}|no_memory|s0"
        results.append({"episode_id": eid, "game": game, "condition": "no_memory", "success": o.won,
                        "steps": len(tr), "task": env.task, "model": "mock"})
        trajs.append({"episode_id": eid, "transcript": tr})
    return results, trajs


@pytest.fixture
def bank():
    return build_from_run(*scripted_run())


def test_build_keeps_successful_train_games_without_rejected_steps(bank):
    res, _ = scripted_run()
    assert len(bank) == sum(r["success"] for r in res) == 4
    m = bank.memories[0]
    assert [s["action"] for s in m.steps][0].startswith("go to") and all(s["action"] != "dance" for s in m.steps)
    assert m.meta["rejected_removed"] == 1 and m.steps[0]["think"] == "step 0"
    assert m.first_obs.startswith("You are in the middle of a room")


def test_build_ignores_non_train_episodes():
    assert len(build_from_run(*scripted_run(split="dev"))) == 0


def test_leakage_guards(bank):
    with pytest.raises(LeakageError):
        bank.add(Memory("x", "valid_seen/a/b", "t", "o", []))
    train_game = bank.memories[0].source_game
    eval_twin = "valid_seen/" + train_game.split("/", 1)[1]
    with pytest.raises(LeakageError):
        bank.check_no_leak(["valid_seen/other", eval_twin])
    dev = MockEnv(n_games=18).list_games("dev")       # mock ids repeat across splits
    with pytest.raises(LeakageError):
        bank.check_no_leak(dev)
    bank.check_no_leak([g for g in dev if game_key(g) not in bank.source_keys])
    cond = MemoryCondition("raw", bank, Retriever(bank, HashEmbedder()))
    with pytest.raises(LeakageError):
        cond.prepare(eval_twin, "obs", "task")


def test_save_load_round_trip(bank, tmp_path):
    p = tmp_path / "bank.jsonl"
    bank.save(str(p))
    again = MemoryBank.load(str(p))
    assert [m.__dict__ for m in again.memories] == [m.__dict__ for m in bank.memories]


def test_legacy_rendering_and_exact_repair(bank):
    leg = bank.rendered_in(make_grammar("legacy"))
    acts = [s["action"] for s in leg.memories[0].steps]
    assert any(" in/on " in a for a in acts) and not any(a.startswith("move ") for a in acts)
    cond = MemoryCondition("exact", leg, Retriever(leg, HashEmbedder()), repair="exact", g_env=IDENTITY)
    ctx = cond.prepare("dev/x-999", "obs", leg.memories[0].task)
    assert "> move " in ctx.text and "in/on" not in ctx.text and ctx.stats["unmapped"] == 0
    raw = MemoryCondition("raw", leg, Retriever(leg, HashEmbedder()))
    assert "in/on" in raw.prepare("dev/x-999", "obs", leg.memories[0].task).text


def test_retrieval_picks_most_similar_task(bank):
    r = Retriever(bank, HashEmbedder())
    for m in bank.memories:
        top, score = r.top_k(m.task, 1)[0]
        assert top.task == m.task and score > 0.99
    assert len(r.top_k("anything", 3)) == 3


def test_exact_repair_with_entity_renames(bank):
    g = make_grammar("high", 0)
    cond = MemoryCondition("exact", bank, Retriever(bank, HashEmbedder()), repair="exact", g_env=g)
    m = bank.memories[0]
    ctx = cond.prepare("dev/x-999", "obs", m.task)
    for s in m.steps:
        assert g.render(s["action"]) in ctx.text


def test_mfr_repair_from_logs(bank):
    g = make_grammar("medium", 1)
    logs = []
    env = MockEnv(n_games=30)
    for game in env.list_games("train", n=12):
        o = env.reset(game)
        for a in [f"go to {env._src}", f"take {env._obj} from {env._src}", f"go to {env._dst}"]:
            logs.append((g.render_text(o.text), [g.render(c) for c in o.admissible]))
            o = env.step(a)
        logs.append((g.render_text(o.text), [g.render(c) for c in o.admissible]))
    acts = [s["action"] for m in bank.memories for s in m.steps]
    inf = align(old_stats(acts, IDENTITY), learn_new(logs), IDENTITY)
    cond = MemoryCondition("mfr", bank, Retriever(bank, HashEmbedder()), repair="mfr", g_env=g,
                           inferred_map=inf)
    m = bank.memories[0]
    ctx = cond.prepare("dev/x-999", "obs", m.task)
    for s in m.steps:
        if s["action"].split()[0] in ("go", "take", "move"):
            assert g.render(s["action"]) in ctx.text or ctx.stats["unmapped"] > 0


def test_grounding_changes_instances_and_drops_absent_types(bank):
    m = bank.memories[0]
    cond = MemoryCondition("ground", bank, Retriever(bank, HashEmbedder()), ground="deterministic")
    obj_type = m.steps[1]["action"].split()[1]
    src_type = m.steps[0]["action"].split()[2]
    obs = f"You see a {src_type} 2."
    ctx = cond.prepare("dev/x-999", obs, m.task, admissible=[f"take {obj_type} 3 from {src_type} 2"])
    assert f"go to {src_type} 2" in ctx.text and f"take {obj_type} 3 from {src_type} 2" in ctx.text
    assert ctx.stats["ground_changed"] >= 2 and ctx.stats["ground_dropped"] >= 1


class FakeLLM:
    def __init__(self, text="Think: x\nAction: look"):
        self.text, self.prompts = text, []

    def chat(self, messages, seed=None):
        self.prompts.append(messages)
        return LLMReply(self.text, 50, 10)


def test_scripts_and_formats(bank):
    with pytest.raises(ValueError):
        render_memory("t", [], None, "script")
    cost = add_scripts(bank, FakeLLM("1. go to the place\n2. take it"))
    assert cost == {"calls": 4, "prompt_tokens": 200, "completion_tokens": 40}
    m = bank.memories[0]
    assert render_memory(m.task, m.steps, m.script, "script").endswith("2. take it")
    proc = render_memory(m.task, m.steps, m.script, "proceduralization")
    assert "1. go to the place" in proc and "> go to" in proc


def test_agent_gets_memory_and_logs_stats(bank):
    cond = MemoryCondition("raw", bank, Retriever(bank, HashEmbedder()), top_k=2)
    llm, env = FakeLLM(), MockEnv(n_games=18)
    game = next(g for g in env.list_games("dev") if game_key(g) not in bank.source_keys)
    out = run_episode(env, game, llm, max_steps=2, seed=0, condition=cond)
    user = llm.prompts[0][1]["content"]
    assert user.startswith("Relevant past experience:\nTask: ") and "> go to" in user
    assert len(out["memory_ids"]) == 2 and out["memory_stats"]["memory_actions"] > 0
    assert out["intervention"] == "repair=none,ground=none"


def test_ollama_embedder_request(monkeypatch):
    from memory import embed
    sent = {}

    class R:
        def raise_for_status(self):
            pass

        def json(self):
            return {"embeddings": [[3.0, 4.0]] * len(sent["json"]["input"])}

    def post(url, json, timeout):
        sent.update(url=url, json=json)
        return R()
    monkeypatch.setattr(embed.requests, "post", post)
    e = embed.make_embedder({"type": "ollama", "base_url": "http://h:11434/v1",
                             "model": "nomic-embed-text:v1.5", "prefix": "search_query: "})
    assert e.embed(["put a mug in sink"]) == [[0.6, 0.8]]
    assert sent["url"] == "http://h:11434/api/embed"
    assert sent["json"]["input"] == ["search_query: put a mug in sink"]


def test_ollama_embedder_batches_and_retries(monkeypatch):
    from memory import embed
    calls = []

    class R:
        def __init__(self, n):
            self.n = n

        def raise_for_status(self):
            pass

        def json(self):
            return {"embeddings": [[1.0, 0.0]] * self.n}

    def post(url, json, timeout):
        calls.append(len(json["input"]))
        if len(calls) == 1:
            raise embed.requests.Timeout("model loading")
        return R(len(json["input"]))
    monkeypatch.setattr(embed.requests, "post", post)
    monkeypatch.setattr(embed.time, "sleep", lambda s: None)
    e = embed.OllamaEmbedder("http://h:11434/v1", "m", batch=16)
    assert len(e.embed(["t"] * 40)) == 40
    assert calls == [16, 16, 16, 8]
