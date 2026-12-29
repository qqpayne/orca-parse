from orca_parse import Parser, read
from orca_parse.nodes import Optimization, TSOptimization


def test_converged_optimization_keeps_final_evaluation_separate(logs):
    (opt,) = read(logs / "opt-converged.out").children
    assert type(opt) is Optimization
    assert opt.converged
    assert [cycle.number for cycle in opt.cycles] == [1, 2, 3, 4, 5]
    assert [len(cycle.scf.iterations) for cycle in opt.cycles] == [10, 9, 9, 5, 3]
    assert all(cycle.scf.converged for cycle in opt.cycles)
    assert [cycle.energy for cycle in opt.cycles] == [
        -74.958498349527,
        -74.964570188389,
        -74.965861765060,
        -74.965899912393,
        -74.965901186401,
    ]
    assert [cycle.geometry.coordinates[0] for cycle in opt.cycles] == [
        (0, 0, 0),
        (-0.049793, 0.013099, 0),
        (-0.042966, -0.003340, 0),
        (-0.042557, -0.002162, 0),
        (-0.042816, -0.001814, 0),
    ]
    assert [cycle.gradient.norm for cycle in opt.cycles] == [
        0.1301401310,
        0.0646838087,
        0.0089597278,
        0.0016865460,
        0.0001267491,
    ]
    final = opt.final_evaluation
    assert final.geometry.coordinates[0] == (-0.042797, -0.001843, 0)
    assert final.energy == -74.965901192192
    assert len(final.scf.iterations) == 3


def test_geometry_convergence_criteria_follow_the_printed_table(logs):
    (opt,) = read(logs / "opt-converged.out").children
    assert [c.converged for c in opt.criterion_series("rms_step")] == [
        False, False, False, True, True
    ]
    assert {
        name: (c.value, c.tolerance, c.converged)
        for name, c in opt.cycles[-1].criteria.items()
    } == {
        "energy_change": (-0.0000012740, 0.000005, True),
        "rms_gradient": (0.0000504497, 0.0001, True),
        "max_gradient": (0.0000677615, 0.0003, True),
        "rms_step": (0.0000785443, 0.002, True),
        "max_step": (0.0000963431, 0.004, True),
    }


def test_optts_identifies_the_open_optimization_in_place(logs, feed_until):
    parser = Parser()
    lines = iter((logs / "optts-freq.out").read_text().splitlines(keepends=True))
    calc = feed_until(parser, lines, "Geometry Optimization Run")
    (opt,) = calc.children
    assert type(opt) is Optimization
    feed_until(parser, lines, "Following TS mode number")
    assert isinstance(opt, TSOptimization) and calc.children[0] is opt
    assert opt.sources["ts_mode"].start.line > opt.start.line
    assert not opt.cycles
    parser.extend(lines)
    assert parser.finish().children[0] is opt and opt.converged


def test_criteria_keep_signed_values_and_printed_verdict_even_on_ts_success(logs):
    opt = read(logs / "optts-freq.out").children[0]
    assert opt.converged
    assert len(opt.cycles[0].criteria) == 4
    assert len(opt.cycles[-1].criteria) == 5
    first, second, last = opt.criterion_series("energy_change")
    assert first is None
    assert second.value == 0.0019066528
    assert (last.value, last.tolerance, last.converged) == (
        -0.0000054331,
        0.000005,
        False,
    )
    assert opt.cycles[-1].criteria["max_step"].converged


def test_optimization_limit_is_distinct_from_aborted_scf(logs):
    limited = read(logs / "opt-maxiter.out")
    (opt,) = limited.children
    assert opt.converged is False
    assert len(opt.cycles) == 2 and all(c.scf.converged for c in opt.cycles)
    assert opt.final_evaluation is None
    assert limited.termination.normal

    broken = read(logs / "opt-scf-maxiter.out")
    (aborted,) = broken.children
    assert aborted.converged is None
    assert aborted.final_evaluation is None
    assert aborted.cycles[0].scf.converged is False
    assert aborted.cycles[0].energy is None
    assert broken.termination.error_module == "LEANSCF"


def test_composite_terms_do_not_leak_between_cycles(logs):
    (opt,) = read(logs / "opt-r2scan-3c.out").children
    assert len(opt.cycles) == 5
    evaluations = [*opt.cycles, opt.final_evaluation]
    assert [tuple(t.value for t in e.energy_terms) for e in evaluations] == [
        (-0.000086584, 0.001950762),
        (-0.000085764, 0.001805662),
        (-0.000085842, 0.001818799),
        (-0.000085840, 0.001817433),
        (-0.000085848, 0.001818014),
        (-0.000085849, 0.001818233),
    ]
    for evaluation in evaluations:
        assert [term.name for term in evaluation.energy_terms] == ["D4", "gCP"]
        assert all(not term.included_in_scf for term in evaluation.energy_terms)
        total = evaluation.scf.energy + sum(t.value for t in evaluation.energy_terms)
        assert abs(total - evaluation.energy) < 1e-9
