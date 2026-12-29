"""Cartesian data shared by evaluations, reaction paths and XYZ files."""

from __future__ import annotations

from dataclasses import dataclass, field

from .source import NUMBER, Span, number

type Vector = tuple[float, float, float]


@dataclass(frozen=True, slots=True)
class Atom:
    symbol: str
    coordinates: Vector
    source: Span


@dataclass(slots=True)
class Geometry:
    """Cartesian coordinates in Å, in the order printed by ORCA."""

    atoms: list[Atom] = field(default_factory=list)

    @property
    def symbols(self) -> tuple[str, ...]:
        return tuple(atom.symbol for atom in self.atoms)

    @property
    def coordinates(self) -> tuple[Vector, ...]:
        return tuple(atom.coordinates for atom in self.atoms)


ATOM_ROW = rf"(?P<symbol>[A-Za-z][\w:().+-]*)\s+(?P<x>{NUMBER})\s+(?P<y>{NUMBER})\s+(?P<z>{NUMBER})"


def atom_from_row(fields: tuple[str, ...], source: Span) -> Atom:
    symbol, x, y, z = fields
    return Atom(symbol, (number(x), number(y), number(z)), source)
