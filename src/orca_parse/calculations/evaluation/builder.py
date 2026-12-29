"""Electronic iterations, energies and molecular properties."""

from dataclasses import dataclass
from functools import partial

from ...core.builder import EnterHook, Scope, TokenConsumer
from ...core.geometry import Atom, Geometry
from ...core.syntax import Expr
from ...core.tokens import Numbers, Token
from . import grammar
from . import tokens as T
from .model import SCF, Dipole, EnergyTerm, Evaluation, Gradient, SCFIteration


def atom_rows(geometry: Geometry, token: Token) -> None:
    if isinstance(token, T.Atom):
        geometry.atoms.append(
            Atom(token.symbol, (token.x, token.y, token.z), token.span)
        )


def _geometry(scope: Scope, header: Token) -> TokenConsumer:
    evaluation = scope.node
    assert isinstance(evaluation, Evaluation)
    evaluation.geometry = Geometry()
    evaluation.sources["geometry"] = header.span
    return partial(atom_rows, evaluation.geometry)


def _scf_table(scope: Scope, header: Token) -> TokenConsumer:
    assert isinstance(scope.node, SCF) and isinstance(header, T.SCFHeader)
    return partial(_scf_row, scope.node, header.algorithm)


def _scf_row(scf: SCF, algorithm: str, token: Token) -> None:
    if not isinstance(token, Numbers):
        return
    index = token.index
    values = token.numbers
    diis = algorithm == "DIIS"
    if index is None or len(values) != (8 if diis else 7):
        return
    energy, delta, rms, maximum, error, *tail = map(float, values[1:])
    scf.iterations.append(
        SCFIteration(
            number=index,
            algorithm=algorithm,
            energy=energy,
            delta_energy=delta,
            rms_dp=rms,
            max_dp=maximum,
            diis_error=error if diis else None,
            damping=tail[0] if diis else None,
            max_gradient=None if diis else error,
            time_seconds=tail[-1],
            source=token.span,
        )
    )


def _scf(scope: Scope, first: Token) -> TokenConsumer:
    evaluation = scope.node
    assert isinstance(evaluation, Evaluation)
    scf = scope.open(SCF, first)
    return partial(_consume_scf, scf, evaluation)


def _consume_scf(scf: SCF, evaluation: Evaluation, token: Token) -> None:
    match token:
        case T.SCFResult():
            scf.converged = token.converged
            scf.reported_cycles = token.cycles
            scf.sources["converged"] = token.span
        case T.TotalEnergy():
            scf.energy = token.energy
            scf.sources["energy"] = token.span
        case T.Solvent():
            name = "CPCM" if token.label.startswith("CPCM") else "SMD CDS"
            evaluation.energy_terms.append(
                EnergyTerm(name, token.energy, True, token.span)
            )


def _correction(scope: Scope, first: Token) -> TokenConsumer:
    evaluation = scope.node
    assert isinstance(evaluation, Evaluation)
    method = first.method if isinstance(first, T.DispersionMethod) else None
    return _Correction(evaluation, method)


@dataclass(slots=True)
class _Correction:
    evaluation: Evaluation
    method: str | None

    def __call__(self, token: Token) -> None:
        match token:
            case T.BJDamping() if self.method == "D3":
                self.method = "D3BJ"
            case T.Correction() | T.MP2():
                if isinstance(token, T.MP2):
                    name = "MP2"
                elif token.label == "Dispersion" and self.method:
                    name = self.method
                else:
                    name = token.label
                self.evaluation.energy_terms.append(
                    EnergyTerm(name, token.energy, False, token.span)
                )


def _stage(scope: Scope, first: Token) -> TokenConsumer:
    evaluation = scope.open(Evaluation, first)
    if isinstance(first, T.SP):
        evaluation.method = "sp"
    elif isinstance(first, T.Engrad):
        evaluation.method = "engrad"
    return partial(_consume, evaluation)


def _evaluation(scope: Scope, first: Token) -> TokenConsumer:
    assert isinstance(scope.node, Evaluation)
    return partial(_consume, scope.node)


def _consume(evaluation: Evaluation, token: Token) -> None:
    match token:
        case T.FinalEnergy():
            evaluation.energy = token.energy
            evaluation.sources["energy"] = token.span
        case T.Gradient():
            evaluation.gradient = Gradient()
            evaluation.sources["gradient"] = token.span
        case T.GradientRow() if evaluation.gradient:
            evaluation.gradient.vectors.append((token.x, token.y, token.z))
        case T.GradientNorm() if evaluation.gradient:
            evaluation.gradient.norm = token.value
            evaluation.sources["gradient_norm"] = token.span
        case T.GradientRms() if evaluation.gradient:
            evaluation.gradient.rms = token.value
            evaluation.sources["gradient_rms"] = token.span
        case T.GradientMax() if evaluation.gradient:
            evaluation.gradient.maximum = token.value
            evaluation.sources["gradient_max"] = token.span
        case T.Dipole():
            evaluation.dipole = Dipole((token.x, token.y, token.z))
            evaluation.sources["dipole"] = token.span
        case T.DipoleAu() if evaluation.dipole:
            evaluation.dipole.magnitude_au = token.value
            evaluation.sources["dipole_au"] = token.span
        case T.DipoleDebye() if evaluation.dipole:
            evaluation.dipole.magnitude_debye = token.value
            evaluation.sources["dipole_debye"] = token.span


ENTER_HOOKS: dict[Expr, EnterHook] = {
    grammar.single: _stage,
    grammar.engrad: _stage,
    grammar.bare: _stage,
    grammar.evaluation: _evaluation,
    grammar.geometry: _geometry,
    grammar.scf: _scf,
    grammar.scf_table: _scf_table,
    grammar.correction: _correction,
}
