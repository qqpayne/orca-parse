"""One iteration is a property of the entire NEB path."""

from functools import partial

from ...core.builder import EnterHook, Scope, TokenConsumer
from ...core.geometry import Geometry
from ...core.syntax import Expr
from ...core.tokens import Numbers, Token
from ..evaluation.builder import atom_rows
from . import grammar
from . import tokens as T
from .model import NEB, NEBImage, NEBImageRole, NEBIteration


def _geometry(scope: Scope, header: Token) -> TokenConsumer:
    neb = scope.node
    assert isinstance(neb, NEB) and isinstance(header, T.NEBGeometry)
    label = header.label
    key = label.lower() if label in ("REACTANT", "PRODUCT") else "peak_geometry"
    geometry = Geometry()
    setattr(neb, key, geometry)
    neb.sources[key] = header.span
    return partial(atom_rows, geometry)


def _table(scope: Scope, header: Token) -> TokenConsumer:
    assert isinstance(scope.node, NEB) and isinstance(header, T.NEBHeader)
    return partial(_iteration, scope.node, NEBImageRole(header.role))


def _iteration(neb: NEB, role: NEBImageRole, token: Token) -> None:
    if isinstance(token, T.NEBIteration):
        neb.iterations.append(
            NEBIteration(
                number=token.number,
                algorithm=token.algorithm,
                image=token.image,
                role=role,
                barrier=token.barrier,
                max_force=token.max_force,
                rms_force=token.rms_force,
                path_length=token.path_length,
                max_ci_force=token.max_ci_force,
                rms_ci_force=token.rms_ci_force,
                source=token.span,
            )
        )


def _neb(scope: Scope, first: Token) -> TokenConsumer:
    return partial(_consume, scope.open(NEB, first))


def _consume(neb: NEB, token: Token) -> None:
    match token:
        case T.NEBMethod():
            neb.method = "neb-ci" if token.method == "climbing image" else "neb"
        case T.NEBConverged() | T.NEBLimit():
            neb.converged = isinstance(token, T.NEBConverged)
            neb.sources["converged"] = token.span
        case T.NEBHighlight():
            neb.profile.append(
                NEBImage(
                    token.number,
                    token.distance,
                    token.energy,
                    token.relative_energy,
                    token.max_force,
                    token.rms_force,
                    NEBImageRole(token.role),
                    token.span,
                )
            )
        case Numbers():
            index = token.index
            row = token.numbers
            if len(row) < 6 or index is None:
                return
            distance, energy, relative, maximum, rms = map(float, row[1:6])
            neb.profile.append(
                NEBImage(
                    index, distance, energy, relative, maximum, rms, None, token.span
                )
            )


ENTER_HOOKS: dict[Expr, EnterHook] = {
    grammar.neb: _neb,
    grammar.neb_geometry: _geometry,
    grammar.neb_table: _table,
}
