"""Keep the published grammar in sync with the documented generation command."""

from pathlib import Path
from runpy import run_path


def test_published_grammar_matches_generator(capsys):
    root = Path(__file__).parents[1]
    run_path(str(root / "scripts/generate_grammar.py"), run_name="__main__")
    assert (root / "docs/grammar.ebnf").read_text() == capsys.readouterr().out
