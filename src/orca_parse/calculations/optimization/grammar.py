"""Optimization productions."""

from ...core.syntax import choice, one_or_more, optional, rule, seq
from ..evaluation.grammar import evaluation
from ..vibrations.grammar import hessian
from . import tokens as T

criteria = rule("Criteria", T.Criteria, one_or_more(T.Criterion))
cycle = rule(
    "Cycle",
    T.Cycle,
    evaluation,
    optional(hessian),
    optional(T.RelaxationStep),
    criteria,
)
final = rule("FinalEvaluation", T.FinalEvaluation, evaluation)
opt_result = rule(
    "OptimizationResult",
    choice(
        seq(T.OptConverged, optional(final)),
        T.OptLimit,
    ),
)
opt_body = rule("OptimizationBody", one_or_more(cycle), opt_result)
opt = seq(T.Optimization, T.OptSettings, opt_body)
neb_preopt = seq(T.Endpoint, T.OptSettings, opt_body)

ts_mode = rule("TSMode", T.TSMode)
ts_body = seq(T.OptSettings, ts_mode, opt_body)
# OptTS does not produce explicit TS OPTIMIZATION header for some reason and is separated from Announced TS (ScanTS / NEB-TS)
optts = seq(T.Optimization, ts_body)
announced_ts = seq(T.TSOptimization, ts_body)

optimization = rule("Optimization", choice(opt, optts, announced_ts, neb_preopt))
