"""Optimization cycles and the final stationary-point evaluation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from ...core.geometry import CoordinateValue
from ...core.source import Span
from ...core.tree import Node, NodeDetails
from ..evaluation.model import Evaluation


@dataclass(slots=True, kw_only=True)
class Cycle(Evaluation):
    number: int
    criteria: dict[str, OptimizationCriterion] = field(default_factory=dict)

    @override
    def _tree_label(self) -> str:
        return f"{super(Cycle, self)._tree_label()} {self.number}"


@dataclass(slots=True, kw_only=True)
class FinalEvaluation(Evaluation):
    """Evaluation explicitly announced at the stationary point."""


@dataclass(slots=True, kw_only=True)
class Optimization(Node):
    converged: bool | None = None
    fixed_coordinates: list[CoordinateValue] = field(default_factory=list)

    @override
    def _tree_parameters(self) -> NodeDetails:
        return {
            "converged": self.converged,
            "fixed_coordinates": ", ".join(map(str, self.fixed_coordinates)) or None,
        }

    def criterion_series(self, name: str) -> tuple[OptimizationCriterion | None, ...]:
        """Return one entry per cycle, including gaps for unprinted criteria."""
        return tuple(cycle.criteria.get(name) for cycle in self.cycles)

    @property
    def cycles(self) -> list[Cycle]:
        return self.children_of(Cycle)

    @property
    def final_evaluation(self) -> FinalEvaluation | None:
        return next((n for n in self.children if isinstance(n, FinalEvaluation)), None)


@dataclass(slots=True, kw_only=True)
class TSOptimization(Optimization):
    _id_kind = Optimization.__name__


@dataclass(slots=True, kw_only=True)
class ReactantOptimization(Optimization):
    _id_kind = Optimization.__name__


@dataclass(slots=True, kw_only=True)
class ProductOptimization(Optimization):
    _id_kind = Optimization.__name__


@dataclass(frozen=True, slots=True)
class OptimizationCriterion:
    name: str
    value: float
    tolerance: float
    converged: bool
    source: Span
