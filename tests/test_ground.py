from memory.applicability import receptacle_jaccard
from memory.ground import ground_actions, present_entities

OBS = ("You are in the middle of a room. Looking quickly around you, you see a cabinet 3, "
       "a cabinet 1, a countertop 2, a fridge 1, and a sinkbasin 1.")


def test_present_entities():
    p = present_entities(OBS, ["go to cabinet 3", "take apple 4 from countertop 2"])
    assert p["cabinet"] == [1, 3] and p["apple"] == [4] and p["countertop"] == [2]


def test_ground_replaces_absent_instances_and_drops_absent_types():
    mem = ["go to countertop 1", "take apple 1 from countertop 1", "go to cabinet 3",
           "go to diningtable 1", "look"]
    out, log = ground_actions(mem, OBS, ["take apple 4 from countertop 2"])
    assert out == ["go to countertop 2", "take apple 4 from countertop 2", "go to cabinet 3", "look"]
    assert log == {"changed": 2, "dropped": 1, "kept": 4}


def test_applicability_score():
    other = "you see a cabinet 1, a countertop 1, a diningtable 1."
    assert receptacle_jaccard(OBS, OBS) == 1.0
    assert receptacle_jaccard(OBS, other) == 2 / 5
