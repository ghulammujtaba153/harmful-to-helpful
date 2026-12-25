"""ReAct-style agent loop: think / act, one LLM call per step."""
from __future__ import annotations

import difflib
import hashlib
import re
import time

from .envs import Observation
from .llm import LLMClient

SYSTEM_PROMPT = """You are an agent in a text-based household environment.
Each turn, reply with exactly two lines:
Think: <one short sentence of reasoning>
Action: <one command, copied exactly from the admissible commands>"""

STEP_TEMPLATE = """{memory}Task: {task}
{history}Observation: {obs}

Admissible commands:
{admissible}

What is your next action?"""

# ScienceWorld: too many valid commands to list, so the prompt shows action templates
SCIWORLD_SYSTEM_PROMPT = """You are an agent in a text-based science environment.
Each turn, reply with exactly two lines:
Think: <one short sentence of reasoning>
Action: <one command, built from the action templates with objects you have seen>
Prefer commands from the "Valid commands here" list. Warning: "focus on" ends the task with
failure if you focus on the wrong object, so focus only on exactly the object the task asks for."""

TEMPLATE_STEP = """{memory}Task: {task}
{history}Observation: {obs}

Action templates (OBJ / LOCATION = an object or place you have seen):
{admissible}
{valid}
What is your next action?"""

# Diagnostic arm D1 (ALFWorld): command formats instead of the admissible-command list
FORMATS_SYSTEM_PROMPT = """You are an agent in a text-based household environment.
Each turn, reply with exactly two lines:
Think: <one short sentence of reasoning>
Action: <one command, written exactly in one of the command formats>"""

FORMATS_STEP = """{memory}Task: {task}
{history}Observation: {obs}

Command formats (X, Y = an object or receptacle you have seen, with its number, e.g. "apple 1"):
{admissible}

What is your next action?"""

# Diagnostic arm D3 (ALFWorld): D1 plus one fixed solved train example of the same task type
FEWSHOT_BLOCK = "Example of a solved task of the same type:\n{example}\n\n"
FEWSHOT_BLOCK_HASH = hashlib.sha256(FEWSHOT_BLOCK.encode()).hexdigest()[:12]

PROMPT_HASH = hashlib.sha256((SYSTEM_PROMPT + STEP_TEMPLATE).encode()).hexdigest()[:12]
FORMATS_PROMPT_HASH = hashlib.sha256((FORMATS_SYSTEM_PROMPT + FORMATS_STEP).encode()).hexdigest()[:12]
SCIWORLD_PROMPT_HASH = hashlib.sha256((SCIWORLD_SYSTEM_PROMPT + TEMPLATE_STEP).encode()).hexdigest()[:12]

SCIWORLD_MAX_VALID = 100
SCIWORLD_VALID_HEADER = "\nValid commands here (one-object; combine objects using the templates):\n"
SCIWORLD_CLOSEST = "\nClosest valid commands: "
# the parts of the frozen ScienceWorld prompt that live outside the two templates
SCIWORLD_EXTRA_HASH = hashlib.sha256(
    f"{SCIWORLD_MAX_VALID}|{SCIWORLD_VALID_HEADER}|{SCIWORLD_CLOSEST}".encode()).hexdigest()[:12]
_TWO_ARG = re.compile(r" (?:to|in|on|into|with|and) |^(?:mix|connect|disconnect) ")


def sciworld_valid_view(valid: list[str], k: int = SCIWORLD_MAX_VALID) -> list[str]:
    """ScienceWorld lists 600-1,200 valid commands, mostly two-object combinations. Show the
    one-object commands (sorted, deduplicated, capped); templates cover the rest."""
    one = sorted({v for v in valid if not _TWO_ARG.search(re.sub(r"^(?:go|teleport) to ", "", v))})
    return one[:k]


def closest_valid(action: str, valid: list[str], n: int = 5) -> list[str]:
    return difflib.get_close_matches(action, valid, n=n, cutoff=0.4)


_ACTION_RE = re.compile(r"^\s*action\s*:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)


def parse_action(text: str) -> str:
    """First 'Action:' line, ignoring anything the model invents after an 'Observation:'.

    Falls back to the first non-empty line that is not a 'Think:' line.
    """
    text = re.split(r"^\s*observation\s*:", text, maxsplit=1, flags=re.IGNORECASE | re.MULTILINE)[0]
    found = _ACTION_RE.findall(text)
    lines = [l for l in text.splitlines() if l.strip() and not re.match(r"\s*think\s*:", l, re.IGNORECASE)]
    raw = found[0] if found else (lines[0] if lines else "")
    raw = raw.strip().strip("`'\"").strip()
    raw = re.sub(r"^>\s*", "", raw)
    return re.sub(r"\s+", " ", raw.rstrip(".")).lower()


def alf_task_type(game_id: str) -> str:
    """'valid_unseen/pick_and_place_simple-Mug-None-Shelf-1/trial_x' -> 'pick_and_place_simple'."""
    parts = game_id.split("/")
    return (parts[1] if len(parts) > 1 else parts[0]).split("-")[0]


def run_episode(
    env,
    game_id: str,
    llm: LLMClient,
    max_steps: int,
    seed: int,
    condition=None,
    history_window: int = 30,
    log_admissible: bool = False,
    command_formats: list[str] | None = None,
    fewshot: dict[str, str] | None = None,
) -> dict:
    """Play one game. `condition.prepare` sees the first observation (retrieval key)."""
    t0 = time.monotonic()
    obs: Observation = env.reset(game_id)
    task = obs.task
    mem = condition.prepare(game_id, obs.text, task, admissible=obs.admissible) if condition is not None else None
    memory_text = mem.text if mem else ""
    example = ""
    if fewshot:
        ttype = alf_task_type(game_id)
        if ttype not in fewshot:
            raise KeyError(f"no few-shot example for task type {ttype!r}")
        example = FEWSHOT_BLOCK.format(example=fewshot[ttype])
    steps: list[dict] = []
    tokens_in = tokens_out = calls = invalid = 0
    won = False
    for step in range(max_steps):
        hist = "".join(
            f"Observation: {s['obs']}\nAction: {s['action']}\n" for s in steps[-history_window:]
        )
        templated = bool(obs.action_templates)
        shown_obs = obs.text
        fmt = dict(
            memory=f"Relevant past experience:\n{memory_text}\n\n" if memory_text else "",
            task=task,
            history=hist,
            admissible="\n".join(f"- {a}" for a in (obs.action_templates if templated else obs.admissible)),
        )
        if templated:
            if steps and steps[-1]["rejected"]:
                near = closest_valid(steps[-1]["action"], obs.admissible)
                if near:
                    shown_obs += SCIWORLD_CLOSEST + "; ".join(near)
            view = sciworld_valid_view(obs.admissible)
            fmt["valid"] = (SCIWORLD_VALID_HEADER + "\n".join(f"- {v}" for v in view) + "\n") if view else ""
        if command_formats and not templated:      # D1: formats only, no admissible list
            fmt["admissible"] = "\n".join(f"- {f}" for f in command_formats)
            prompt, system = example + FORMATS_STEP.format(obs=shown_obs, **fmt), FORMATS_SYSTEM_PROMPT
        else:
            prompt = (TEMPLATE_STEP if templated else STEP_TEMPLATE).format(obs=shown_obs, **fmt)
            system = SCIWORLD_SYSTEM_PROMPT if templated else SYSTEM_PROMPT
        reply = llm.chat(
            [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            seed=(seed * 1_000_003 + step) % 2**31,
        )
        calls += 1
        tokens_in += reply.prompt_tokens
        tokens_out += reply.completion_tokens
        action = parse_action(reply.text)
        was_admissible = action in obs.admissible if obs.admissible else None
        prev_obs, prev_adm = obs.text, obs.admissible
        obs = env.step(action)
        rejected = obs.rejected
        invalid += int(rejected)
        steps.append({
            "step": step, "obs": prev_obs, "raw": reply.text, "action": action,
            "admissible": was_admissible, "rejected": rejected, "next_obs": obs.text,
            **({"admissible_list": list(prev_adm)} if log_admissible else {}),
        })
        if obs.won:
            won = True
            break
        if obs.done:
            break
    return {
        "success": won,
        "steps": len(steps),
        "invalid_actions": invalid,
        "invalid_rate": invalid / len(steps) if steps else 0.0,
        "prompt_tokens": tokens_in,
        "completion_tokens": tokens_out,
        "llm_calls": calls + (mem.extra_llm_calls if mem else 0),
        "extra_tokens": mem.extra_tokens if mem else 0,
        "memory_ids": mem.memory_ids if mem else [],
        "intervention": mem.intervention if mem else "none",
        "memory_stats": mem.stats if mem else {},
        "wall_time_s": round(time.monotonic() - t0, 3),
        "task": task,
        "score": obs.score,
        "n_valid_last": len(obs.admissible),
        "transcript": steps,
    }
