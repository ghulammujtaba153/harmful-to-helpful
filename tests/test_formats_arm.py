import json

from agent.agent import FORMATS_PROMPT_HASH, run_episode
from agent.envs import MockEnv
from agent.llm import LLMReply
from runner.main import command_formats, prompt_hash, run
from tests.mock_llm import MockLLMServer


class LLM:
    def __init__(self):
        self.prompts = []

    def chat(self, messages, seed=None):
        self.prompts.append(messages)
        return LLMReply("Think: x\nAction: look", 5, 2)


def test_formats_prompt_hides_admissible_list():
    cfg = {"env": {"type": "mock", "action_view": "formats"}}
    fm = command_formats(cfg)
    assert "move X to Y" in fm and "go to X" in fm and "help" not in fm
    env, llm = MockEnv(n_games=6), LLM()
    run_episode(env, env.list_games("dev")[0], llm, max_steps=1, seed=0, command_formats=fm)
    sys_msg, user = llm.prompts[0][0]["content"], llm.prompts[0][1]["content"]
    assert "- move X to Y" in user and "go to countertop 1" not in user and "command formats" in sys_msg
    assert prompt_hash(cfg) == FORMATS_PROMPT_HASH
    assert command_formats({"env": {"type": "mock"}}) is None


def test_formats_follow_drifted_grammar():
    from drift.grammar import make_grammar
    cfg = {"env": {"type": "mock", "action_view": "formats"}, "drift": {"env": "medium", "seed": 0}}
    g = make_grammar("medium", 0)
    assert g.templates["move"].format(a="X", b="Y") in command_formats(cfg)


def test_runner_with_formats_arm(tmp_path):
    with MockLLMServer(invalid_rate=0.1) as s:
        cfg = {"run_name": "fmt", "model": {"name": "mock", "base_url": s.base_url, "server": "mock"},
               "env": {"type": "mock", "n_games": 6, "max_steps": 4, "action_view": "formats"},
               "splits": {"dev": {"n": 3}}, "conditions": ["no_memory"], "seeds": [0],
               "checkpoint": {"backend": "local", "local_root": str(tmp_path / "r"), "upload_interval_s": 0}}
        assert run(cfg, tmp_path / "l") == "COMPLETE 3/3"
    rows = [json.loads(l) for l in open(tmp_path / "r/runs/fmt/results.jsonl")]
    assert {r["prompt_hash"] for r in rows} == {FORMATS_PROMPT_HASH}


# --- D3: formats + one fixed few-shot example per task type --------------------------------
def test_alf_task_type():
    from agent.agent import alf_task_type
    assert alf_task_type("valid_unseen/pick_two_obj_and_place-Book-None-Bed-304/trial_T1") == "pick_two_obj_and_place"
    assert alf_task_type("dev/clean-000") == "clean"


def test_fewshot_example_in_prompt():
    env, llm = MockEnv(n_games=6), LLM()
    g = env.list_games("dev")[0]                         # dev/clean-000
    fm = command_formats({"env": {"type": "mock", "action_view": "formats"}})
    run_episode(env, g, llm, max_steps=1, seed=0, command_formats=fm,
                fewshot={"clean": "EXAMPLE-CLEAN", "cool": "EXAMPLE-COOL"})
    user = llm.prompts[0][1]["content"]
    assert user.startswith("Example of a solved task of the same type:\nEXAMPLE-CLEAN")
    assert "EXAMPLE-COOL" not in user


def test_fewshot_missing_type_raises():
    import pytest
    env, llm = MockEnv(n_games=6), LLM()
    with pytest.raises(KeyError):
        run_episode(env, env.list_games("dev")[0], llm, max_steps=1, seed=0,
                    command_formats=["go to X"], fewshot={"cool": "x"})


def test_fewshot_needs_formats_view(tmp_path):
    import pytest
    from runner.main import load_fewshot
    p = tmp_path / "f.json"
    p.write_text(json.dumps({"examples": {"clean": "x"}}))
    with pytest.raises(ValueError):
        load_fewshot({"env": {"type": "mock", "fewshot": str(p)}})


def test_runner_with_fewshot_arm(tmp_path):
    fs = tmp_path / "fs.json"
    fs.write_text(json.dumps({"examples": {t: f"EX-{t}" for t in ("clean", "cool", "heat", "look", "pick", "pick_two")}}))
    with MockLLMServer(invalid_rate=0.1) as s:
        cfg = {"run_name": "fs", "model": {"name": "mock", "base_url": s.base_url, "server": "mock"},
               "env": {"type": "mock", "n_games": 6, "max_steps": 3, "action_view": "formats",
                       "fewshot": str(fs)},
               "splits": {"dev": {"n": 3}}, "conditions": ["no_memory"], "seeds": [0],
               "checkpoint": {"backend": "local", "local_root": str(tmp_path / "r"), "upload_interval_s": 0}}
        assert run(cfg, tmp_path / "l", code_root=tmp_path) == "COMPLETE 3/3"
    rows = [json.loads(l) for l in open(tmp_path / "r/runs/fs/results.jsonl")]
    h = {r["prompt_hash"] for r in rows}
    assert len(h) == 1 and h != {FORMATS_PROMPT_HASH}


def test_fewshot_file_built_from_train_only():
    d = json.load(open("data/fewshot/alf_fewshot_v1.json", encoding="utf-8"))
    from tools.build_fewshot import ALF_TYPES
    assert set(d["examples"]) == set(ALF_TYPES)
    assert all(s["id"].startswith("train/") for s in d["sources"].values())
    assert not any(" in/on " in e for e in d["examples"].values())   # current wording only


def test_fewshot_rendering_identity_and_drift():
    from drift.grammar import IDENTITY, make_grammar
    from runner.main import render_fewshot
    ex = json.load(open("data/fewshot/alf_fewshot_v1.json", encoding="utf-8"))["examples"]
    assert render_fewshot(ex, IDENTITY) == ex                     # D3 prompt unchanged
    g = make_grammar("high", 0)
    out = render_fewshot(ex, g)
    heat = out["pick_heat_then_place_in_recep"]
    assert "> " + g.templates["move"].format(a=g.render_text("apple 1"), b=g.render_text("fridge 1")) in heat
    for t in out:
        for line in out[t].split("\n"):
            if line.startswith("> "):
                assert g.parse(line[2:]) is not None, line
