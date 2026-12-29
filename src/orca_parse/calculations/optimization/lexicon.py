"""Line patterns for geometry optimization."""

from ...core.lexicon import Rule
from ...core.source import NUMBER, number
from . import tokens as T


def _yes(verdict: str) -> bool:
    return verdict == "YES"


RULES = (
    Rule(T.OptSettings, r"Geometry optimization settings:"),
    Rule(T.Endpoint, r"(?P<role>REACTANT|PRODUCT) OPTIMIZATION", role=str.lower),
    Rule(T.TSOptimization, r"\*+\s*TS OPTIMIZATION\s*\*+"),
    Rule(T.Refinement, r"\*+\s*REFINING TS GUESS STRUCTURE\s*\*+"),
    Rule(
        T.SelectedPoint,
        r"Choosing refined structure of point\s+(?P<number>\d+)\s+as initial guess for the TS optimization",
        number=int,
    ),
    Rule(T.Optimization, r"\*+\s*Geometry Optimization Run\s*\*+"),
    Rule(
        T.Cycle,
        r"\*+\s*GEOMETRY OPTIMIZATION CYCLE\s+(?P<number>\d+)\s*\*+",
        number=int,
    ),
    Rule(T.OptConverged, r"\*+\s*THE OPTIMIZATION HAS CONVERGED\s*\*+"),
    Rule(
        T.FinalEvaluation,
        r"\*+\s*FINAL ENERGY EVALUATION AT THE STATIONARY POINT\s*\*+",
    ),
    Rule(T.TSMode, r"Following TS mode number\s+\.{3}.*"),
    Rule(T.Criteria, r"-+\|Geometry convergence\|-+"),
    Rule(
        T.Criterion,
        rf"(?P<label>Energy change|RMS gradient|MAX gradient|RMS step|MAX step)\s+(?P<value>{NUMBER})\s+(?P<tolerance>{NUMBER})\s+(?P<converged>YES|NO)",
        value=number,
        tolerance=number,
        converged=_yes,
    ),
    Rule(
        T.OptLimit,
        r"The optimization did not converge but reached the maximum(?: number of.*)?",
    ),
    Rule(T.RelaxationStep, r"ORCA GEOMETRY RELAXATION STEP"),
)
