import pytest

from orca_parse import Parser, read


@pytest.mark.parametrize(
    "filename, marker",
    [
        ("sp.out", "Initializing SOSCF"),
        ("relaxed-scan.out", "GEOMETRY OPTIMIZATION CYCLE"),
        ("b3lyp-d3bj-cpcm.out", "USING Becke-Johnson"),
        ("opt-scf-maxiter.out", "SCF NOT CONVERGED AFTER"),
        ("irc-both.out", "FORWARD IRC"),
    ],
)
def test_resume_during_calculation(logs, filename, marker, feed_until):
    lines = (logs / filename).read_text().splitlines(keepends=True)
    stream = iter(lines)
    parser = Parser()
    feed_until(parser, stream, marker)
    resumed = Parser.restore(parser.checkpoint())
    resumed.extend(stream)
    assert resumed.finish() == read(lines)


def test_checkpoint_can_be_used_twice_without_sharing_progress(logs, feed_until):
    lines = iter((logs / "sp.out").read_text().splitlines(keepends=True))
    original = Parser()
    feed_until(original, lines, "Single Point Calculation")
    snapshot = original.checkpoint()
    first = Parser.restore(snapshot)
    second = Parser.restore(snapshot)
    remaining = list(lines)
    first.extend(remaining)
    assert first.finish().children[0].energy == -74.958498349527
    for parser in (original, second):
        assert parser.calculation.children[0].energy is None
        assert parser.calculation.termination.normal is None
        parser.extend(remaining)
        assert parser.finish().termination.normal is True


def test_checkpoint_remembers_startup_banner():
    parser = Parser()
    banner = "* O   R   C   A *\n"
    parser.feed(banner)
    resumed = Parser.restore(parser.checkpoint())

    with pytest.raises(ValueError, match=r"Multiple ORCA runs \(banner on line 2\)"):
        resumed.feed(banner)
