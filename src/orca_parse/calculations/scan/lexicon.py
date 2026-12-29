"""Line patterns for rigid and relaxed scans."""

from ...core.lexicon import Rule
from ...core.source import NUMBER, number
from . import tokens as T


def _indices(text: str) -> tuple[int, ...]:
    return tuple(map(int, text.split(",")))


_COORDINATE = (
    r"(?P<coordinate>Bond|Angle|Dihedral)\s*\(\s*(?P<atoms>\d+(?:\s*,\s*\d+)+)\s*\)"
)
_RANGE = rf"range\s*=\s*(?P<start_value>{NUMBER})\s*\.\.\s*(?P<end_value>{NUMBER})\s+steps\s*=\s*(?P<steps>\d+)"


RULES = (
    Rule(
        T.AxisCount,
        r"There (?:is|are)\s+(?P<count>\d+)\s+parameter(?:\(s\)|s)? to be scanned\.?",
        count=int,
    ),
    Rule(
        T.ScanMaximum,
        r"\*+\s*ScanTS option: We are already beyond the maximum,?\s*\*+",
    ),
    Rule(T.Rigid, r"\*+\s*Parameter Scan Calculation\s*\*+"),
    Rule(
        T.RigidAxis,
        rf"(?P<name>\w+)\s*:\s*{_RANGE}",
        start_value=number,
        end_value=number,
        steps=int,
    ),
    Rule(T.RigidPoint, r"TRAJECTORY STEP\s+(?P<number>\d+)", number=int),
    Rule(T.RigidValue, rf"(?P<name>\w+)\s*:\s*(?P<value>{NUMBER})", value=number),
    Rule(T.Relaxed, r"\*+\s*Relaxed Surface Scan\s*\*+"),
    Rule(
        T.RelaxedAxis,
        rf"{_COORDINATE}\s*:\s*{_RANGE}",
        atoms=_indices,
        start_value=number,
        end_value=number,
        steps=int,
    ),
    Rule(
        T.ScanSize,
        r"There will be\s+(?P<count>\d+)\s+(?:constrained geometry optimizations\.|energy evaluations)",
        count=int,
    ),
    Rule(
        T.RelaxedPoint,
        r"\*+\s*RELAXED SURFACE SCAN STEP\s+(?P<number>\d+)\s*\*+",
        number=int,
    ),
    Rule(
        T.RelaxedValue,
        rf"\*+\s*{_COORDINATE}\s*:\s*(?P<value>{NUMBER})\s*\*+",
        atoms=_indices,
        value=number,
    ),
    Rule(T.ScanDone, r"\*+\s*(?:RELAXED SURFACE SCAN|TRAJECTORY) DONE\s*\*+"),
    Rule(T.Refinement, r"\*+\s*REFINING TS GUESS STRUCTURE\s*\*+"),
    Rule(
        T.RefinementCoordinate,
        rf"\*+\s*Using\s+{_COORDINATE}\s*:\s*(?P<value>{NUMBER})\s*\*+",
        atoms=_indices,
        value=number,
    ),
    Rule(
        T.SelectedPoint,
        r"Choosing refined structure of point\s+(?P<number>\d+)\s+as initial guess for the TS optimization",
        number=int,
    ),
)
