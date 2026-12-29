"""A small reader for run intentions, independent of observed output."""

import re
from collections.abc import Iterable

from .calculations.evaluation import input as evaluation
from .calculations.evaluation.model import Evaluation
from .calculations.irc import input as irc
from .calculations.irc.model import IRCDirection
from .calculations.neb import input as neb
from .calculations.optimization import input as optimization
from .calculations.optimization.model import OptimizationRole
from .calculations.scan import input as scan
from .calculations.vibrations import input as vibrations
from .core.plan import CalculationPlan, PlannedStage
from .core.source import Source, source_lines

__all__ = ["parse_input"]


def _read_input(source: Source) -> tuple[set[str], dict[str, str]]:
    lines: Iterable[str]
    if isinstance(source, str) and (
        not source.strip()
        or "\n" in source
        or source.lstrip().startswith(("!", "%", "#", "*"))
    ):
        lines = source.splitlines()
    else:
        lines = source_lines(source)
    # Ignore comments and quoted filenames before identifying directives.
    text = "\n".join(re.sub(r'"[^"]*"|#.*', "", line).strip().lower() for line in lines)
    keywords = set(" ".join(re.findall(r"^!(.*)", text, re.MULTILINE)).split())
    blocks: dict[str, str] = {}
    for name, body in re.findall(
        r"^%(\w+)\b(.*?)(?=^[!%*]|\Z)", text, re.MULTILINE | re.DOTALL
    ):
        blocks[name] = blocks.get(name, "") + "\n" + body
    return keywords, blocks


def parse_input(source: Source) -> CalculationPlan:
    """Extract expected stages from input text, a path, or an iterable of lines."""
    keywords, blocks = _read_input(source)
    stages = neb.stages(keywords, blocks.get("neb", ""))
    scan_points = None
    directions: tuple[IRCDirection, ...] = ()
    if not stages:
        stages, scan_points = scan.stages(
            keywords, blocks.get("geom", ""), blocks.get("coords", "")
        )
    if not stages:
        stages, directions = irc.stages(keywords, blocks.get("irc", ""))
    if not stages:
        stages = optimization.stages(keywords) or evaluation.stages(keywords)

    is_ts = "optts" in keywords or any(
        stage.role == OptimizationRole.TRANSITION_STATE for stage in stages
    )
    frequencies, temperatures = vibrations.stages(keywords, blocks.get("freq", ""))
    stages += frequencies
    if keywords and not stages:
        stages = (PlannedStage(Evaluation, "sp"),)
    return CalculationPlan(
        stages,
        temperatures=temperatures,
        imaginary_modes=1 if is_ts and frequencies else None,
        scan_points=scan_points,
        directions=directions,
    )
