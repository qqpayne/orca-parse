"""Scan axes, rigid and relaxed points, and observed energy profiles."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, override

from ...core.source import Span
from ...core.tree import Node, NodeDetails
from ..evaluation.model import Evaluation
from ..optimization.model import Optimization


@dataclass(frozen=True, slots=True, kw_only=True)
class ScanAxis:
    kind: str
    start: float
    end: float
    steps: int
    source: Span
    atoms: tuple[int, ...] = ()
    unit: str | None = None
    name: str | None = None


@dataclass(slots=True, kw_only=True)
class RigidScanPoint(Evaluation):
    number: int
    coordinates: tuple[float | None, ...]

    @override
    def _tree_label(self) -> str:
        return f"{super(RigidScanPoint, self)._tree_label()} {self.number}"

    @override
    def _tree_parameters(self) -> NodeDetails:
        return {
            **super(RigidScanPoint, self)._tree_parameters(),
            "coordinates": str(self.coordinates),
        }


@dataclass(slots=True, kw_only=True)
class ScanPoint(Node):
    number: int
    coordinates: tuple[float | None, ...]

    @override
    def _tree_label(self) -> str:
        return f"{super(ScanPoint, self)._tree_label()} {self.number}"

    @override
    def _tree_parameters(self) -> NodeDetails:
        return {"coordinates": str(self.coordinates), "energy (Eh)": self.energy}

    @property
    def optimization(self) -> Optimization | None:
        return next((n for n in self.children if isinstance(n, Optimization)), None)

    @property
    def energy(self) -> float | None:
        opt = self.optimization
        final = opt.final_evaluation if opt else None
        return final.energy if final else None


@dataclass(frozen=True, slots=True)
class ScanProfile:
    numbers: tuple[int, ...]
    coordinates: tuple[tuple[float | None, ...], ...]
    energies: tuple[float | None, ...]


@dataclass(slots=True, kw_only=True)
class Scan(Node):
    method: Literal["relaxed", "rigid"]
    axes: list[ScanAxis] = field(default_factory=list)
    expected_points: int | None = None
    expected_axes: int | None = None
    done: bool = False
    passed_maximum: bool = False

    @override
    def _tree_parameters(self) -> NodeDetails:
        return {
            "method": self.method,
            "expected_points": self.expected_points,
            "done": self.done,
        }

    @property
    def stopped_early(self) -> bool:
        return (
            self.done
            and self.expected_points is not None
            and len(self.points) < self.expected_points
        )

    @property
    def points(self) -> list[ScanPoint | RigidScanPoint]:
        return [p for p in self.children if isinstance(p, (ScanPoint, RigidScanPoint))]

    def profile(self) -> ScanProfile:
        """A snapshot of observed points. Never substitute a cycle for the final energy."""
        points = self.points
        return ScanProfile(
            tuple(p.number for p in points),
            tuple(p.coordinates for p in points),
            tuple(p.energy for p in points),
        )
