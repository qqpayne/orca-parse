"""Scan productions."""

from ...core.syntax import many, one_or_more, optional, rule
from ..evaluation.grammar import evaluation
from ..optimization.grammar import optimization
from . import tokens as T

rigid_point = rule(
    "RigidPoint",
    T.RigidPoint,
    many(T.RigidValue),
    evaluation,
)
rigid = rule(
    "RigidScan",
    T.Rigid,
    optional(T.AxisCount),
    many(T.RigidAxis),
    optional(T.ScanSize),
    one_or_more(rigid_point),
    T.ScanDone,
)
relaxed_point = rule(
    "RelaxedPoint",
    T.RelaxedPoint,
    many(T.RelaxedValue),
    optimization,
)
relaxed = rule(
    "RelaxedScan",
    T.Relaxed,
    many(T.RelaxedAxis),
    optional(T.AxisCount),
    optional(T.ScanSize),
    one_or_more(relaxed_point),
    optional(T.ScanMaximum),
    T.ScanDone,
)
