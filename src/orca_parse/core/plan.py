"""Expected stages and options shared by input readers and checks."""

from dataclasses import dataclass

from .tree import Node


@dataclass(frozen=True, slots=True)
class PlannedStage:
    node_type: type[Node]
    method: str | None = None
    role: str | None = None

    @property
    def kind(self) -> str:
        """The stage label used by reports and readers of the plan."""
        return self.node_type.__name__.lower()


@dataclass(frozen=True, slots=True)
class CalculationPlan:
    stages: tuple[PlannedStage, ...]
    temperatures: tuple[float, ...] = ()
    imaginary_modes: int | None = None
    scan_points: int | None = None
    directions: tuple[str, ...] = ()
