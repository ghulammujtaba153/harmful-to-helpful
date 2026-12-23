"""Environment wrappers with one interface:

    env.list_games(split, n=None, stratify=True, offset=0) -> list[str]   (stable game ids)
    env.reset(game_id) -> Observation
    env.step(action)   -> Observation

`MockEnv` runs anywhere (tests, laptop). `AlfWorldEnv` needs `alfworld==0.4.2`
and its data (Linux / Kaggle only; TextWorld does not run on Windows).
"""
from __future__ import annotations

import glob
import hashlib
import os
import re
from collections import defaultdict
from dataclasses import dataclass, field

REJECTED_OBS = "Nothing happens."
# ScienceWorld's reply to a command it cannot parse
REJECTED_TEXTS = {REJECTED_OBS, "No known action matches that input."}


@dataclass
class Observation:
    text: str
    admissible: list[str] = field(default_factory=list)
    done: bool = False
    won: bool = False
    task: str = ""
    action_templates: list[str] = field(default_factory=list)  # shown instead of a huge admissible list
    score: float | None = None                                  # ScienceWorld partial score, 0-100

    @property
    def rejected(self) -> bool:
        return self.text.strip() in REJECTED_TEXTS


def stratified(games_by_type: dict[str, list[str]], n: int | None, offset: int = 0) -> list[str]:
    """Round-robin over task types in a fixed order, so any prefix is balanced."""
    types = sorted(games_by_type)
    pools = {t: sorted(games_by_type[t]) for t in types}
    order, i = [], 0
    while any(i < len(pools[t]) for t in types):
        order += [pools[t][i] for t in types if i < len(pools[t])]
        i += 1
    order = order[offset:]
    return order if n is None else order[:n]


# --------------------------------------------------------------------------- mock


class MockEnv:
    """Deterministic toy household: put the target object on the target receptacle."""

    TYPES = ["clean", "cool", "heat", "look", "pick", "pick_two"]
    OBJECTS = ["apple", "mug", "book", "knife", "plate", "towel"]
    RECEPS = ["countertop", "shelf", "drawer", "fridge", "sinkbasin", "desk"]

    def __init__(self, n_games: int = 24, max_steps: int = 50, fail_reset: bool = False,
                 die_on_reset: bool = False):
        self.n_games, self.max_steps = n_games, max_steps
        self.fail_reset, self.die_on_reset = fail_reset, die_on_reset  # test hooks
        self._game: str | None = None

    def list_games(self, split: str, n: int | None = None, stratify: bool = True, offset: int = 0):
        by_type = defaultdict(list)
        for i in range(self.n_games):
            by_type[self.TYPES[i % len(self.TYPES)]].append(f"{split}/{self.TYPES[i % len(self.TYPES)]}-{i:03d}")
        if stratify:
            return stratified(by_type, n, offset)
        flat = sorted(g for v in by_type.values() for g in v)[offset:]
        return flat if n is None else flat[:n]

    def _h(self, *parts) -> int:
        return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest(), 16)

    def reset(self, game_id: str) -> Observation:
        if self.die_on_reset:
            os._exit(3)  # simulate a worker process crashing hard
        if self.fail_reset:
            raise RuntimeError("mock reset failure")
        self._game, self._steps, self._holding, self._at = game_id, 0, False, None
        h = self._h(game_id)
        self._obj = f"{self.OBJECTS[h % 6]} 1"
        self._src = f"{self.RECEPS[(h // 6) % 6]} 1"
        self._dst = f"{self.RECEPS[((h // 36) % 5 + 1 + (h // 6) % 6) % 6]} 1"
        self.task = f"put a {self._obj[:-2]} in {self._dst[:-2]}."
        text = (
            f"You are in the middle of a room. Looking quickly around you, you see a "
            f"{', a '.join(r + ' 1' for r in self.RECEPS)}.\n\nYour task is to: {self.task}"
        )
        return Observation(text, self._admissible(), task=self.task)

    def _admissible(self) -> list[str]:
        cmds = [f"go to {r} 1" for r in self.RECEPS] + ["look", "inventory"]
        if self._at == self._src and not self._holding:
            cmds.append(f"take {self._obj} from {self._src}")
        if self._holding and self._at:
            cmds.append(f"move {self._obj} to {self._at}")
        return sorted(cmds)

    def step(self, action: str) -> Observation:
        assert self._game is not None, "reset() first"
        self._steps += 1
        a = action.strip().lower()
        if a not in self._admissible():
            text = REJECTED_OBS
        elif a.startswith("go to "):
            self._at = a[6:]
            sees = f"a {self._obj}" if self._at == self._src and not self._holding else "nothing"
            text = f"You arrive at {self._at}. On the {self._at}, you see {sees}."
        elif a.startswith("take "):
            self._holding, text = True, f"You pick up the {self._obj} from the {self._src}."
        elif a.startswith("move "):
            self._holding = False
            text = f"You move the {self._obj} to the {self._at}."
            if self._at == self._dst:
                return Observation(text, [], done=True, won=True, task=self.task)
        else:
            text = "You look around." if a == "look" else "You are carrying nothing."
        done = self._steps >= self.max_steps
        return Observation(text, self._admissible(), done=done, task=self.task)


# --------------------------------------------------------------------------- alfworld

ALFWORLD_SPLITS = {
    "train": "train",
    "dev": "valid_seen",  # eval_in_distribution, 140 games
    "test": "valid_unseen",  # eval_out_of_distribution, 134 games
}
TASK_TYPE_RE = re.compile(r"^(pick_and_place_simple|look_at_obj_in_light|pick_clean_then_place_in_recep|"
                          r"pick_heat_then_place_in_recep|pick_cool_then_place_in_recep|pick_two_obj_and_place)")


class AlfWorldEnv:
    """One TextWorld env per game file, so any game can be played by id (needed for resume).

    UNTESTED LOCALLY: validate with the Kaggle smoke run before trusting it.
    Data: `python -m agent.alfworld_data` (text-only subset of `alfworld-download`).
    """

    def __init__(self, max_steps: int = 50, data_dir: str | None = None):
        self.max_steps = max_steps
        self.data_dir = data_dir or os.environ.get("ALFWORLD_DATA") or os.path.expanduser("~/.cache/alfworld")
        self._env = None
        self._root_cache: str | None = None

    def _root(self) -> str:
        """The tw-pddl zip may unpack as json_2.1.1/ or json_2.1.2/; use whichever has games.

        Found once and cached: it scans the whole data folder, and it is called per game.
        """
        if self._root_cache:
            return self._root_cache
        for name in ("json_2.1.1", "json_2.1.2"):
            root = os.path.join(self.data_dir, name)
            if next(glob.iglob(os.path.join(root, "*", "*", "*", "game.tw-pddl")), None):
                self._root_cache = root
                return root
        raise FileNotFoundError(f"no ALFWorld game.tw-pddl files under {self.data_dir}; "
                                "run `python -m agent.alfworld_data`")

    def _game_files(self, split: str) -> list[str]:
        files = sorted(glob.glob(os.path.join(self._root(), ALFWORLD_SPLITS[split], "*", "*", "game.tw-pddl")))
        if not files:
            raise FileNotFoundError(f"no ALFWorld games for split {split!r} under {self._root()}")
        return files

    def _game_id(self, path: str) -> str:
        return os.path.relpath(os.path.dirname(path), self._root()).replace(os.sep, "/")

    def list_games(self, split: str, n: int | None = None, stratify: bool = True, offset: int = 0):
        by_type = defaultdict(list)
        for f in self._game_files(split):
            gid = self._game_id(f)
            m = TASK_TYPE_RE.match(gid.split("/")[1])
            by_type[m.group(1) if m else "other"].append(gid)
        if stratify:
            return stratified(by_type, n, offset)
        flat = sorted(g for v in by_type.values() for g in v)[offset:]
        return flat if n is None else flat[:n]

    def reset(self, game_id: str) -> Observation:
        import textworld
        import textworld.gym
        from alfworld.agents.environment.alfred_tw_env import AlfredDemangler, AlfredInfos

        if self._env is not None:
            self._env.close()
        path = os.path.join(self._root(), game_id, "game.tw-pddl")
        infos = textworld.EnvInfos(won=True, admissible_commands=True, extras=["gamefile"])
        env_id = textworld.gym.register_game(
            path, infos, max_episode_steps=self.max_steps, wrappers=[AlfredDemangler(), AlfredInfos]
        )
        self._env = textworld.gym.make(env_id)
        obs, info = self._env.reset()
        text = _one(obs)
        text = text.split("\n\n", 1)[-1] if "-= Welcome" in text else text
        task = text.split("Your task is to:")[-1].strip() if "Your task is to:" in text else ""
        return Observation(text, list(_one_list(info["admissible_commands"])), task=task)

    def step(self, action: str) -> Observation:
        obs, _score, done, info = self._env.step(action)
        return Observation(
            _one(obs),
            list(_one_list(info["admissible_commands"])),
            done=bool(_one(done)),
            won=bool(_one(info["won"])),
        )


def _one(x):
    """Unbatch a scalar or string: TextWorld returns 1-tuples when batched."""
    return x[0] if isinstance(x, (list, tuple)) else x


def _one_list(x):
    """Unbatch a list of strings: batched gives [[...]], plain gives [...]."""
    return x[0] if x and isinstance(x[0], (list, tuple)) else x


# --------------------------------------------------------------------------- scienceworld

SCIWORLD_SPLITS = {"train": "train", "dev": "dev", "test": "test"}


class ScienceWorldEnv:
    """ScienceWorld 1.2.x (needs Java). Game id = '<split>/<task name>/<variation>'.

    Success = score 100. The admissible list (`info['valid']`) can hold thousands of
    commands, so observations also carry the action templates for the prompt.
    UNTESTED LOCALLY: validated by the Kaggle feasibility run.
    """

    def __init__(self, max_steps: int = 40, simplification: str = "easy"):
        from scienceworld import ScienceWorldEnv as _SW
        self.max_steps, self.simplification = max_steps, simplification
        self._env = _SW("", envStepLimit=max_steps + 5)
        self._steps = 0

    def _variations(self, task: str, split: str) -> list[int]:
        self._env.load(task, 0, self.simplification)
        return {"train": self._env.get_variations_train, "dev": self._env.get_variations_dev,
                "test": self._env.get_variations_test}[SCIWORLD_SPLITS[split]]()

    def list_games(self, split: str, n: int | None = None, stratify: bool = True, offset: int = 0):
        by_type = {t: [f"{split}/{t}/{v}" for v in self._variations(t, split)]
                   for t in self._env.get_task_names()}
        if stratify:
            return stratified(by_type, n, offset)
        flat = sorted(g for v in by_type.values() for g in v)[offset:]
        return flat if n is None else flat[:n]

    def _obs(self, text, info, done=False) -> Observation:
        score = float(info.get("score", 0))
        return Observation(text, list(info.get("valid", [])), done=done, won=score >= 100,
                           task=info.get("taskDesc", ""), score=score,
                           action_templates=list(self._templates))

    def reset(self, game_id: str) -> Observation:
        _split, task, var = game_id.split("/")
        self._env.load(task, int(var), self.simplification)
        self._templates = self._env.get_possible_actions()
        self._steps = 0
        text, info = self._env.reset()
        return self._obs(text, info)

    def step(self, action: str) -> Observation:
        self._steps += 1
        text, _reward, done, info = self._env.step(action)
        return self._obs(text, info, done=bool(done) or self._steps >= self.max_steps)


def make_env(cfg: dict):
    kind = cfg.get("type", "alfworld")
    if kind == "mock":
        return MockEnv(n_games=cfg.get("n_games", 24), max_steps=cfg.get("max_steps", 50),
                       fail_reset=cfg.get("fail_reset", False), die_on_reset=cfg.get("die_on_reset", False))
    if kind == "alfworld":
        return AlfWorldEnv(max_steps=cfg.get("max_steps", 50), data_dir=cfg.get("data_dir"))
    if kind == "scienceworld":
        return ScienceWorldEnv(max_steps=cfg.get("max_steps", 40),
                               simplification=cfg.get("simplification", "easy"))
    raise ValueError(f"unknown env type {kind!r}")
