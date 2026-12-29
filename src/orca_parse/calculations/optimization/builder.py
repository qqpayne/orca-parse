"""Optimization stages, cycles and convergence criteria."""

from functools import partial

from ...core.builder import EnterHook, Scope, TokenConsumer, specialize
from ...core.syntax import Expr
from ...core.tokens import Token
from . import grammar
from . import tokens as T
from .model import (
    Cycle,
    FinalEvaluation,
    Optimization,
    OptimizationCriterion,
    ProductOptimization,
    ReactantOptimization,
    TSOptimization,
)


def _optimization(scope: Scope, first: Token) -> None:
    if isinstance(first, T.TSOptimization):
        scope.open(TSOptimization, first)
    elif isinstance(first, T.Endpoint):
        cls = ReactantOptimization if first.role == "reactant" else ProductOptimization
        scope.open(cls, first)
    else:
        scope.open(Optimization, first)


def _ts_mode(scope: Scope, first: Token) -> None:
    opt = specialize(scope.node, TSOptimization)
    opt.sources["ts_mode"] = first.span


def _result(scope: Scope, first: Token) -> None:
    opt = scope.node
    assert isinstance(opt, Optimization)
    opt.converged = isinstance(first, T.OptConverged)
    opt.sources["converged"] = first.span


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
    grammar.ts_mode: _ts_mode,
    grammar.opt_result: _result,
    grammar.cycle: _cycle,
    grammar.final: _final,
}
