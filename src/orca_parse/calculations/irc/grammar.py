"""IRC productions."""

from ...core.syntax import choice, one_or_more, optional, rule, seq
from ...core.tokens import Blank, Numbers
from ..vibrations.grammar import hessian
from . import tokens as T

steps = one_or_more(Numbers)
branch = rule(
    "IRCBranch",
    T.IRCBranch,
    choice( # in ORCA 7 there are no IRCSuccess message anymore 
        seq(T.IRCHeaderV6, steps, Blank, choice(T.IRCSuccess, T.IRCLimit)),
        seq(T.IRCHeaderV7, steps, Blank, optional(T.IRCLimit)), 
    ),
)
irc = rule("IRC", T.IRC, optional(hessian), one_or_more(branch), T.IRCSummary)
