"""IRC productions."""

from ...core.syntax import choice, one_or_more, optional, rule
from ...core.tokens import Blank, Numbers
from ..vibrations.grammar import hessian
from . import tokens as T

branch = rule(
    "IRCBranch",
    T.IRCBranch,
    T.IRCHeader,
    one_or_more(Numbers),
    Blank,
    choice(T.IRCSuccess, T.IRCLimit),
)
irc = rule("IRC", T.IRC, optional(hessian), one_or_more(branch), T.IRCSummary)
