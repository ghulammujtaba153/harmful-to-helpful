"""MFR: map-free repair of memory actions under interface drift (docs/method.md §3).

The rewrite map from the memory's grammar (G_old, known: memories store the grammar they
were written in) to the environment's current grammar (G_new, unknown) is *induced*:

1. `learn_new(logs)` abstracts admissible commands seen in the drifted environment
   (unlabelled no-memory logs, e.g. tuning-game episodes) into templates with positional
   slots, and records which entity types fill each slot.
2. `old_stats(actions, g_old)` does the same for memory actions, using G_old.
3. `align(old, new)` scores every (old template, new template, slot order) by
   lexical overlap of the fixed words and similarity of slot-filler types, and solves a
   one-to-one assignment. Pairs below `tau` are left unmapped.
4. `InferredMap.rewrite(action)` rewrites a memory action, or returns None (unmapped).

No ground truth is used; `evaluate(inferred, g_new)` compares against it afterwards.
"""
from __future__ import annotations

import itertools
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from drift.grammar import CANONICAL, Grammar

MENTION = re.compile(r"\b(?:a|an|the) ([a-z][a-z\-]*(?: [a-z][a-z\-]*)*? \d+)\b")
STOP = {"a", "an", "the"}


def entity_types(text: str) -> set[str]:
    """Entity types mentioned in an observation ('a countertop 1' -> 'countertop')."""
    return {m.group(1).rsplit(" ", 1)[0] for m in MENTION.finditer(text.lower())}


def abstract(cmd: str, types: set[str]) -> tuple[str, list[str]]:
    """'from worktop 1 take apple 1' -> ('from {0} take {1}', ['worktop', 'apple']).
    An entity is a known type (longest match) or, failing that, one word, before a number."""
    toks = cmd.lower().split()
    out, fills, i = [], [], 0
    multi = sorted((t.split() for t in types), key=len, reverse=True)
    while i < len(toks):
        hit = None
        for t in multi:                       # known (possibly multi-word) type + number
            n = len(t)
            if toks[i:i + n] == t and i + n < len(toks) and toks[i + n].isdigit():
                hit = n
                break
        if hit is None and i + 1 < len(toks) and toks[i + 1].isdigit() and toks[i].isalpha():
            hit = 1                           # unknown type: one word + number
        if hit:
            out.append("{%d}" % len(fills))
            fills.append(" ".join(toks[i:i + hit]))
            i += hit + 1
        else:
            out.append(toks[i])
            i += 1
    return " ".join(out), fills


@dataclass
class TemplateStats:
    count: int = 0
    slot_types: list[Counter] = field(default_factory=list)

    def add(self, fills: list[str]) -> None:
        self.count += 1
        while len(self.slot_types) < len(fills):
            self.slot_types.append(Counter())
        for c, f in zip(self.slot_types, fills):
            c[f] += 1


def learn_new(logs) -> dict[str, TemplateStats]:
    """logs: iterable of (observation_text, admissible_commands). Types accumulate over
    the log, so entities first seen in earlier observations are recognised later."""
    types: set[str] = set()
    stats: dict[str, TemplateStats] = defaultdict(TemplateStats)
    for text, admissible in logs:
        types |= entity_types(text)
        for cmd in admissible:
            tpl, fills = abstract(cmd, types)
            stats[tpl].add(fills)
    return dict(stats)


def old_stats(actions, g_old: Grammar) -> dict[str, TemplateStats]:
    """Memory actions in G_old -> stats keyed by canonical template id (slots a, b)."""
    stats: dict[str, TemplateStats] = defaultdict(TemplateStats)
    for a in actions:
        canon = g_old.parse(a)
        if canon is None:
            continue
        tid, fills = g_old.split(canon)
        stats[tid].add([fills[k].rsplit(" ", 1)[0] for k in sorted(fills)])
    return dict(stats)


def _words(t: str) -> set[str]:
    return {w for w in re.sub(r"\{\w+\}", " ", t).split() if w not in STOP}


def _lex(a: str, b: str) -> float:
    wa, wb = _words(a), _words(b)
    return len(wa & wb) / len(wa | wb) if wa | wb else 1.0


def _cos(c1: Counter, c2: Counter) -> float:
    keys = set(c1) | set(c2)
    num = sum(c1[k] * c2[k] for k in keys)
    den = math.sqrt(sum(v * v for v in c1.values())) * math.sqrt(sum(v * v for v in c2.values()))
    return num / den if den else 0.0


@dataclass
class InferredMap:
    g_old: Grammar
    templates: dict[str, str]                 # canonical template id -> G_new template ({a},{b})
    scores: dict[str, float]

    def to_json(self) -> str:
        import json
        return json.dumps({"g_old": self.g_old.to_json(), "templates": self.templates,
                           "scores": self.scores}, sort_keys=True)

    @classmethod
    def from_json(cls, s: str) -> "InferredMap":
        import json
        d = json.loads(s)
        return cls(Grammar.from_json(d["g_old"]), d["templates"], d["scores"])

    def rewrite(self, action: str) -> str | None:
        canon = self.g_old.parse(action)
        if canon is None:
            return None
        tid, fills = self.g_old.split(canon)
        tpl = self.templates.get(tid)
        return None if tpl is None else tpl.format(**fills)


def _old_surface(tid: str, g_old: Grammar) -> str:
    return g_old.templates[tid]


def align(old: dict[str, TemplateStats], new: dict[str, TemplateStats], g_old: Grammar,
          tau: float = 0.35, w_lex: float = 0.5) -> InferredMap:
    """One-to-one assignment of old template ids to new templates (exhaustive over
    candidates of equal slot count; greedy by score, which is exact for disjoint
    slot-count groups of this size)."""
    cands = []
    for tid, so in old.items():
        n_slots = CANONICAL[tid].count("{")
        for tn, sn in new.items():
            if tn.count("{") != n_slots:
                continue
            best = None
            for perm in itertools.permutations(range(n_slots)):
                lex = _lex(_old_surface(tid, g_old), tn)
                if n_slots == 0:      # no slot evidence: words only (abstain if none shared)
                    s = lex
                else:
                    typ = sum(_cos(so.slot_types[i], sn.slot_types[p])
                              for i, p in enumerate(perm)) / n_slots
                    s = w_lex * lex + (1 - w_lex) * typ
                if best is None or s > best[0]:
                    best = (s, perm)
            cands.append((best[0], tid, tn, best[1]))
    cands.sort(key=lambda x: -x[0])
    used_old, used_new, templates, scores = set(), set(), {}, {}
    for s, tid, tn, perm in cands:
        if s < tau or tid in used_old or tn in used_new:
            continue
        names = "ab"
        # new slot position p is filled by old slot i where perm[i] == p
        fmt = tn
        for i, p in enumerate(perm):
            fmt = fmt.replace("{%d}" % p, "{" + names[i] + "}")
        templates[tid], scores[tid] = fmt, round(s, 3)
        used_old.add(tid); used_new.add(tn)
    return InferredMap(g_old, templates, scores)


def evaluate(inferred: InferredMap, g_new: Grammar, old_ids) -> dict:
    """Template-level precision/recall of the inferred map against the ground truth."""
    old_ids = sorted(old_ids)
    correct = [t for t in inferred.templates if inferred.templates[t] == g_new.templates[t]]
    p = len(correct) / len(inferred.templates) if inferred.templates else 1.0
    r = len(correct) / len(old_ids) if old_ids else 1.0
    wrong = {t: (inferred.templates[t], g_new.templates[t])
             for t in inferred.templates if t not in correct}
    return {"precision": round(p, 3), "recall": round(r, 3), "n_mapped": len(inferred.templates),
            "n_old": len(old_ids), "wrong": wrong}


FALLBACK_PROMPT = """An interactive text environment changed its command wording.
Old command templates (slots {{a}}, {{b}}) that we could not match:
{old}
Current command templates seen in the environment (slots {{0}}, {{1}} are positional), with example fillers:
{new}
For each old template, give the current template it most likely became, rewritten with the
old slot names {{a}}/{{b}} in the right positions, or "none". Answer with one line per old
template, exactly: <old template> => <current template or none>"""


def llm_fallback(inferred: InferredMap, old: dict[str, TemplateStats],
                 new: dict[str, TemplateStats], llm, seed: int = 0) -> tuple[InferredMap, dict]:
    """One LLM call proposes mappings for unmapped old templates. A proposal is accepted
    only if (1) its slot set equals the old template's, and (2) with slots made positional
    it is one of the learned, still-unclaimed current templates (validation, A3 turns
    this off). Returns the updated map and a log {calls, tokens, proposed, accepted}."""
    unmapped = [t for t in old if t not in inferred.templates]
    claimed = set()
    for tpl in inferred.templates.values():
        claimed.add(re.sub(r"\{[ab]\}", "{}", tpl))
    free = {tn: s for tn, s in new.items() if re.sub(r"\{\d\}", "{}", tn) not in claimed}
    log = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "proposed": 0, "accepted": 0}
    if not unmapped or not free:
        return inferred, log
    old_txt = "\n".join(f"- {inferred.g_old.templates[t]}" for t in unmapped)
    new_txt = "\n".join(
        f"- {tn}   e.g. " + ", ".join(c.most_common(1)[0][0] for c in s.slot_types if c)
        for tn, s in sorted(free.items()))
    reply = llm.chat([{"role": "user", "content": FALLBACK_PROMPT.format(old=old_txt, new=new_txt)}],
                     seed=seed)
    log.update(calls=1, prompt_tokens=reply.prompt_tokens, completion_tokens=reply.completion_tokens)
    by_surface = {inferred.g_old.templates[t]: t for t in unmapped}
    free_norm = {}
    for tn in free:
        free_norm[re.sub(r"\{\d\}", "{}", tn)] = tn
    templates, scores = dict(inferred.templates), dict(inferred.scores)
    for line in reply.text.splitlines():
        if "=>" not in line:
            continue
        lhs, rhs = (x.strip().strip("-").strip() for x in line.split("=>", 1))
        tid = by_surface.get(lhs)
        if tid is None or rhs.lower() == "none" or tid in templates:
            continue
        log["proposed"] += 1
        if sorted(re.findall(r"\{([ab])\}", rhs)) != sorted(re.findall(r"\{([ab])\}", CANONICAL[tid])):
            continue
        norm = re.sub(r"\{[ab]\}", "{}", rhs.lower())
        if norm in free_norm:
            templates[tid], scores[tid] = rhs.lower(), -1.0     # -1 marks an LLM-made mapping
            del free_norm[norm]
            log["accepted"] += 1
    return InferredMap(inferred.g_old, templates, scores), log
