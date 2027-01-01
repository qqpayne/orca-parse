"""Cartesian geometry and internal coordinate notation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, cast

from .source import NUMBER, Span, number

type Vector = tuple[float, float, float]
type CoordinateKind = Literal["bond", "angle", "dihedral"]


@dataclass(frozen=True, slots=True)
class InternalCoordinate:
    kind: CoordinateKind
    atoms: tuple[int, ...]

    @classmethod
    def from_orca(cls, kind: str, atoms: tuple[int, ...]) -> InternalCoordinate:
        """Normalize the coordinate name printed by ORCA."""
        return cls(cast(CoordinateKind, kind.lower()), atoms)

    @property
    def unit(self) -> str:
        return "angstrom" if self.kind == "bond" else "degree"

    def __str__(self) -> str:
        return f"{self.kind}({', '.join(map(str, self.atoms))})"


@dataclass(frozen=True, slots=True)
class GeneralizedInternalCoordinate:
    """Zero-based reference to a coordinate defined in %geom Add_GIC."""

    index: int
    kind = "gic"
    unit = None

    def __str__(self) -> str:
        return f"gic({self.index})"


@dataclass(frozen=True, slots=True)
class Parameter:
    name: str

    def __str__(self) -> str:
        return self.name


type Coordinate = InternalCoordinate | GeneralizedInternalCoordinate | Parameter


@dataclass(frozen=True, slots=True)
class CoordinateValue:
    coordinate: Coordinate
    value: float
    source: Span

    def __str__(self) -> str:
        suffix = ""
        if isinstance(self.coordinate, InternalCoordinate):
            suffix = "°" if self.coordinate.unit == "degree" else " Å"
        return f"{self.coordinate} at {self.value}{suffix}"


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
