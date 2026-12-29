"""Assemble the ORCA builder and consume calculation-wide tokens."""

from functools import partial

from ..core.builder import Builder
from ..core.tokens import Token
from .evaluation import builder as evaluation
from .irc import builder as irc
from .model import Calculation
from .neb import builder as neb
from .optimization import builder as optimization
from .scan import builder as scan
from .tokens import ErrorTermination, ModuleError, NormalTermination, OrcaVersion
from .vibrations import builder as vibrations


def _run_marker(calc: Calculation, token: Token) -> None:
    match token:
        case OrcaVersion():
            calc.version = token.version
        case ErrorTermination() | ModuleError():
            calc.termination.normal = False
            calc.termination.error_module = token.module
            calc.termination.source = token.span
            if isinstance(token, ModuleError):
                calc.termination.message = token.message
        case NormalTermination():
            calc.termination.normal = True
            calc.termination.source = token.span


_ENTER_HOOKS = (
    evaluation.ENTER_HOOKS
    | optimization.ENTER_HOOKS
    | scan.ENTER_HOOKS
    | vibrations.ENTER_HOOKS
    | irc.ENTER_HOOKS
    | neb.ENTER_HOOKS
)


def builder(calc: Calculation) -> Builder:
    return Builder(calc, partial(_run_marker, calc), _ENTER_HOOKS)
