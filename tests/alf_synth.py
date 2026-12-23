"""Synthetic ALFWorld-like logs for testing MFR (canonical commands with realistic slot fillers)."""
import random

FOOD = ["apple", "potato", "egg", "tomato", "bread", "lettuce", "mug", "cup"]
CLEANABLE = ["cloth", "plate", "pan", "spoon", "mug", "knife", "fork"]
SMALL = ["cd", "pen", "book", "keychain", "cellphone", "creditcard", "remotecontrol", "pillow"]
RECEP = ["countertop", "cabinet", "drawer", "shelf", "diningtable", "sidetable", "desk",
         "dresser", "coffeetable", "garbagecan", "toilet", "bathtubbasin", "sofa", "bed"]
OPENABLE = ["cabinet", "drawer", "fridge", "microwave", "safe"]
SLOTS = {
    "goto": [RECEP + ["fridge", "microwave", "sinkbasin", "stoveburner"]],
    "open": [OPENABLE], "close": [OPENABLE],
    "take": [FOOD + SMALL + CLEANABLE, RECEP + ["fridge", "microwave"]],
    "move": [FOOD + SMALL + CLEANABLE, RECEP + ["fridge", "microwave"]],
    "examine": [RECEP + SMALL], "use": [["desklamp", "floorlamp"]],
    "heat": [FOOD, ["microwave"]], "cool": [FOOD, ["fridge"]],
    "clean": [CLEANABLE, ["sinkbasin"]], "slice": [FOOD, ["knife", "butterknife"]],
    "inventory": [], "look": [],
}


def canonical_commands(rng, n_per=30):
    from drift.grammar import CANONICAL
    out = []
    for tid, slots in SLOTS.items():
        for _ in range(n_per if slots else 1):
            fills = {k: f"{rng.choice(pool)} {rng.randint(1, 4)}" for k, pool in zip("ab", slots)}
            out.append(CANONICAL[tid].format(**fills))
    return out


def logs_for(grammar, seed=0, n_steps=40):
    """(observation text, admissible commands) pairs as the drifted env would show them."""
    rng = random.Random(seed)
    logs = []
    for _ in range(n_steps):
        cmds = rng.sample(canonical_commands(rng, 3), 12)
        ents = sorted({e for c in cmds for e in __import__("re").findall(r"[a-z]+ \d+", c)})
        text = "You see " + ", ".join(f"a {e}" for e in ents) + "."
        logs.append((grammar.render_text(text), [grammar.render(c) for c in cmds]))
    return logs
