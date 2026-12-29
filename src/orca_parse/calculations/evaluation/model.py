"""Energy evaluations, electronic iterations and molecular properties."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from ...core.geometry import Geometry, Vector
from ...core.source import Span
from ...core.tree import Node, NodeDetails


@dataclass(slots=True, kw_only=True)
class SCF(Node):
    iterations: list[SCFIteration] = field(default_factory=list)
    converged: bool | None = None
    reported_cycles: int | None = None
    energy: float | None = None

    @override
    def _tree_parameters(self) -> NodeDetails:
        if self.converged is False:
            return {"converged": False}
        return {}


@dataclass(frozen=True, slots=True)
class SCFIteration:
    number: int
    algorithm: str
    energy: float
    delta_energy: float
    rms_dp: float
    max_dp: float
    diis_error: float | None
    damping: float | None
    max_gradient: float | None
    time_seconds: float
    source: Span


@dataclass(slots=True, kw_only=True)
class Evaluation(Node):
    method: str | None = None
    energy: float | None = None

    geometry: Geometry | None = None
    gradient: Gradient | None = None
    dipole: Dipole | None = None

    energy_terms: list[EnergyTerm] = field(default_factory=list)

    @override
    def _tree_parameters(self) -> NodeDetails:
        return {"method": self.method, "energy (Eh)": self.energy}

    @property
    def scfs(self) -> list[SCF]:
        return self.children_of(SCF)

    @property
    def scf(self) -> SCF | None:
        return next(
            (child for child in reversed(self.children) if isinstance(child, SCF)), None
        )


@dataclass(slots=True)
class Gradient:
    """Cartesian gradient in Eh/bohr."""

    vectors: list[Vector] = field(default_factory=list)
    norm: float | None = None
    rms: float | None = None
    maximum: float | None = None


@dataclass(slots=True)
class Dipole:
    vector: Vector
    magnitude_au: float | None = None
    magnitude_debye: float | None = None


@dataclass(frozen=True, slots=True)
class EnergyTerm:
    """A printed contribution in Eh."""

    name: str
    value: float
    included_in_scf: bool
    source: Span
