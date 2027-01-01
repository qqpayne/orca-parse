"""Branch iteration tables and IRC PATH SUMMARY use distinct numbering."""

from dataclasses import dataclass

from ...core.builder import EnterHook, Scope, TokenConsumer
from ...core.syntax import Expr
from ...core.tokens import Numbers, Token
from . import grammar
from . import tokens as T
from .model import IRC, IRCBranch, IRCDirection, IRCStep


def _irc(scope: Scope, first: Token) -> None:
    scope.open(IRC, first)


def _branch(scope: Scope, first: Token) -> TokenConsumer:
    assert isinstance(first, T.IRCBranch)
    branch = scope.open(IRCBranch, first, direction=IRCDirection(first.direction))
    consumer = _BranchConsumer(branch)
    scope.on_exit = consumer.complete
    return consumer


@dataclass(slots=True)
class _BranchConsumer:
    branch: IRCBranch
    is_v7: bool = False

    def __call__(self, token: Token) -> None:
        match token:
            case T.IRCHeaderV6() | T.IRCHeaderV7():
                self.branch.coordinate_labels = token.coordinate_labels
                self.is_v7 = isinstance(token, T.IRCHeaderV7)
            case Numbers():
                step = _step(token, self.is_v7)
                if step is not None:
                    self.branch.steps.append(step)
            case T.IRCSuccess() | T.IRCLimit():
                self.branch.converged = isinstance(token, T.IRCSuccess)
                self.branch.sources["converged"] = token.span

    def complete(self, boundary: Token) -> None:
        # ORCA v7 omitted explicit IRC convergance. Absences of limit message = convergence.
        if self.is_v7 and self.branch.converged is None:
            self.branch.converged = True
            self.branch.sources["converged"] = boundary.span


def _step(token: Numbers, has_displacements: bool) -> IRCStep | None:
    index = token.index
    row = token.numbers
    if index is None or len(row) < (8 if has_displacements else 5):
        return None
    energy, relative, maximum, rms, *coordinates = map(float, row[1:])
    max_displacement = rms_displacement = displacement = None
    if has_displacements:
        max_displacement, rms_displacement, displacement, *coordinates = coordinates
    return IRCStep(
        index,
        energy,
        relative,
        maximum,
        rms,
        tuple(coordinates),
        token.span,
        max_displacement=max_displacement,
        rms_displacement=rms_displacement,
        displacement=displacement,
    )


ENTER_HOOKS: dict[Expr, EnterHook] = {grammar.irc: _irc, grammar.branch: _branch}
