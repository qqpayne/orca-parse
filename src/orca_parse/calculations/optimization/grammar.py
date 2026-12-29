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
opt_header = rule(
    "OptimizationHeader",
    choice(
        seq(
            choice(
                T.Optimization,
                T.Endpoint,
                T.Refinement,
                T.TSOptimization,
            ),
            optional(T.SelectedPoint),
            optional(T.OptSettings),
        ),
        T.OptSettings,
    ),
    optional(T.TSMode),
)
opt_result = rule(
    "OptimizationResult",
    choice(
        seq(T.OptConverged, optional(final)),
        T.OptLimit,
    ),
)
optimization = rule(
    "Optimization",
    optional(opt_header),
    one_or_more(cycle),
    opt_result,
)
