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
