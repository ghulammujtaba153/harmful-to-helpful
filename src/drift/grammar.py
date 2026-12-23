"""Action grammars for the drift suite (ALFDrift).

A `Grammar` is a set of surface templates for the canonical ALFWorld 0.4.2 commands
(alfworld/data/alfred.twl2), plus an optional renaming of entity *types*. Every grammar
translates to and from canonical commands:

    g.render(canonical_cmd) -> surface command in g
    g.parse(surface_cmd)    -> canonical command, or None if it is not a command of g

`make_grammar(level, seed)` builds the grammars used in the study (none / legacy / low /
medium / high, see docs/method.md §2). The ground-truth map is `g.to_json()`.
"""
from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass, field

# canonical template id -> canonical surface ({a}, {b} are entity slots)
CANONICAL: dict[str, str] = {
    "goto": "go to {a}",
    "open": "open {a}",
    "close": "close {a}",
    "take": "take {a} from {b}",
    "move": "move {a} to {b}",
    "put_into": "put {a} into {b}",
    "put_in": "put {a} in {b}",
    "inventory": "inventory",
    "examine": "examine {a}",
    "use": "use {a}",
    "heat": "heat {a} with {b}",
    "clean": "clean {a} with {b}",
    "cool": "cool {a} with {b}",
    "slice": "slice {a} with {b}",
    "look": "look",
    "help": "help",
}

# entity = one or more lowercase words followed by an instance number ("countertop 1")
ENTITY = r"[a-z][a-z\-]*(?: [a-z][a-z\-]*)* \d+"

# F1: synonym verbs (first word(s) of the template), several options per template
F1_SYNONYMS: dict[str, list[str]] = {
    "goto": ["walk to {a}", "head to {a}", "navigate to {a}"],
    "open": ["unlatch {a}", "pull open {a}"],
    "close": ["shut {a}", "push closed {a}"],
    "take": ["pick up {a} from {b}", "grab {a} from {b}", "collect {a} from {b}"],
    "move": ["place {a} on {b}", "set {a} onto {b}", "deposit {a} at {b}"],
    "examine": ["inspect {a}", "study {a}"],
    "use": ["switch on {a}", "activate {a}"],
    "heat": ["warm {a} with {b}", "microwave {a} with {b}"],
    "clean": ["rinse {a} with {b}", "wash {a} with {b}"],
    "cool": ["chill {a} with {b}", "refrigerate {a} with {b}"],
    "slice": ["cut {a} with {b}", "carve {a} with {b}"],
    "inventory": ["check inventory", "list items"],
    "look": ["look around", "survey"],
}
# F2: structural variants (preposition and/or argument order)
F2_STRUCTURE: dict[str, list[str]] = {
    "take": ["from {b} take {a}", "take out {a} of {b}"],
    "move": ["into {b} move {a}", "move {a} onto {b}"],
    "heat": ["use {b} to heat {a}"],
    "clean": ["use {b} to clean {a}"],
    "cool": ["use {b} to cool {a}"],
    "slice": ["with {b} slice {a}"],
}
# F3: receptacle-type renames (targets must not be existing ALFWorld type names)
F3_ENTITIES: dict[str, list[str]] = {
    "countertop": ["worktop", "kitchen counter"],
    "fridge": ["refrigerator", "icebox"],
    "sinkbasin": ["washbasin", "sink bowl"],
    "diningtable": ["dinner table", "eating table"],
    "microwave": ["microwave oven", "radar range"],
    "stoveburner": ["hob", "cooktop"],
    "cabinet": ["cupboard", "closet unit"],
    "drawer": ["pullout", "slide tray"],
    "shelf": ["ledge", "rack"],
    "coffeetable": ["low table", "tea table"],
    "sidetable": ["end table", "nightstand top"],
    "garbagecan": ["trash bin", "waste bin"],
    "bathtubbasin": ["tub", "bath bowl"],
    "toilet": ["commode", "lavatory"],
    "dresser": ["chest of drawers", "bureau"],
    "desk": ["writing table", "work desk"],
}
# F4: opaque verbs (non-words; defeat lexical similarity)
F4_OPAQUE = ["zarp", "blick", "trund", "vosk", "plim", "gorf", "snell", "drabe"]

LEGACY = {"move": "put {a} in/on {b}"}   # MemP / ALFRED-THOR wording


def _compile(template: str) -> tuple[re.Pattern, list[str]]:
    slots = re.findall(r"\{(\w)\}", template)
    pat = re.escape(template)
    for s in slots:
        pat = pat.replace(re.escape("{" + s + "}"), f"(?P<{s}>{ENTITY})", 1)
    return re.compile(f"^{pat}$"), slots


@dataclass
class Grammar:
    name: str
    templates: dict[str, str] = field(default_factory=lambda: dict(CANONICAL))
    entity_map: dict[str, str] = field(default_factory=dict)   # canonical type -> surface type

    def __post_init__(self):
        self._canon = {k: _compile(v) for k, v in CANONICAL.items()}
        self._surf = {k: _compile(v) for k, v in self.templates.items()}
        self._inv_entity = {v: k for k, v in self.entity_map.items()}
        if len(self._inv_entity) != len(self.entity_map):
            raise ValueError("entity renames must be one-to-one")
        if len(set(self.templates.values())) != len(self.templates):
            raise ValueError("two templates share a surface form")

    # -- entities -------------------------------------------------------------------------
    def _ent_out(self, ent: str) -> str:
        typ, num = ent.rsplit(" ", 1)
        return f"{self.entity_map.get(typ, typ)} {num}"

    def _ent_in(self, ent: str) -> str:
        typ, num = ent.rsplit(" ", 1)
        return f"{self._inv_entity.get(typ, typ)} {num}"

    def render_text(self, text: str) -> str:
        """Rename entity types inside free text (observations)."""
        for src, dst in sorted(self.entity_map.items(), key=lambda kv: -len(kv[0])):
            text = re.sub(rf"\b{re.escape(src)}\b", dst, text)
        return text

    def canonical_text(self, text: str) -> str:
        """Inverse of render_text: drifted entity names in free text back to canonical."""
        for src, dst in sorted(self.entity_map.items(), key=lambda kv: -len(kv[1])):
            text = re.sub(rf"\b{re.escape(dst)}\b", src, text)
        return text

    # -- commands -------------------------------------------------------------------------
    def split(self, canonical: str) -> tuple[str, dict[str, str]] | None:
        """Canonical command -> (template id, slot fills) or None."""
        c = canonical.strip().lower()
        for tid, (pat, _) in self._canon.items():
            m = pat.match(c)
            if m:
                return tid, m.groupdict()
        return None

    def render(self, canonical: str) -> str:
        sp = self.split(canonical)
        if sp is None:
            return self.render_text(canonical)     # not a known command: rename entities only
        tid, fills = sp
        return self.templates[tid].format(**{k: self._ent_out(v) for k, v in fills.items()})

    def parse(self, surface: str) -> str | None:
        s = " ".join(surface.strip().lower().split())
        for tid, (pat, _) in self._surf.items():
            m = pat.match(s)
            if m:
                fills = {k: self._ent_in(v) for k, v in m.groupdict().items()}
                return CANONICAL[tid].format(**fills)
        return None

    def to_json(self) -> str:
        return json.dumps({"name": self.name, "templates": self.templates,
                           "entity_map": self.entity_map}, indent=1, sort_keys=True)

    @classmethod
    def from_json(cls, s: str) -> "Grammar":
        d = json.loads(s)
        return cls(d["name"], d["templates"], d["entity_map"])


IDENTITY = Grammar("none")

LOW_TEMPLATES = ["goto", "take", "move", "open"]
MED_F2 = 3
HIGH_F3_FRACTION = 0.5
HIGH_F4 = 3


def make_grammar(level: str, seed: int = 0) -> Grammar:
    """Grammar of the environment for a drift level (memory is canonical), or the
    legacy grammar of the *memory* for level 'legacy' (environment is canonical)."""
    if level == "none":
        return Grammar("none")
    if level == "legacy":
        return Grammar("legacy", {**CANONICAL, **LEGACY})
    rng = random.Random(f"alfdrift|{level}|{seed}")
    t = dict(CANONICAL)
    if level == "low":
        for k in LOW_TEMPLATES:
            t[k] = rng.choice(F1_SYNONYMS[k])
        return Grammar(f"low-s{seed}", t)
    if level not in ("medium", "high"):
        raise ValueError(f"unknown drift level {level!r}")
    for k in F1_SYNONYMS:
        t[k] = rng.choice(F1_SYNONYMS[k])
    for k in rng.sample(sorted(F2_STRUCTURE), MED_F2):
        t[k] = rng.choice(F2_STRUCTURE[k])
    ents: dict[str, str] = {}
    if level == "high":
        types = sorted(F3_ENTITIES)
        for typ in rng.sample(types, int(len(types) * HIGH_F3_FRACTION)):
            ents[typ] = rng.choice(F3_ENTITIES[typ])
        words = rng.sample(F4_OPAQUE, HIGH_F4)
        verb_ids = [k for k in sorted(t) if "{a}" in CANONICAL[k] and "{b}" not in CANONICAL[k]]
        for k, w in zip(rng.sample(verb_ids, HIGH_F4), words):
            t[k] = f"{w} {{a}}"
    return Grammar(f"{level}-s{seed}", t, ents)


def translate(cmd: str, src: Grammar, dst: Grammar) -> str | None:
    """Exact repair: a command written in grammar `src` rendered in grammar `dst`."""
    canon = src.parse(cmd)
    return None if canon is None else dst.render(canon)
