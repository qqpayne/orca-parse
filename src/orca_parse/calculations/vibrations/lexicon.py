"""Line patterns for vibrations and thermochemistry."""

from ...core.lexicon import Rule
from ...core.source import NUMBER, number
from . import tokens as T

RULES = (
    Rule(T.Freq, r"SCF HESSIAN"),
    Rule(T.Numfreq, r"ORCA NUMERICAL FREQUENCIES"),
    Rule(T.Modes, r"VIBRATIONAL FREQUENCIES"),
    Rule(
        T.Mode,
        rf"(?P<number>\d+):\s*(?P<frequency>{NUMBER})\s+cm\*\*-1(?:\s+(?P<imaginary>\*+imaginary mode\*+))?",
        number=int,
        frequency=number,
        imaginary=bool,
    ),
    Rule(T.NormalModes, r"NORMAL MODES"),
    Rule(
        T.Thermochemistry,
        rf"THERMOCHEMISTRY AT\s+(?P<temperature>{NUMBER})\s*K",
        temperature=number,
    ),
    Rule(
        T.Pressure,
        rf"Pressure\s+\.{{3}}\s*(?P<value>{NUMBER})\s+atm",
        value=number,
    ),
    Rule(
        T.ZPE,
        rf"Zero point energy\s+\.{{3}}\s*(?P<value>{NUMBER})\s+Eh\b.*",
        value=number,
    ),
    Rule(
        T.Enthalpy,
        rf"Total Enthalpy\s+\.{{3}}\s*(?P<value>{NUMBER})\s+Eh\b.*",
        value=number,
    ),
    Rule(
        T.EntropyTerm,
        rf"Final entropy term\s+\.{{3}}\s*(?P<value>{NUMBER})\s+Eh\b.*",
        value=number,
    ),
    Rule(
        T.GibbsFreeEnergy,
        rf"Final Gibbs free energy\s+\.{{3}}\s*(?P<value>{NUMBER})\s+Eh\b.*",
        value=number,
    ),
    Rule(T.IR, r"IR SPECTRUM"),
    Rule(
        T.IRRow,
        rf"(?P<number>\d+):\s*{NUMBER}\s+{NUMBER}\s+(?P<intensity>{NUMBER})\s+{NUMBER}\s+\(.*\)",
        number=int,
        intensity=number,
    ),
)
