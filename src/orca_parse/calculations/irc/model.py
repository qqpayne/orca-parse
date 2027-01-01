"""IRC branches and their individual steps."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import override

from ...core.geometry import Geometry
from ...core.source import Span
from ...core.tree import Node, NodeDetails


class IRCDirection(StrEnum):
    FORWARD = "forward"
    BACKWARD = "backward"
    DOWNHILL = "downhill"


@dataclass(slots=True)
class IRCStep:
    """Branch-local iteration. E in Eh, dE in kcal/mol, gradients in Eh/bohr."""

    number: int
    energy: float
    relative_energy: float
    max_gradient: float
    rms_gradient: float
    coordinates: tuple[float, ...]
    source: Span
    geometry: Geometry | None = None
    xyz_energy: float | None = None
    xyz_source: Span | None = None
    max_displacement: float | None = None
    rms_displacement: float | None = None
    displacement: float | None = None


@dataclass(slots=True, kw_only=True)
class IRCBranch(Node):
    direction: IRCDirection
    steps: list[IRCStep] = field(default_factory=list)
    coordinate_labels: tuple[str, ...] = ()
    converged: bool | None = None

    @override
    def _tree_label(self) -> str:
        return f"{super(IRCBranch, self)._tree_label()} ({self.direction})"

    @override
    def _tree_parameters(self) -> NodeDetails:
        return {"steps": len(self.steps), "converged": self.converged}


@dataclass(slots=True, kw_only=True)
class IRC(Node):
    @property
    def branches(self) -> list[IRCBranch]:
        return self.children_of(IRCBranch)
