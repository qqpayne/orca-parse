"""Expected NEB stage and its endpoint and transition-state optimizations."""

import re

from ...core.plan import PlannedStage
from ..optimization.model import Optimization, OptimizationRole
from .model import NEB


def stages(keywords: set[str], settings: str) -> tuple[PlannedStage, ...]:
    if not keywords & {"neb", "neb-ci", "neb-ts"}:
        return ()
    planned: list[PlannedStage] = []
    if re.search(r"\bpreopt_ends\s+(?:true|yes|1)\b", settings):
        planned.append(PlannedStage(Optimization, role=OptimizationRole.REACTANT))
        planned.append(PlannedStage(Optimization, role=OptimizationRole.PRODUCT))
    ts = "neb-ts" in keywords
    method = "neb-ci" if "neb-ci" in keywords else "neb"
    planned.append(PlannedStage(NEB, None if ts else method))
    if ts:
        planned.append(
            PlannedStage(Optimization, role=OptimizationRole.TRANSITION_STATE)
        )
    return tuple(planned)
