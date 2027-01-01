"""Typed fields are available before parsing a calculation."""

from orca_parse import lex
from orca_parse.calculations.evaluation.tokens import Atom, SCFResult
from orca_parse.calculations.irc.tokens import IRCHeaderV6, IRCHeaderV7
from orca_parse.calculations.neb.tokens import NEBIteration
from orca_parse.calculations.optimization.tokens import Criterion, Cycle
from orca_parse.calculations.scan.tokens import (
    RefinementCoordinate,
    RelaxedAxis,
    RelaxedValue,
)
from orca_parse.core.geometry import GeneralizedInternalCoordinate, InternalCoordinate
from orca_parse.core.tokens import Text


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
    assert axis.coordinate == InternalCoordinate("bond", (1, 0))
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


def test_gic_coordinates_are_decoded_before_parsing():
    axis, point, refinement = lex(
        [
            "GRedundant ( 2): range=1.7 .. -1.7 steps=10",
            "* GRedundant ( 2) : -1.7 *",
            "* Using GRedundant ( 2) : -1.6 *",
        ]
    )
    assert isinstance(axis, RelaxedAxis)
    assert isinstance(point, RelaxedValue)
    assert isinstance(refinement, RefinementCoordinate)
    assert axis.coordinate == GeneralizedInternalCoordinate(2)
    assert point.coordinate == refinement.coordinate == axis.coordinate


def test_wrong_coordinate_index_counts_fall_back_to_text():
    for coordinate in (
        "Bond(1)", "Bond(1,2,3)",
        "Angle(1,2)", "Angle(1,2,3,4)",
        "Dihedral(1,2,3)", "Dihedral(1,2,3,4,5)",
        "GRedundant()", "GRedundant(1,2)",
    ):
        (token,) = lex([f"* {coordinate} : 1.0 *"])
        assert isinstance(token, Text)
