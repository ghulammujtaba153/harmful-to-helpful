"""Pre-registered prompts (docs/preregistration.md §4). Changing one is a protocol deviation:
log it in the preregistration's deviations table before updating the hash here."""
from agent.agent import PROMPT_HASH, SCIWORLD_PROMPT_HASH


def test_alfworld_prompt_frozen():
    assert PROMPT_HASH == "63e777ecb1bf"


def test_sciworld_prompt_frozen():
    assert SCIWORLD_PROMPT_HASH == "e9ef2d9ed7cb"


def test_sciworld_prompt_extras_frozen():
    from agent.agent import SCIWORLD_EXTRA_HASH
    assert SCIWORLD_EXTRA_HASH == "91ada6f9babf"


def test_formats_arm_prompt_frozen():
    from agent.agent import FORMATS_PROMPT_HASH
    assert FORMATS_PROMPT_HASH == "d523419635c5"
