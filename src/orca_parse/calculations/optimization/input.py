"""Expected geometry optimization stage."""

from ...core.plan import PlannedStage
from .model import Optimization, TSOptimization


def stages(keywords: set[str]) -> tuple[PlannedStage, ...]:
    if "optts" in keywords:
        return (PlannedStage(TSOptimization),)
    if keywords & {"opt", "looseopt", "tightopt", "verytightopt"}:
        return (PlannedStage(Optimization),)
    return ()
