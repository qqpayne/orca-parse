"""Vibrations productions."""

from ...core.syntax import choice, many, optional, rule, seq
from . import tokens as T

thermo = rule(
    "Thermochemistry",
    T.Thermochemistry,
    T.Pressure,
    T.ZPE,
    T.Enthalpy,
    T.EntropyTerm,
    T.GibbsFreeEnergy,
)
modes = rule("Modes", T.Modes, many(T.Mode), optional(T.NormalModes))
spectrum = rule("Spectrum", T.IR, many(T.IRRow))
vibrations = rule(
    "Vibrations",
    choice(seq(choice(T.Freq, T.Numfreq), optional(modes, greedy=True)), modes),
    optional(spectrum),
    many(thermo),
)
frequencies = rule("Frequencies", vibrations)
hessian = rule("Hessian", vibrations)
