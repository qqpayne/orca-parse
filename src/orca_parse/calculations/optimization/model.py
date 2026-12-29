"""Optimization cycles and the final stationary-point evaluation."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import override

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
    role: OptimizationRole | None = None
    selected_point_number: int | None = None
    selected_point_id: str | None = None
    converged: bool | None = None

    @override
    def _tree_label(self) -> str:
        label = super(Optimization, self)._tree_label()
        if self.role is not None:
            label += f" ({self.role})"
        return label

    @override
    def _tree_parameters(self) -> NodeDetails:
        return {
            "converged": self.converged,
            "selected_point_number": self.selected_point_number,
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


class OptimizationRole(StrEnum):
    TRANSITION_STATE = "transition_state"
    REACTANT = "reactant"
    PRODUCT = "product"
    SCAN_POINT = "scan_point"
    REFINEMENT = "refinement"


@dataclass(frozen=True, slots=True)
class OptimizationCriterion:
    name: str
    value: float
    tolerance: float
    converged: bool
    source: Span
