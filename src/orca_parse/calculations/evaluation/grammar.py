"""Evaluation productions."""

from ...core.syntax import choice, many, one_or_more, optional, rule, seq
from ...core.tokens import Blank, Numbers
from . import tokens as T

geometry = rule("Geometry", T.Geometry, one_or_more(T.Atom), Blank)
scf_table = rule("SCFTable", T.SCFHeader, many(Numbers), optional(Blank))
scf_energy = rule("SCFEnergy", T.SCFTotal, T.TotalEnergy, many(T.Solvent))
scf = rule("SCF", one_or_more(scf_table), T.SCFResult, scf_energy, T.SCFEnd)
correction = rule(
    "EnergyTerm",
    choice(
        T.MP2,
        seq(
            optional(seq(T.DispersionMethod, optional(T.BJDamping))),
            T.Correction,
        ),
    ),
)
gradient = rule(
    "Gradient",
    optional(seq(T.GradientRms, T.GradientMax)),
    T.Gradient,
    one_or_more(T.GradientRow),
    T.GradientNorm,
    T.GradientRms,
    T.GradientMax,
)
dipole = rule("Dipole", T.Dipole, T.DipoleAu, T.DipoleDebye)
energy = rule("Energy", one_or_more(scf), many(correction), T.FinalEnergy)
properties = rule("Properties", optional(gradient), optional(dipole))
evaluation = rule("Evaluation", optional(geometry), energy, properties)
single = rule("SinglePoint", T.SP, evaluation)
engrad = rule("EnergyGradient", T.Engrad, evaluation)
