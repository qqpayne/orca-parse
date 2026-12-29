"""Expected single-point and gradient stages."""

from ...core.plan import PlannedStage
from .model import Evaluation


def stages(keywords: set[str]) -> tuple[PlannedStage, ...]:
    if "engrad" in keywords:
        return (PlannedStage(Evaluation, "engrad"),)
    if "sp" in keywords:
        return (PlannedStage(Evaluation, "sp"),)
    return ()
