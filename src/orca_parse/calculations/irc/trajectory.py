"""Read explicitly supplied XYZ frames, with optional ORCA metadata."""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from math import isclose

from ...core.geometry import ATOM_ROW, Geometry, atom_from_row
from ...core.source import NUMBER, Source, Span, located_lines, number
from .model import IRCBranch, IRCDirection


@dataclass(frozen=True, slots=True)
class XYZFrame:
    geometry: Geometry
    comment: str
    energy: float | None
    direction: IRCDirection | None
    source: Span


_DIRECTIONS = {
    "F": IRCDirection.FORWARD,
    "B": IRCDirection.BACKWARD,
    "D": IRCDirection.DOWNHILL,
}
_ENERGY = re.compile(rf"\bE\s+({NUMBER})\s*$")
_DIRECTION = re.compile(r"_IRC_([FBD])\b")
_ATOM = re.compile(ATOM_ROW)


def _required(lines: Iterator[tuple[str, Span]], start: Span) -> tuple[str, Span]:
    line = next(lines, None)
    if line is None:
        raise ValueError(f"Incomplete XYZ frame starting at line {start.start.line}")
    return line


def read_xyz(source: Source) -> Iterator[XYZFrame]:
    """Yield complete frames, keeping physical line positions in the XYZ source."""
    lines = located_lines(source)
    for text, header in lines:
        count = text.strip()
        if not count:
            continue
        if not count.isdecimal() or int(count) == 0:
            raise ValueError(f"Invalid XYZ atom count at line {header.start.line}")
        comment, _ = _required(lines, header)
        energy = _ENERGY.search(comment)
        direction = _DIRECTION.search(comment)
        geometry = Geometry()
        for _ in range(int(count)):
            text, row = _required(lines, header)
            match = _ATOM.fullmatch(text.strip())
            if match is None:
                raise ValueError(f"Invalid XYZ coordinates at line {row.start.line}")
            geometry.atoms.append(atom_from_row(match.groups(), row))
        yield XYZFrame(
            geometry,
            comment,
            number(energy[1]) if energy else None,
            _DIRECTIONS[direction[1]] if direction else None,
            Span(header.start, row.end),
        )


def attach_irc_trajectory(branch: IRCBranch, source: Source) -> None:
    """Validate a complete branch trajectory before attaching any of its frames."""
    frames = list(read_xyz(source))
    if len(frames) != len(branch.steps):
        raise ValueError(f"Expected {len(branch.steps)} XYZ frames, got {len(frames)}")
    for index, (step, frame) in enumerate(zip(branch.steps, frames, strict=True)):
        if frame.direction is not None and frame.direction != branch.direction:
            raise ValueError(
                f"XYZ direction {frame.direction} differs from {branch.direction}"
            )
        if step.number != index or frame.geometry.symbols != frames[0].geometry.symbols:
            raise ValueError(f"XYZ frame {index} has inconsistent step or atom order")
        # The branch table rounds to six decimal places, XYZ carries more digits.
        if frame.energy is not None and not isclose(
            frame.energy, step.energy, rel_tol=0, abs_tol=5.0001e-7
        ):
            raise ValueError(f"XYZ energy differs from IRC step {step.number}")
    for step, frame in zip(branch.steps, frames, strict=True):
        step.geometry = frame.geometry
        step.xyz_energy = frame.energy
        step.xyz_source = frame.source
