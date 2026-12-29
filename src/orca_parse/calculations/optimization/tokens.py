"""Optimization tokens."""

from dataclasses import dataclass

from ...core.tokens import Token


@dataclass(frozen=True, slots=True)
class OptSettings(Token):
    pass


@dataclass(frozen=True, slots=True)
class Endpoint(Token):
    role: str


@dataclass(frozen=True, slots=True)
class TSOptimization(Token):
    pass


@dataclass(frozen=True, slots=True)
class Refinement(Token):
    pass


@dataclass(frozen=True, slots=True)
class SelectedPoint(Token):
    number: int


@dataclass(frozen=True, slots=True)
class Optimization(Token):
    pass


@dataclass(frozen=True, slots=True)
class Cycle(Token):
    number: int


@dataclass(frozen=True, slots=True)
class OptConverged(Token):
    pass


@dataclass(frozen=True, slots=True)
class FinalEvaluation(Token):
    pass


@dataclass(frozen=True, slots=True)
class TSMode(Token):
    pass


@dataclass(frozen=True, slots=True)
class Criteria(Token):
    pass


@dataclass(frozen=True, slots=True)
class Criterion(Token):
    label: str
    value: float
    tolerance: float
    converged: bool


@dataclass(frozen=True, slots=True)
class OptLimit(Token):
    pass


@dataclass(frozen=True, slots=True)
class RelaxationStep(Token):
    pass
