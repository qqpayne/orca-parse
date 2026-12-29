"""Expected geometry optimization stage."""

from ...core.plan import PlannedStage
from .model import Optimization, OptimizationRole


def stages(keywords: set[str]) -> tuple[PlannedStage, ...]:
    if "optts" in keywords:
        return (PlannedStage(Optimization, role=OptimizationRole.TRANSITION_STATE),)
    if keywords & {"opt", "looseopt", "tightopt", "verytightopt"}:
        return (PlannedStage(Optimization),)
    return ()
