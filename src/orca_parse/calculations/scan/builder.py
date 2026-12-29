"""Scan values belong to the named axis or printed internal coordinate."""

from functools import partial

from ...core.builder import EnterHook, Scope, TokenConsumer
from ...core.syntax import Expr
from ...core.tokens import Token
from . import grammar
from . import tokens as T
from .model import RigidScanPoint, Scan, ScanAxis, ScanPoint


def _scan(scope: Scope, first: Token) -> TokenConsumer:
    method = "rigid" if isinstance(first, T.Rigid) else "relaxed"
    return partial(_consume, scope.open(Scan, first, method=method))


def _consume(scan: Scan, token: Token) -> None:
    match token:
        case T.AxisCount():
            scan.expected_axes = token.count
            scan.sources["expected_axes"] = token.span
        case T.RigidAxis():
            scan.axes.append(
                ScanAxis(
                    kind="parameter",
                    name=token.name,
                    start=token.start_value,
                    end=token.end_value,
                    steps=token.steps,
                    source=token.span,
                )
            )
        case T.RelaxedAxis():
            scan.axes.append(
                ScanAxis(
                    kind=token.coordinate.lower(),
                    atoms=token.atoms,
                    unit="angstrom" if token.coordinate == "Bond" else "degree",
                    start=token.start_value,
                    end=token.end_value,
                    steps=token.steps,
                    source=token.span,
                )
            )
        case T.ScanSize():
            scan.expected_points = token.count
            scan.sources["expected_points"] = token.span
        case T.ScanMaximum():
            scan.passed_maximum = True
            scan.sources["passed_maximum"] = token.span
        case T.ScanDone():
            scan.done = True
            scan.sources["done"] = token.span


def _point(scope: Scope, first: Token) -> TokenConsumer:
    scan = scope.node
    assert isinstance(scan, Scan)
    assert isinstance(first, (T.RigidPoint, T.RelaxedPoint))
    cls: type[RigidScanPoint | ScanPoint] = (
        RigidScanPoint if isinstance(first, T.RigidPoint) else ScanPoint
    )
    point: RigidScanPoint | ScanPoint = scope.open(
        cls, first, number=first.number, coordinates=(None,) * len(scan.axes)
    )
    return partial(_consume_point, scan, point)


def _consume_point(
    scan: Scan, point: RigidScanPoint | ScanPoint, token: Token
) -> None:
    if not isinstance(token, (T.RelaxedValue, T.RigidValue)):
        return
    for i, axis in enumerate(scan.axes):
        if isinstance(token, T.RelaxedValue):
            matches = (
                axis.kind == token.coordinate.lower() and axis.atoms == token.atoms
            )
        else:
            matches = axis.name == token.name
        if matches:
            values = list(point.coordinates)
            values[i] = token.value
            point.coordinates = tuple(values)
            point.sources[f"coordinate_{i}"] = token.span
            break


ENTER_HOOKS: dict[Expr, EnterHook] = {
    grammar.rigid: _scan,
    grammar.relaxed: _scan,
    grammar.rigid_point: _point,
    grammar.relaxed_point: _point,
}
