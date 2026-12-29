"""NEB tokens."""

from dataclasses import dataclass

from ...core.tokens import Token


@dataclass(frozen=True, slots=True)
class NEBLimit(Token):
    pass


@dataclass(frozen=True, slots=True)
class NEBGeometry(Token):
    label: str


@dataclass(frozen=True, slots=True)
class NEBSettings(Token):
    pass


@dataclass(frozen=True, slots=True)
class NEBOptimization(Token):
    pass


@dataclass(frozen=True, slots=True)
class NEBMethod(Token):
    method: str


@dataclass(frozen=True, slots=True)
class NEBHeader(Token):
    role: str


@dataclass(frozen=True, slots=True)
class NEBIteration(Token):
    algorithm: str
    number: int
    image: int
    barrier: float
    max_force: float
    rms_force: float
    path_length: float
    max_ci_force: float | None
    rms_ci_force: float | None


@dataclass(frozen=True, slots=True)
class NEBConverged(Token):
    pass


@dataclass(frozen=True, slots=True)
class NEBProfile(Token):
    pass


@dataclass(frozen=True, slots=True)
class NEBHighlight(Token):
    number: int
    distance: float
    energy: float
    relative_energy: float
    max_force: float
    rms_force: float
    role: str
