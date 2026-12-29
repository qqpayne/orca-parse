"""Frequency and thermochemistry tokens."""

from dataclasses import dataclass

from ...core.tokens import Token


@dataclass(frozen=True, slots=True)
class Freq(Token):
    pass


@dataclass(frozen=True, slots=True)
class Numfreq(Token):
    pass


@dataclass(frozen=True, slots=True)
class Modes(Token):
    pass


@dataclass(frozen=True, slots=True)
class Mode(Token):
    number: int
    frequency: float
    imaginary: bool


@dataclass(frozen=True, slots=True)
class NormalModes(Token):
    pass


@dataclass(frozen=True, slots=True)
class Thermochemistry(Token):
    temperature: float


@dataclass(frozen=True, slots=True)
class Pressure(Token):
    value: float


@dataclass(frozen=True, slots=True)
class ZPE(Token):
    value: float


@dataclass(frozen=True, slots=True)
class Enthalpy(Token):
    value: float


@dataclass(frozen=True, slots=True)
class EntropyTerm(Token):
    value: float


@dataclass(frozen=True, slots=True)
class GibbsFreeEnergy(Token):
    value: float


@dataclass(frozen=True, slots=True)
class IR(Token):
    pass


@dataclass(frozen=True, slots=True)
class IRRow(Token):
    number: int
    intensity: float
