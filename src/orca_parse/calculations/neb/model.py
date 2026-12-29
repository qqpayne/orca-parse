"""NEB iterations and images along a reaction path."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import override

from ...core.geometry import Geometry
from ...core.source import Span
from ...core.tree import Node, NodeDetails


class NEBImageRole(StrEnum):
    HEI = "HEI"
    CI = "CI"


@dataclass(frozen=True, slots=True)
class NEBIteration:
    """Barrier in Eh, forces in Eh/bohr and path length in bohr."""

    number: int
    algorithm: str
    image: int
    role: NEBImageRole
    barrier: float
    max_force: float
    rms_force: float
    path_length: float
    max_ci_force: float | None
    rms_ci_force: float | None
    source: Span


@dataclass(frozen=True, slots=True)
class NEBImage:
    """One PATH SUMMARY row. Distance in Å, E in Eh and dE in kcal/mol."""

    number: int
    distance: float
    energy: float
    relative_energy: float
    max_force: float
    rms_force: float
    role: NEBImageRole | None
    source: Span


@dataclass(slots=True, kw_only=True)
class NEB(Node):
    reactant: Geometry | None = None
    product: Geometry | None = None
    peak_geometry: Geometry | None = None
    method: str | None = None
    iterations: list[NEBIteration] = field(default_factory=list)
    profile: list[NEBImage] = field(default_factory=list)
    converged: bool | None = None

    @override
    def _tree_parameters(self) -> NodeDetails:
        return {
            "method": self.method,
            "iterations": len(self.iterations),
            "images": len(self.profile),
            "converged": self.converged,
        }
