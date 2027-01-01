"""Typed fields are available before parsing a calculation."""

from orca_parse import lex
from orca_parse.calculations.evaluation.tokens import Atom, SCFResult
from orca_parse.calculations.irc.tokens import IRCHeaderV6, IRCHeaderV7
from orca_parse.calculations.neb.tokens import NEBIteration
from orca_parse.calculations.optimization.tokens import Criterion, Cycle
from orca_parse.calculations.scan.tokens import RelaxedAxis


def test_conclusions_and_criteria_are_typed_at_lex_time():
    ok, failed, cycle, criterion = lex(
        [
            "SCF CONVERGED AFTER 12 CYCLES",
            "SCF NOT CONVERGED AFTER 1 CYCLE",
            "*** GEOMETRY OPTIMIZATION CYCLE 7 ***",
            "Energy change -2.5D-05 1.0E-05 NO",
        ]
    )
    assert isinstance(ok, SCFResult)
    assert ok.converged is True and ok.cycles == 12
    assert isinstance(failed, SCFResult)
    assert failed.converged is False and failed.cycles == 1
    assert isinstance(cycle, Cycle) and cycle.number == 7
    assert isinstance(criterion, Criterion)
    assert criterion.label == "Energy change"
    assert (criterion.value, criterion.tolerance) == (-2.5e-5, 1e-5)
    assert criterion.converged is False


def test_structured_rows_decode_indices_coordinates_and_optional_columns():
    atom, axis, hei, ci = lex(
        [
            "  H  1.2D-02 0 -3  \r\n",
            "Bond( 1, 0 ) : range=0.95..1.05 steps=3",
            "LBFGS 0 2 0.01685 0.01638 0.005866 1.3069",
            "LBFGS 1 2 0.017 0.002 0.001 1.302 0.004 0.003",
        ]
    )
    assert isinstance(atom, Atom)
    assert atom.text == "  H  1.2D-02 0 -3  "
    assert atom.end.offset == len(atom.text) + 2
    assert (atom.symbol, atom.x, atom.y, atom.z) == ("H", 0.012, 0.0, -3.0)
    assert isinstance(axis, RelaxedAxis)
    assert (axis.coordinate, axis.atoms) == ("Bond", (1, 0))
    assert (axis.start_value, axis.end_value, axis.steps) == (0.95, 1.05, 3)
    assert isinstance(hei, NEBIteration)
    assert hei.max_ci_force is hei.rms_ci_force is None
    assert isinstance(ci, NEBIteration)
    assert (ci.max_ci_force, ci.rms_ci_force) == (0.004, 0.003)


def test_irc_header_fields_are_ready_to_use():
    header = "Iteration E(Eh) dE(kcal/mol) max(|G|) RMS(G)"
    labels = "B(H  1,N  0) A(H 1,N 0,H 2)"
    legacy, cartesian, mass_weighted = lex(
        [
            f"{header} {labels}",
            f"{header} max(|S|) RMS(S) Displ. {labels}",
            f"{header} max(|S|) RMS(S) MW-Displ.",
        ]
    )
    assert type(legacy) is IRCHeaderV6
    assert isinstance(cartesian, IRCHeaderV7)
    assert isinstance(mass_weighted, IRCHeaderV7)
    assert legacy.coordinate_labels == cartesian.coordinate_labels == (
        "B(H 1,N 0)",
        "A(H 1,N 0,H 2)",
    )
    assert mass_weighted.coordinate_labels == ()
