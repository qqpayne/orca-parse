"""NEB productions."""

from ...core.syntax import choice, many, one_or_more, optional, rule
from ...core.tokens import Blank, Numbers
from ..evaluation.tokens import Atom
from . import tokens as T

neb_geometry = rule("NEBGeometry", T.NEBGeometry, many(Atom), optional(Blank))
neb_table = rule("NEBTable", T.NEBHeader, one_or_more(T.NEBIteration))
neb_profile = rule(
    "NEBProfile",
    T.NEBProfile,
    many(choice(Numbers, T.NEBHighlight)),
    optional(Blank),
)
neb = rule(
    "NEB",
    many(neb_geometry),
    T.NEB,
    optional(T.NEBMethod),
    optional(T.NEB),
    one_or_more(neb_table),
    choice(T.NEBConverged, T.NEBLimit),
    optional(neb_profile),
    optional(neb_geometry, greedy=True),
)
