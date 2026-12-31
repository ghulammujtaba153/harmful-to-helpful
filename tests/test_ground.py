from memory.applicability import receptacle_jaccard
from memory.ground import ground_action, ground_actions, present_entities, start_visible_types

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


def test_v2_keeps_unseen_objects_but_drops_absent_furniture():
    vis = start_visible_types([OBS, "you see a diningtable 1, and a cabinet 2."])
    assert vis == {"cabinet", "countertop", "fridge", "sinkbasin", "diningtable"}
    p = present_entities(OBS, [])
    assert ground_action("take apple 1 from countertop 1", p) is None                  # v1
    assert ground_action("take apple 1 from countertop 1", p, vis) == "take apple 1 from countertop 2"
    assert ground_action("from fridge 1 take apple 3", p, vis) == "from fridge 1 take apple 3"
    assert ground_action("use desklamp 1", p, vis) == "use desklamp 1"
    assert ground_action("take apple 1 from diningtable 1", p, vis) is None
    assert ground_action("go to cabinet 9", p, vis) == "go to cabinet 1"
    assert ground_action("look", p, vis) == "look"


def test_applicability_score():
    other = "you see a cabinet 1, a countertop 1, a diningtable 1."
    assert receptacle_jaccard(OBS, OBS) == 1.0
    assert receptacle_jaccard(OBS, other) == 2 / 5
