"""Scan tokens."""

from dataclasses import dataclass

from ...core.geometry import GeneralizedInternalCoordinate, InternalCoordinate
from ...core.tokens import Token


@dataclass(frozen=True, slots=True)
class AxisCount(Token):
    count: int


@dataclass(frozen=True, slots=True)
class ScanMaximum(Token):
    pass


@dataclass(frozen=True, slots=True)
class Rigid(Token):
    pass


@dataclass(frozen=True, slots=True)
class RigidAxis(Token):
    name: str
    start_value: float
    end_value: float
    steps: int


@dataclass(frozen=True, slots=True)
class RigidPoint(Token):
    number: int


@dataclass(frozen=True, slots=True)
class RigidValue(Token):
    name: str
    value: float


@dataclass(frozen=True, slots=True)
class Relaxed(Token):
    pass


@dataclass(frozen=True, slots=True)
class RelaxedAxis(Token):
    coordinate: InternalCoordinate | GeneralizedInternalCoordinate
    start_value: float
    end_value: float
    steps: int


@dataclass(frozen=True, slots=True)
class ScanSize(Token):
    count: int


@dataclass(frozen=True, slots=True)
class RelaxedPoint(Token):
    number: int


@dataclass(frozen=True, slots=True)
class RelaxedValue(Token):
    coordinate: InternalCoordinate | GeneralizedInternalCoordinate
    value: float


@dataclass(frozen=True, slots=True)
class ScanDone(Token):
    pass


@dataclass(frozen=True, slots=True)
class Refinement(Token):
    pass


@dataclass(frozen=True, slots=True)
class RefinementCoordinate(Token):
    coordinate: InternalCoordinate | GeneralizedInternalCoordinate
    value: float


@dataclass(frozen=True, slots=True)
class SelectedPoint(Token):
    number: int
