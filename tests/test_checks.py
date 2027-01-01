from orca_parse import Parser, check, parse_input, read
from orca_parse.core.report import Status


def test_frequency_stage_is_pending_until_optts_hits_the_limit(logs, feed_until):
    parser = Parser()
    plan = parse_input(logs / "optts-maxiter.inp")
    lines = iter((logs / "optts-maxiter.out").read_text().splitlines(keepends=True))
    calc = feed_until(parser, lines, "Geometry convergence")
    (opt,) = calc.children
    paused = check(calc, plan)
    assert paused.status == Status.UNKNOWN and not paused.failures
    assert paused.by_code("stage.present")[-1].status == Status.UNKNOWN
    assert opt.end is None

    parser.extend(lines)
    report = check(parser.finish(), plan)
    observed, missing = report.by_code("stage.present")
    assert observed.passed and missing.passed is False
    assert report.status == Status.FAIL
    assert missing.node_id is None
    assert calc.children == [opt] and calc.termination.normal
    assert report.by_code("optimization.convergence")[0].passed is False
    assert not report.by_code("frequencies.imaginary")


def test_plain_and_ts_optimizations_are_distinct_planned_stages(logs):
    for name, request in [("opt-converged", "! OptTS"), ("optts-freq", "! Opt")]:
        report = check(read(logs / f"{name}.out"), parse_input(request))
        (stage,) = report.by_code("stage.present")
        assert stage.passed is False


def test_neb_ts_plan_identifies_each_optimization_by_type(logs):
    plan = parse_input(logs / "neb-ts-preopt.inp")
    calc = read(logs / "neb-ts-preopt.out")
    report = check(calc, plan)
    assert report.ok
    assert [r.node_id for r in report.by_code("stage.present")] == [
        stage.id for stage in calc.children
    ]


def test_mode_check_requires_complete_final_table_and_ts_intent(logs, feed_until):
    plan = parse_input(logs / "optts-freq.inp")
    parser = Parser()
    lines = iter((logs / "optts-freq.out").read_text().splitlines(keepends=True))
    calc = feed_until(parser, lines, "-1081.22 cm**-1")
    assert check(calc, plan).by_code("frequencies.imaginary")[0].passed is None
    parser.extend(lines)
    report = check(parser.finish(), plan)
    assert report.ok
    assert len(report.by_code("frequencies.modes")) == 1
    assert report.by_code("frequencies.imaginary")[0].passed
    assert not check(read(logs / "freq.out")).by_code("frequencies.imaginary")


def test_scan_completeness_and_selection_require_their_own_evidence(logs):
    for name in ("scants", "scants-full"):
        calc = read(logs / f"{name}.out")
        plan = parse_input(logs / f"{name}.inp")
        report = check(calc, plan)
        assert report.by_code("scan.complete")[0].passed
        assert report.by_code("scants.selection")[0].passed
        assert report.ok

    edge = check(read(logs / "scants-edge.out"), parse_input(logs / "scants-edge.inp"))
    assert edge.by_code("scan.complete")[0].passed
    assert edge.by_code("scants.selection")[0].passed is False
    assert len([item for item in edge.by_code("stage.present") if not item.passed]) == 2

    aborted = check(read(logs / "relaxed-scan-maxiter.out"))
    assert aborted.by_code("scan.complete")[0].passed is False


def test_irc_directions_do_not_hide_individual_convergence(logs):
    for name, expected in [("irc-num", [True, True]), ("irc-down", [False])]:
        plan = parse_input(logs / f"{name}.inp")
        report = check(read(logs / f"{name}.out"), plan)
        assert report.by_code("irc.directions")[0].passed
        assert [r.passed for r in report.by_code("irc.convergence")] == expected


def test_custom_checks_are_local_and_do_not_rewrite_orca_verdict(logs):
    from orca_parse.calculations.optimization.checks import all_criteria
    from orca_parse.calculations.vibrations.checks import require_imaginary_modes
    from orca_parse.core.report import CheckResult

    calc = read(logs / "optts-freq.out")
    assert check(calc).ok

    def local_policy(calculation):
        yield CheckResult("local.version", calculation.version == "7.0.0", "Version")

    strict = check(calc, checks=[all_criteria, local_policy])
    assert strict.by_code("local.version")[0].passed
    assert strict.by_code("optimization.convergence")[0].passed
    (criterion,) = strict.failures
    assert criterion.code == "optimization.criteria"
    assert len(criterion.evidence) == 5
    assert check(calc).ok and not check(calc).by_code("local.version")

    ammonia = read(logs / "freq.out")
    assert check(ammonia, checks=[require_imaginary_modes(1)]).ok
    assert not check(ammonia, checks=[require_imaginary_modes(0)]).ok
