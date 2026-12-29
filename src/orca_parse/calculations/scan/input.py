"""Expected scan stages and grid size."""

import re
from math import prod

from ...core.plan import PlannedStage
from ...core.source import NUMBER
from ..optimization.model import TSOptimization
from .model import RelaxedScan, RigidScan, TSRefinement


def _scan_size(block: str) -> int | None:
    counts = [
        int(n) for n in re.findall(rf"=\s*{NUMBER}\s*,\s*{NUMBER}\s*,\s*(\d+)\b", block)
    ]
    if not counts:
        return None
    if re.search(r"\bsimul_scan\s+(?:true|yes|1)\b", block):
        return counts[0] if len(set(counts)) == 1 else None
    return prod(counts)


def stages(
    keywords: set[str], geom: str, coords: str
) -> tuple[tuple[PlannedStage, ...], int | None]:
    if "scants" in keywords:
        return (
            PlannedStage(RelaxedScan),
            PlannedStage(TSRefinement),
            PlannedStage(TSOptimization),
        ), _scan_size(geom)
    if re.search(r"\bscan\b", geom):
        return (PlannedStage(RelaxedScan),), _scan_size(geom)
    if "pardef" in coords and (points := _scan_size(coords)) is not None:
        return (PlannedStage(RigidScan),), points
    return (), None
