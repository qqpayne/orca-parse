"""Evaluation productions."""

from ...core.syntax import choice, many, optional, rule, seq
from ...core.tokens import Blank, Numbers
from . import tokens as T

geometry = rule("Geometry", T.Geometry, many(T.Atom), optional(Blank))
scf_table = rule("SCFTable", T.SCFHeader, many(Numbers), optional(Blank))
scf_energy = rule("SCFEnergy", T.SCFTotal, T.TotalEnergy, many(T.Solvent))
scf = rule(
    "SCF",
    choice(
        seq(many(scf_table), T.SCFResult, optional(scf_energy)),
        scf_energy,
    ),
    T.SCFEnd,
)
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
    many(T.GradientRow),
    T.GradientNorm,
    T.GradientRms,
    T.GradientMax,
)
dipole = rule("Dipole", T.Dipole, optional(T.DipoleAu), optional(T.DipoleDebye))
energy = rule("Energy", many(scf), many(correction), T.FinalEnergy)
properties = rule("Properties", optional(gradient), optional(dipole))
evaluation = rule(
    "Evaluation", optional(geometry), optional(energy, greedy=True), properties
)
single = rule("SinglePoint", T.SP, evaluation)
engrad = rule("EnergyGradient", T.Engrad, evaluation)
bare = rule(
    "BareEvaluation",
    choice(seq(scf, energy), T.FinalEnergy),
    properties,
)
