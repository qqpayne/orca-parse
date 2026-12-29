"""IRC productions."""

from ...core.syntax import choice, many, one_or_more, optional, rule, seq
from ...core.tokens import Blank, Numbers
from ..vibrations.grammar import hessian
from . import tokens as T

branch = rule(
    "IRCBranch",
    T.IRCBranch,
    T.IRCHeader,
    many(Numbers),
    optional(Blank),
    choice(T.IRCSuccess, T.IRCLimit),
)
irc = rule(
    "IRC",
    optional(seq(T.IRC, optional(hessian))),
    one_or_more(branch, greedy=True),
    optional(T.IRCSummary),
)
