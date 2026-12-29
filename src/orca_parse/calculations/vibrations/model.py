"""Auxiliary Hessians, frequency stages and thermochemistry."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, override

from ...core.source import Span
from ...core.tree import Node, NodeDetails


@dataclass(slots=True)
class Mode:
    number: int
    frequency: float
    imaginary: bool
    source: Span
    ir_intensity: float | None = None
    ir_source: Span | None = None


@dataclass(slots=True, kw_only=True)
class Vibrations(Node):
    method: Literal["freq", "numfreq"] | None = None
    expected_modes: int | None = None
    modes: list[Mode] = field(default_factory=list)
    table_ended: bool = False

    @override
    def _tree_parameters(self) -> NodeDetails:
        return {
            "method": self.method,
            "modes": len(self.modes),
            "imaginary_modes": len(self.imaginary_modes),
        }

    def mode(self, number: int) -> Mode | None:
        if 0 <= number < len(self.modes) and self.modes[number].number == number:
            return self.modes[number]
        return next((m for m in self.modes if m.number == number), None)

    @property
    def modes_complete(self) -> bool:
        if not self.modes:
            return False
        if self.expected_modes is not None:
            if len(self.modes) != self.expected_modes:
                return False
        elif not self.table_ended:
            return False
        return all(mode.number == index for index, mode in enumerate(self.modes))

    @property
    def thermochemistry(self) -> list[Thermochemistry]:
        return self.children_of(Thermochemistry)

    @property
    def imaginary_modes(self) -> list[Mode]:
        return [mode for mode in self.modes if mode.imaginary]


@dataclass(slots=True, kw_only=True)
class Hessian(Vibrations):
    """Auxiliary Hessian used inside a calculation, e.g. an OptTS cycle."""


@dataclass(slots=True, kw_only=True)
class Frequencies(Vibrations):
    """A separate frequency stage."""


@dataclass(slots=True, kw_only=True)
class Thermochemistry(Node):
    """Temperature in K, pressure in atm, energy terms in Eh."""

    temperature: float
    pressure: float | None = None
    zpe: float | None = None
    enthalpy: float | None = None
    entropy_term: float | None = None
    gibbs_free_energy: float | None = None

    @override
    def _tree_parameters(self) -> NodeDetails:
        return {
            "temperature (K)": self.temperature,
            "pressure (atm)": self.pressure,
            "zpe (Eh)": self.zpe,
            "enthalpy (Eh)": self.enthalpy,
            "gibbs_free_energy (Eh)": self.gibbs_free_energy,
        }

    @property
    def entropy(self) -> float | None:
        """Entropy in Eh/K, derived from the printed T*S."""
        if self.entropy_term is None or self.temperature <= 0:
            return None
        return self.entropy_term / self.temperature
