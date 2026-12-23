"""ScienceWorldEnv wrapper logic against a fake `scienceworld` module (the real one needs Java)."""
import sys
import types

from agent.agent import run_episode
from agent.llm import LLMReply


class _FakeSW:
    def __init__(self, *_a, envStepLimit=100):
        self.task, self.var, self.moves = None, None, 0

    def get_task_names(self):
        return ["boil", "melt", "find-plant"]

    def load(self, task, var, simp=""):
        self.task, self.var = task, var

    def get_variations_train(self):
        return [0, 1, 2]

    def get_variations_dev(self):
        return [3]

    def get_variations_test(self):
        return [4]

    def get_possible_actions(self):
        return ["open OBJ", "go to LOCATION", "focus on OBJ"]

    def reset(self):
        self.moves = 0
        return "This room is called the kitchen.", self._info(0)

    def _info(self, score):
        return {"score": score, "taskDesc": f"Your task is to {self.task}.",
                "valid": ["open door", "go to hallway", "focus on water"]}

    def step(self, a):
        self.moves += 1
        if a == "focus on water":
            return "You focus on the water.", 100, True, self._info(100)
        if a in self._info(0)["valid"]:
            return "OK.", 0, False, self._info(10)
        return "No known action matches that input.", 0, False, self._info(0)


def _env(monkeypatch):
    mod = types.ModuleType("scienceworld")
    mod.ScienceWorldEnv = _FakeSW
    monkeypatch.setitem(sys.modules, "scienceworld", mod)
    from agent.envs import make_env
    return make_env({"type": "scienceworld", "max_steps": 5})


def test_list_and_reset(monkeypatch):
    env = _env(monkeypatch)
    games = env.list_games("train", n=4)
    assert games[:3] == ["train/boil/0", "train/find-plant/0", "train/melt/0"] and len(games) == 4
    o = env.reset("train/melt/1")
    assert o.task == "Your task is to melt." and o.action_templates and o.score == 0


def test_rejection_and_win(monkeypatch):
    env = _env(monkeypatch)
    env.reset("train/boil/0")
    assert env.step("dance").rejected
    o = env.step("focus on water")
    assert o.won and o.score == 100


class _LLM:
    def __init__(self):
        self.prompts = []

    def chat(self, messages, seed=None):
        self.prompts.append(messages)
        return LLMReply("Think: x\nAction: focus on water", 10, 5)


def test_agent_shows_templates_not_valid_list(monkeypatch):
    env, llm = _env(monkeypatch), _LLM()
    out = run_episode(env, "train/boil/0", llm, max_steps=5, seed=0, condition=None)
    sys_msg, user = llm.prompts[0][0]["content"], llm.prompts[0][1]["content"]
    assert "science environment" in sys_msg and "go to LOCATION" in user and "- go to hallway" in user
    assert out["success"] and out["score"] == 100


def test_valid_view_and_rejection_hint(monkeypatch):
    from agent.agent import closest_valid, sciworld_valid_view
    v = ["pick up metal pot", "move metal pot to stove", "open cupboard", "mix cup and pot", "pick up metal pot"]
    assert sciworld_valid_view(v) == ["open cupboard", "pick up metal pot"]
    assert closest_valid("take metal pot", v)[0] == "pick up metal pot"

    class Seq(_LLM):
        def chat(self, messages, seed=None):
            self.prompts.append(messages)
            return LLMReply("Action: " + ("opn the door" if len(self.prompts) == 1 else "focus on water"), 1, 1)
    env, llm = _env(monkeypatch), Seq()
    run_episode(env, "train/boil/0", llm, max_steps=5, seed=0, condition=None)
    first, second = llm.prompts[0][1]["content"], llm.prompts[1][1]["content"]
    assert "Valid commands here" in first and "- go to hallway" in first
    assert "Closest valid commands" in second and "wrong object" in llm.prompts[0][0]["content"]
