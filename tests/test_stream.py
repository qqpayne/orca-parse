import pytest

from orca_parse import Parser, lex, parse, read
from orca_parse.calculations.evaluation.model import Evaluation
from orca_parse.core.builder import specialize
from orca_parse.nodes import Optimization, RelaxedScan, ScanTS, TSOptimization


@pytest.mark.parametrize(
    "header, base, subtype",
    [
        ("*** Geometry Optimization Run ***", Optimization, TSOptimization),
        ("*** Relaxed Surface Scan ***", RelaxedScan, ScanTS),
    ],
)
def test_specialization_preserves_references_and_ids(header, base, subtype):
    calc = Parser().feed(header)
    (node,) = calc.children
    original_id = node.id
    assert type(node) is base
    assert specialize(node, subtype) is node
    assert node.id == original_id and isinstance(node, base)
    assert calc.find_all(subtype)[0] is node


def test_specialization_only_accepts_the_same_or_a_more_specific_type():
    (ts,) = Parser().feed("*** TS OPTIMIZATION ***").children
    assert isinstance(ts, TSOptimization)
    assert specialize(ts, TSOptimization) is ts
    for invalid in (Optimization, ScanTS):
        with pytest.raises(TypeError, match="Cannot specialize"):
            specialize(ts, invalid)
    assert type(ts) is TSOptimization


@pytest.mark.parametrize(
    "line",
    [
        "FINAL SINGLE POINT ENERGY  -1.25",
        "VIBRATIONAL FREQUENCIES",
        "*** FORWARD IRC ***",
        "NEB settings",
        "NEB OPTIMIZATION",
    ],
)
def test_inner_markers_cannot_start_a_stage(line):
    assert not Parser().feed(line).children


def test_lex_preserves_line_positions_without_reading_ahead():
    def lines():
        yield "prologue\r\n"
        yield "FINAL SINGLE POINT ENERGY  -1.25\n"
        raise AssertionError("Read past the requested line")

    stream = lex(lines())
    first = next(stream)
    energy = next(stream)
    assert first.text == "prologue"
    assert first.start.line == 1
    assert energy.energy == -1.25
    assert energy.start.line == 2
    assert energy.start.offset == len("prologue\r\n")
    assert energy.end.offset == energy.start.offset + len(energy.text) + 1


def test_incremental_evaluation_has_stable_identity_and_open_bounds(logs, feed_until):
    lines = iter((logs / "sp.out").read_text().splitlines(keepends=True))
    parser = Parser()
    calc = feed_until(parser, lines, "Single Point Calculation")
    assert calc is parser.calculation
    (sp,) = calc.children
    assert isinstance(sp, Evaluation)
    assert sp.method == "sp"
    assert sp.parent_id == calc.id
    assert sp.energy is sp.end is None
    assert calc.end is None

    feed_until(parser, lines, "FINAL SINGLE POINT ENERGY")
    assert calc.children[0] is sp
    assert sp.energy == -74.958498349527
    assert calc.termination.normal is None

    parser.extend(lines)
    assert parser.finish() is calc
    assert calc.termination.normal is True
    assert sp.end is not None and calc.end is not None


def test_token_stream_preserves_original_file_offsets(logs, tmp_path):
    text = (logs / "sp.out").read_text().replace("\n", "\r\n")
    path = tmp_path / "sp.out"
    path.write_bytes(text.encode("utf-8"))
    calc = parse(lex(path))
    (sp,) = calc.children
    source = sp.sources["energy"]
    assert calc.end.offset == len(text)
    assert source.start.line == text.count("\n", 0, source.start.offset) + 1
    assert text[source.start.offset : source.end.offset].split() == [
        "FINAL", "SINGLE", "POINT", "ENERGY", "-74.958498349527"
    ]


@pytest.mark.parametrize(
    "first_log, truncated",
    [
        ("sp.out", False),
        ("sp-maxiter.out", False),
        ("sp.out", True),
    ],
)
def test_read_rejects_concatenated_runs(logs, tmp_path, first_log, truncated):
    first = (logs / first_log).read_text(encoding="utf-8")
    second = (logs / "opt-freq.out").read_text(encoding="utf-8")
    if truncated:
        first = first[: first.index("Timings for individual modules:")]
    path = tmp_path / "combined.out"
    path.write_text(first + second, encoding="utf-8")
    banner_offset = second.index("* O   R   C   A *")
    banner_line = first.count("\n") + second.count("\n", 0, banner_offset) + 1

    with pytest.raises(
        ValueError, match=rf"Multiple ORCA runs \(banner on line {banner_line}\)"
    ):
        read(path)


def test_scf_error_closes_the_active_optimization(logs, feed_until):
    parser = Parser()
    lines = iter((logs / "opt-scf-maxiter.out").read_text().splitlines(keepends=True))
    calc = feed_until(parser, lines, "Error (ORCA_LEANSCF)")
    (opt,) = calc.children
    (cycle,) = opt.cycles
    assert calc.termination.normal is False
    assert all(node.end is not None for node in (opt, cycle, cycle.scf))
    parser.extend(lines)
    assert parser.finish().termination.error_module == "LEANSCF"
