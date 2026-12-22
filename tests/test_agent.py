from agent.agent import parse_action


def test_parse_action_variants():
    assert parse_action("Think: x\nAction: go to shelf 1") == "go to shelf 1"
    assert parse_action("Think: x\naction:  Take Apple 1 from Shelf 1.") == "take apple 1 from shelf 1"
    assert parse_action("> go to desk 1") == "go to desk 1"
    assert parse_action("Action: `look`") == "look"
    assert parse_action("Action: a\nAction: b") == "b"
    assert parse_action("") == ""
