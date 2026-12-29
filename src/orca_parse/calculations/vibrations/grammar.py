"""Vibrations productions."""

from ...core.syntax import choice, one_or_more, optional, rule, seq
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
modes = rule("Modes", T.Modes, one_or_more(T.Mode), T.NormalModes)
spectrum = rule("Spectrum", T.IR, one_or_more(T.IRRow))
vibrations = rule(
    "Vibrations",
    choice(T.Freq, T.Numfreq),
    optional(seq(modes, spectrum)),
    one_or_more(thermo),
)
frequencies = rule("Frequencies", vibrations)
hessian = rule("Hessian", vibrations)
