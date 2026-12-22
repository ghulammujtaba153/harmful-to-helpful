from agent.agent import parse_action


def test_parse_action_variants():
    assert parse_action("Think: x\nAction: go to shelf 1") == "go to shelf 1"
    assert parse_action("Think: x\naction:  Take Apple 1 from Shelf 1.") == "take apple 1 from shelf 1"
    assert parse_action("> go to desk 1") == "go to desk 1"
    assert parse_action("Action: `look`") == "look"
    assert parse_action("Action: a\nAction: b") == "a"
    # the model invents a next turn: keep only its first action
    assert parse_action("Think: t\nAction: put alarmclock 1 on desk 1\nObservation: You place it.\n"
                        "Action: use desklamp 1") == "put alarmclock 1 on desk 1"
    assert parse_action("Think: only thinking\ngo to desk 1") == "go to desk 1"
    assert parse_action("") == ""
