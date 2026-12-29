"""NEB productions."""

from ...core.syntax import choice, one_or_more, rule
from ...core.tokens import Blank, Numbers
from ..evaluation.tokens import Atom
from . import tokens as T

neb_geometry = rule("NEBGeometry", T.NEBGeometry, one_or_more(Atom), Blank)
neb_table = rule("NEBTable", T.NEBHeader, one_or_more(T.NEBIteration))
neb_profile = rule(
    "NEBProfile",
    T.NEBProfile,
    one_or_more(choice(Numbers, T.NEBHighlight)),
    Blank,
)
neb = rule(
    "NEB",
    neb_geometry, # reagent
    neb_geometry, # product
    T.NEBSettings,
    T.NEBMethod,
    T.NEBOptimization,
    one_or_more(neb_table),
    choice(T.NEBConverged, T.NEBLimit),
    neb_profile,
    neb_geometry,
)
