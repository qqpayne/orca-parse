"""Branch iteration tables and IRC PATH SUMMARY use distinct numbering."""

from functools import partial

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
    return partial(_consume, branch)


def _consume(branch: IRCBranch, token: Token) -> None:
    match token:
        case T.IRCHeader():
            branch.coordinate_labels = token.coordinate_labels
        case Numbers():
            index = token.index
            row = token.numbers
            if len(row) < 5 or index is None:
                return
            energy, relative, maximum, rms, *coordinates = map(float, row[1:])
            branch.steps.append(
                IRCStep(
                    index,
                    energy,
                    relative,
                    maximum,
                    rms,
                    tuple(coordinates),
                    token.span,
                )
            )
        case T.IRCSuccess() | T.IRCLimit():
            branch.converged = isinstance(token, T.IRCSuccess)
            branch.sources["converged"] = token.span


ENTER_HOOKS: dict[Expr, EnterHook] = {grammar.irc: _irc, grammar.branch: _branch}
