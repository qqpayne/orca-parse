"""Line patterns for electronic structure and molecular properties."""

from ...core.geometry import ATOM_ROW
from ...core.lexicon import Rule
from ...core.source import NUMBER, number
from . import tokens as T


def _algorithm(heading: str) -> str:
    return "DIIS" if heading.startswith("DIIS") else "SOSCF"


def _positive(negative: str) -> bool:
    return not negative


def _dispersion(version: str) -> str:
    return "D" + version


RULES = (
    Rule(T.SP, r"\*+\s*Single Point Calculation\s*\*+"),
    Rule(T.Engrad, r"\*+\s*Energy\+Gradient Calculation\s*\*+"),
    Rule(
        T.SCFHeader,
        r"Iteration\s+Energy \(Eh\)\s+Delta-E\s+RMSDP\s+MaxDP\s+(?P<algorithm>DIISErr\s+Damp|MaxGrad)\s+Time\(sec\)",
        algorithm=_algorithm,
    ),
    Rule(
        T.SCFResult,
        r"\**\s*SCF\s+(?P<converged>NOT )?CONVERGED AFTER\s+(?P<cycles>\d+)\s+CYCLES?\s*\**",
        converged=_positive,
        cycles=int,
    ),
    Rule(T.SCFTotal, r"TOTAL SCF ENERGY"),
    Rule(
        T.TotalEnergy,
        rf"Total Energy\s*:\s*(?P<energy>{NUMBER})\s+Eh\b.*",
        energy=number,
    ),
    Rule(T.SCFEnd, r"Finished LeanSCF after\b.*"),
    Rule(T.Geometry, r"CARTESIAN COORDINATES \(ANGSTROEM\)"),
    Rule(T.Atom, ATOM_ROW, x=number, y=number, z=number),
    Rule(T.Gradient, r"CARTESIAN GRADIENT"),
    Rule(
        T.GradientRow,
        rf"\d+\s+\S+\s*:\s*(?P<x>{NUMBER})\s+(?P<y>{NUMBER})\s+(?P<z>{NUMBER})",
        x=number,
        y=number,
        z=number,
    ),
    Rule(
        T.GradientNorm,
        rf"Norm of the Cartesian gradient\s*\.{{3}}\s*(?P<value>{NUMBER})",
        value=number,
    ),
    Rule(
        T.GradientRms,
        rf"RMS gradient\s*\.{{3}}\s*(?P<value>{NUMBER})",
        value=number,
    ),
    Rule(
        T.GradientMax,
        rf"MAX gradient\s*\.{{3}}\s*(?P<value>{NUMBER})",
        value=number,
    ),
    Rule(
        T.Dipole,
        rf"Total Dipole Moment\s*:\s*(?P<x>{NUMBER})\s+(?P<y>{NUMBER})\s+(?P<z>{NUMBER})",
        x=number,
        y=number,
        z=number,
    ),
    Rule(
        T.DipoleAu,
        rf"Magnitude \(a\.u\.\)\s*:\s*(?P<value>{NUMBER})",
        value=number,
    ),
    Rule(
        T.DipoleDebye,
        rf"Magnitude \(Debye\)\s*:\s*(?P<value>{NUMBER})",
        value=number,
    ),
    Rule(
        T.Solvent,
        rf"(?P<label>CPCM Dielectric|SMD CDS \(Gcds\))\s*:\s*(?P<energy>{NUMBER})\s+Eh\b.*",
        energy=number,
    ),
    Rule(T.DispersionMethod, r"DFTD(?P<method>[34])\s+V.*", method=_dispersion),
    Rule(T.BJDamping, r"USING Becke-Johnson damping"),
    Rule(
        T.Correction,
        rf"(?P<label>Dispersion|gCP) correction\s+(?P<energy>{NUMBER})",
        energy=number,
    ),
    Rule(
        T.MP2,
        rf"MP2 CORRELATION ENERGY\s*:\s*(?P<energy>{NUMBER})\s+Eh",
        energy=number,
    ),
    Rule(
        T.FinalEnergy,
        rf"FINAL SINGLE POINT ENERGY\s+(?P<energy>{NUMBER})",
        energy=number,
    ),
)
