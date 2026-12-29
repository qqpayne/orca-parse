"""Optimization stages, cycles and convergence criteria."""

from functools import partial

from ...core.builder import EnterHook, Scope, TokenConsumer
from ...core.syntax import Expr
from ...core.tokens import Token
from ...core.tree import Node
from ..scan.model import Scan, ScanPoint
from . import grammar
from . import tokens as T
from .model import (
    Cycle,
    FinalEvaluation,
    Optimization,
    OptimizationCriterion,
    OptimizationRole,
)


def _optimization(scope: Scope, first: Token) -> TokenConsumer:
    parent = scope.node
    opt = scope.open(Optimization, first)
    if isinstance(parent, ScanPoint):
        opt.role = OptimizationRole.SCAN_POINT
    return partial(_consume, opt, parent)


def _consume(opt: Optimization, parent: Node, token: Token) -> None:
    match token:
        case T.Endpoint():
            opt.role = OptimizationRole(token.role)
        case T.Refinement():
            opt.role = OptimizationRole.REFINEMENT
        case T.TSOptimization():
            opt.role = OptimizationRole.TRANSITION_STATE
        case T.SelectedPoint() if opt.role == OptimizationRole.TRANSITION_STATE:
            opt.selected_point_number = token.number
            opt.sources["selected_point"] = token.span
            scan = next(
                (n for n in reversed(parent.children) if isinstance(n, Scan)), None
            )
            if scan:
                opt.selected_point_id = next(
                    (p.id for p in scan.points if p.number == token.number), None
                )
        case T.OptConverged() | T.OptLimit():
            opt.converged = isinstance(token, T.OptConverged)
            opt.sources["converged"] = token.span
        case T.TSMode():
            opt.role = OptimizationRole.TRANSITION_STATE
            opt.sources["role"] = token.span


def _cycle(scope: Scope, first: Token) -> TokenConsumer:
    assert isinstance(first, T.Cycle)
    cycle = scope.open(Cycle, first, number=first.number)
    return partial(_consume_cycle, cycle)


def _consume_cycle(cycle: Cycle, token: Token) -> None:
    if isinstance(token, T.Criterion):
        name = token.label.lower().replace(" ", "_")
        cycle.criteria[name] = OptimizationCriterion(
            name, token.value, token.tolerance, token.converged, token.span
        )


def _final(scope: Scope, first: Token) -> None:
    scope.open(FinalEvaluation, first)


ENTER_HOOKS: dict[Expr, EnterHook] = {
    grammar.optimization: _optimization,
    grammar.cycle: _cycle,
    grammar.final: _final,
}
