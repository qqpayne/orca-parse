"""Scan productions."""

from ...core.syntax import choice, one_or_more, optional, rule, seq
from ..evaluation.grammar import evaluation
from ..optimization.grammar import opt_body, ts_body
from ..optimization.tokens import OptSettings, TSOptimization
from . import tokens as T

rigid_point = rule(
    "RigidPoint",
    T.RigidPoint,
    one_or_more(T.RigidValue),
    evaluation,
)
rigid = rule(
    "RigidScan",
    T.Rigid,
    T.AxisCount,
    one_or_more(T.RigidAxis),
    T.ScanSize,
    one_or_more(rigid_point),
    T.ScanDone,
)
relaxed_point = rule(
    "RelaxedPoint",
    T.RelaxedPoint,
    one_or_more(T.RelaxedValue),
    OptSettings,
    opt_body,
)
relaxed = rule(
    "RelaxedScan",
    T.Relaxed,
    one_or_more(T.RelaxedAxis),
    T.AxisCount,
    T.ScanSize,
    one_or_more(relaxed_point),
    optional(T.ScanMaximum),
    T.ScanDone,
)
refinement = rule(
    "Refinement",
    T.Refinement,
    one_or_more(T.RefinementCoordinate),
    OptSettings,
    opt_body,
)
ts_search = rule("ScanTSSearch", TSOptimization, T.SelectedPoint, ts_body)
scants = seq(relaxed, refinement, ts_search)
scan = rule("Scan", choice(rigid, relaxed, scants))
