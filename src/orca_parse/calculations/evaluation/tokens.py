"""Electronic evaluation tokens."""

from dataclasses import dataclass

from ...core.tokens import Token


@dataclass(frozen=True, slots=True)
class SP(Token):
    pass


@dataclass(frozen=True, slots=True)
class Engrad(Token):
    pass


@dataclass(frozen=True, slots=True)
class SCFHeader(Token):
    algorithm: str


@dataclass(frozen=True, slots=True)
class SCFResult(Token):
    converged: bool
    cycles: int


@dataclass(frozen=True, slots=True)
class SCFTotal(Token):
    pass


@dataclass(frozen=True, slots=True)
class TotalEnergy(Token):
    energy: float


@dataclass(frozen=True, slots=True)
class SCFEnd(Token):
    pass


@dataclass(frozen=True, slots=True)
class Geometry(Token):
    pass


@dataclass(frozen=True, slots=True)
class Atom(Token):
    symbol: str
    x: float
    y: float
    z: float


@dataclass(frozen=True, slots=True)
class Gradient(Token):
    pass


@dataclass(frozen=True, slots=True)
class GradientRow(Token):
    x: float
    y: float
    z: float


@dataclass(frozen=True, slots=True)
class GradientNorm(Token):
    value: float


@dataclass(frozen=True, slots=True)
class GradientRms(Token):
    value: float


@dataclass(frozen=True, slots=True)
class GradientMax(Token):
    value: float


@dataclass(frozen=True, slots=True)
class Dipole(Token):
    x: float
    y: float
    z: float


@dataclass(frozen=True, slots=True)
class DipoleAu(Token):
    value: float


@dataclass(frozen=True, slots=True)
class DipoleDebye(Token):
    value: float


@dataclass(frozen=True, slots=True)
class Solvent(Token):
    label: str
    energy: float


@dataclass(frozen=True, slots=True)
class DispersionMethod(Token):
    method: str


@dataclass(frozen=True, slots=True)
class BJDamping(Token):
    pass


@dataclass(frozen=True, slots=True)
class Correction(Token):
    label: str
    energy: float


@dataclass(frozen=True, slots=True)
class MP2(Token):
    energy: float


@dataclass(frozen=True, slots=True)
class FinalEnergy(Token):
    energy: float
