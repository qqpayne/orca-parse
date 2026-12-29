"""Scan axes, points and their printed coordinates."""

from functools import partial

from ...core.builder import EnterHook, Scope, TokenConsumer, specialize
from ...core.geometry import CoordinateValue, InternalCoordinate, Parameter
from ...core.syntax import Expr
from ...core.tokens import Token
from ..optimization.model import Optimization, TSOptimization
from . import grammar
from . import tokens as T
from .model import (
    RelaxedScan,
    RelaxedScanPoint,
    RigidScan,
    RigidScanPoint,
    Scan,
    ScanAxis,
    ScanTS,
    TSRefinement,
)


def _scan(scope: Scope, first: Token) -> TokenConsumer:
    cls = RigidScan if isinstance(first, T.Rigid) else RelaxedScan
    return partial(_consume, scope.open(cls, first))


def _consume(scan: Scan, token: Token) -> None:
    match token:
        case T.AxisCount():
            scan.expected_axes = token.count
            scan.sources["expected_axes"] = token.span
        case T.RigidAxis() | T.RelaxedAxis():
            coordinate = (
                Parameter(token.name)
                if isinstance(token, T.RigidAxis)
                else InternalCoordinate.from_orca(token.coordinate, token.atoms)
            )
            scan.axes.append(
                ScanAxis(
                    coordinate=coordinate,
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
            specialize(scan, ScanTS).passed_maximum = True
            scan.sources["passed_maximum"] = token.span
        case T.ScanDone():
            scan.done = True
            scan.sources["done"] = token.span


def _rigid_point(scope: Scope, first: Token) -> TokenConsumer:
    scan = scope.node
    assert isinstance(scan, Scan) and isinstance(first, T.RigidPoint)
    point = scope.open(RigidScanPoint, first, number=first.number, axes=tuple(scan.axes))
    return partial(_consume_point, point)


def _consume_point(point: RigidScanPoint, token: Token) -> None:
    if isinstance(token, T.RigidValue):
        # Any "name: number" line can match RigidValue.
        parameter = Parameter(token.name)
        if any(axis.coordinate == parameter for axis in point.axes):
            point.parameters.append(CoordinateValue(parameter, token.value, token.span))


def _relaxed_point(scope: Scope, first: Token) -> TokenConsumer:
    scan = scope.node
    assert isinstance(scan, Scan) and isinstance(first, T.RelaxedPoint)
    point = scope.open(
        RelaxedScanPoint, first, number=first.number, axes=tuple(scan.axes)
    )
    return partial(_consume_constraint, point)


def _consume_constraint(opt: Optimization, token: Token) -> None:
    if isinstance(token, (T.RelaxedValue, T.RefinementCoordinate)):
        opt.fixed_coordinates.append(
            CoordinateValue(
                InternalCoordinate.from_orca(token.coordinate, token.atoms),
                token.value,
                token.span,
            )
        )


def _refinement(scope: Scope, first: Token) -> TokenConsumer:
    scan = specialize(scope.node.children_of(RelaxedScan)[-1], ScanTS)
    scan.refinement = scope.open(TSRefinement, first)
    return partial(_consume_constraint, scan.refinement)


def _ts_search(scope: Scope, first: Token) -> TokenConsumer:
    scan = scope.node.children_of(ScanTS)[-1]
    scan.ts_optimization = scope.open(TSOptimization, first)
    return partial(_selection, scan)


def _selection(scan: ScanTS, token: Token) -> None:
    if isinstance(token, T.SelectedPoint):
        scan.selected_point_number = token.number
        scan.sources["selected_point_number"] = token.span


ENTER_HOOKS: dict[Expr, EnterHook] = {
    grammar.rigid: _scan,
    grammar.relaxed: _scan,
    grammar.rigid_point: _rigid_point,
    grammar.relaxed_point: _relaxed_point,
    grammar.refinement: _refinement,
    grammar.ts_search: _ts_search,
}
