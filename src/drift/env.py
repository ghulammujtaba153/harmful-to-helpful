"""Environment wrapper that shows the agent a drifted grammar.

The agent sees observations and admissible commands rendered in `grammar` and must type
commands in it. Each command is parsed back to the canonical command before `env.step`.
A command that is not valid in the drifted grammar (including the *canonical* form of a
drifted command) is sent as an invalid string, so the game rejects it.
"""
from __future__ import annotations

from dataclasses import replace

from agent.envs import Observation
from drift.grammar import Grammar

INVALID_PREFIX = "__invalid__ "


class DriftEnv:
    def __init__(self, env, grammar: Grammar):
        self.env, self.grammar = env, grammar
        self.last_canonical: str | None = None

    def list_games(self, *a, **kw):
        return self.env.list_games(*a, **kw)

    def _view(self, obs: Observation) -> Observation:
        g = self.grammar
        return replace(obs, text=g.render_text(obs.text),
                       admissible=[g.render(c) for c in obs.admissible],
                       task=g.render_text(obs.task))

    def reset(self, game_id: str) -> Observation:
        return self._view(self.env.reset(game_id))

    def step(self, action: str) -> Observation:
        canon = self.grammar.parse(action)
        self.last_canonical = canon
        return self._view(self.env.step(canon if canon is not None else INVALID_PREFIX + action))
