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


def test_fewshot_arm_frozen():
    """D3 (2026-12-25): the few-shot block and the example file are frozen."""
    import hashlib
    from agent.agent import FEWSHOT_BLOCK_HASH
    assert FEWSHOT_BLOCK_HASH == "8ea51d6a2eb0"
    with open("data/fewshot/alf_fewshot_v1.json", "rb") as f:
        assert hashlib.sha256(f.read()).hexdigest()[:12] == "861fcf73bd7f"
