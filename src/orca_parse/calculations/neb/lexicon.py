"""Line patterns for NEB images and iteration tables."""

from ...core.lexicon import Rule
from ...core.source import NUMBER, number
from . import tokens as T


def _optional_number(value: str) -> float | None:
    return number(value) if value else None


RULES = (
    Rule(T.NEBLimit, r"Unable to converge in\s+\d+\s+iterations?"),
    Rule(
        T.NEBGeometry,
        r"(?P<label>REACTANT|PRODUCT|SADDLE POINT|HIGHEST ENERGY IMAGE) \(ANGSTROEM\)",
    ),
    Rule(T.NEBSettings, r"NEB settings"),
    Rule(T.NEBOptimization, r"NEB OPTIMIZATION"),
    Rule(T.NEBMethod, r"Method type\s+\.{4}\s+(?P<method>regular|climbing image)"),
    Rule(T.NEBHeader, r"Optim\.\s+Iteration\s+(?P<role>HEI|CI)\s+E\(.*"),
    Rule(
        T.NEBIteration,
        rf"(?P<algorithm>LBFGS)\s+(?P<number>\d+)\s+(?P<image>\d+)\s+(?P<barrier>{NUMBER})\s+(?P<max_force>{NUMBER})\s+(?P<rms_force>{NUMBER})\s+(?P<path_length>{NUMBER})(?:\s+(?P<max_ci_force>{NUMBER})\s+(?P<rms_ci_force>{NUMBER}))?",
        number=int,
        image=int,
        barrier=number,
        max_force=number,
        rms_force=number,
        path_length=number,
        max_ci_force=_optional_number,
        rms_ci_force=_optional_number,
    ),
    Rule(T.NEBConverged, r"\*+\s*THE NEB OPTIMIZATION HAS CONVERGED\s*\*+"),
    Rule(T.NEBProfile, r"Image\s+Dist\.\(Ang\.\)\s+E\(Eh\)\s+dE\(kcal/mol\).*"),
    Rule(
        T.NEBHighlight,
        rf"(?P<number>\d+)\s+(?P<distance>{NUMBER})\s+(?P<energy>{NUMBER})\s+(?P<relative_energy>{NUMBER})\s+(?P<max_force>{NUMBER})\s+(?P<rms_force>{NUMBER})\s+<=\s+(?P<role>HEI|CI)",
        number=int,
        distance=number,
        energy=number,
        relative_energy=number,
        max_force=number,
        rms_force=number,
    ),
)
