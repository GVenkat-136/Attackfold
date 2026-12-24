from generate_types import OUTPUT, render


def test_typescript_types_match_the_models() -> None:
    assert OUTPUT.read_text() == render(), "Run: uv run python scripts/generate_types.py"
