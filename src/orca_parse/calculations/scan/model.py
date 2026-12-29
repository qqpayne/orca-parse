"""Scan axes, rigid and relaxed points, and observed energy profiles."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from ...core.geometry import Coordinate, CoordinateValue
from ...core.source import Span
from ...core.tree import Node, NodeDetails
from ..evaluation.model import Evaluation
from ..optimization.model import Optimization, TSOptimization


@dataclass(frozen=True, slots=True, kw_only=True)
class ScanAxis:
    coordinate: Coordinate
    start: float
    end: float
    steps: int
    source: Span


def _ordered_values(
    axes: tuple[ScanAxis, ...], observed: list[CoordinateValue]
) -> tuple[CoordinateValue | None, ...]:
    by_coordinate = {v.coordinate: v for v in observed}
    return tuple(by_coordinate.get(axis.coordinate) for axis in axes)


@dataclass(slots=True, kw_only=True)
class RigidScanPoint(Evaluation):
    number: int
    axes: tuple[ScanAxis, ...] = field(repr=False)
    parameters: list[CoordinateValue] = field(default_factory=list)

    @property
    def values(self) -> tuple[CoordinateValue | None, ...]:
        return _ordered_values(self.axes, self.parameters)

    @property
    def coordinates(self) -> tuple[float | None, ...]:
        return tuple(v.value if v is not None else None for v in self.values)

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
class RelaxedScanPoint(Optimization):
    number: int
    axes: tuple[ScanAxis, ...] = field(repr=False)

    @property
    def values(self) -> tuple[CoordinateValue | None, ...]:
        return _ordered_values(self.axes, self.fixed_coordinates)

    @property
    def coordinates(self) -> tuple[float | None, ...]:
        return tuple(v.value if v is not None else None for v in self.values)

    @override
    def _tree_label(self) -> str:
        return f"{type(self).__name__} {self.number}"

    @override
    def _tree_parameters(self) -> NodeDetails:
        return {
            **super(RelaxedScanPoint, self)._tree_parameters(),
            "energy (Eh)": self.energy,
        }

    @property
    def energy(self) -> float | None:
        final = self.final_evaluation
        return final.energy if final else None


@dataclass(frozen=True, slots=True)
class ScanProfile:
    numbers: tuple[int, ...]
    coordinates: tuple[tuple[float | None, ...], ...]
    energies: tuple[float | None, ...]


@dataclass(slots=True, kw_only=True)
class Scan(Node):
    _id_kind = "Scan"
    axes: list[ScanAxis] = field(default_factory=list)
    expected_points: int | None = None
    expected_axes: int | None = None
    done: bool = False
    passed_maximum: bool = False

    @override
    def _tree_parameters(self) -> NodeDetails:
        parameters: NodeDetails = {
            "expected_points": self.expected_points,
            "done": self.done,
        }
        if self.passed_maximum:
            parameters["observed_points"] = len(self.points)
            if self.stopped_early:
                parameters["stop_reason"] = "passed maximum"
        return parameters

    @property
    def stopped_early(self) -> bool:
        return (
            self.done
            and self.expected_points is not None
            and len(self.points) < self.expected_points
        )

    @property
    def points(self) -> list[RelaxedScanPoint | RigidScanPoint]:
        return [
            p for p in self.children if isinstance(p, (RelaxedScanPoint, RigidScanPoint))
        ]

    def profile(self) -> ScanProfile:
        """A snapshot of observed points. Never substitute a cycle for the final energy."""
        points = self.points
        return ScanProfile(
            tuple(p.number for p in points),
            tuple(p.coordinates for p in points),
            tuple(p.energy for p in points),
        )


@dataclass(slots=True, kw_only=True)
class TSRefinement(Optimization):
    _id_kind = Optimization.__name__


@dataclass(slots=True, kw_only=True)
class RigidScan(Scan):
    """A scan that evaluates each point at a fixed geometry."""


# Both classes use an instance dictionary so a live relaxed scan can gain TS fields.
@dataclass(kw_only=True)
class RelaxedScan(Scan):
    """A scan that optimizes the geometry at each point."""


@dataclass(kw_only=True)
class ScanTS(RelaxedScan):
    refinement: TSRefinement | None = field(default=None, repr=False)
    ts_optimization: TSOptimization | None = field(default=None, repr=False)
    selected_point_number: int | None = None

    @override
    def _tree_parameters(self) -> NodeDetails:
        return {
            **super(RelaxedScan, self)._tree_parameters(),
            "selected_point_number": self.selected_point_number,
        }

    @property
    def selected_point(self) -> RelaxedScanPoint | None:
        """Only the point explicitly selected by ORCA in ScanTS, even on an incomplete grid."""
        if self.selected_point_number is None:
            return None
        return next(
            (
                point
                for point in self.children_of(RelaxedScanPoint)
                if point.number == self.selected_point_number
            ),
            None,
        )
