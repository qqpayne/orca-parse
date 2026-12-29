"""IRC branches and their individual steps."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from ...core.geometry import Geometry
from ...core.source import Span
from ...core.tree import Node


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


@dataclass(slots=True, kw_only=True)
class IRCBranch(Node):
    direction: IRCDirection
    steps: list[IRCStep] = field(default_factory=list)
    coordinate_labels: tuple[str, ...] = ()
    converged: bool | None = None


@dataclass(slots=True, kw_only=True)
class IRC(Node):
    @property
    def branches(self) -> list[IRCBranch]:
        return self.children_of(IRCBranch)
