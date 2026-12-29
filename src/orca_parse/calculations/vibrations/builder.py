"""Frequency tables, Hessians and thermochemistry."""

from functools import partial

from ...core.builder import EnterHook, Scope, TokenConsumer
from ...core.syntax import Expr
from ...core.tokens import Token
from ..evaluation.model import Evaluation
from ..optimization.model import Optimization
from . import grammar
from . import tokens as T
from .model import Frequencies, Hessian, Mode, Thermochemistry, Vibrations


def _vibrations(cls: type[Vibrations], scope: Scope, first: Token) -> TokenConsumer:
    parent = scope.node
    # A Hessian belongs to its cycle. A frequency stage follows an evaluation.
    previous = (
        parent
        if isinstance(parent, Evaluation)
        else next(reversed(parent.children), None)
    )
    if isinstance(previous, Optimization):
        previous = previous.final_evaluation
    freq = scope.open(cls, first)
    if (
        isinstance(previous, Evaluation)
        and previous.geometry
        and previous.geometry.atoms
    ):
        freq.expected_modes = 3 * len(previous.geometry.atoms)
    return partial(_consume, freq)


def _consume(freq: Vibrations, token: Token) -> None:
    match token:
        case T.Freq() | T.Numfreq():
            freq.method = "freq" if isinstance(token, T.Freq) else "numfreq"
        case T.Mode():
            freq.modes.append(
                Mode(
                    token.number,
                    token.frequency,
                    token.imaginary or token.frequency < 0,
                    token.span,
                )
            )
        case T.NormalModes() | T.IR():
            freq.table_ended = True
        case T.IRRow():
            if mode := freq.mode(token.number):
                mode.ir_intensity = token.intensity
                mode.ir_source = token.span


def _thermo(scope: Scope, first: Token) -> TokenConsumer:
    assert isinstance(scope.node, Vibrations) and isinstance(first, T.Thermochemistry)
    scope.node.table_ended = True
    section = scope.open(Thermochemistry, first, temperature=first.temperature)
    section.sources["temperature"] = first.span
    return partial(_conditions, section)


def _conditions(section: Thermochemistry, token: Token) -> None:
    match token:
        case T.Pressure():
            section.pressure = token.value
            section.sources["pressure"] = token.span
        case T.ZPE():
            section.zpe = token.value
            section.sources["zpe"] = token.span
        case T.Enthalpy():
            section.enthalpy = token.value
            section.sources["enthalpy"] = token.span
        case T.EntropyTerm():
            section.entropy_term = token.value
            section.sources["entropy_term"] = token.span
        case T.GibbsFreeEnergy():
            section.gibbs_free_energy = token.value
            section.sources["gibbs_free_energy"] = token.span


ENTER_HOOKS: dict[Expr, EnterHook] = {
    grammar.frequencies: partial(_vibrations, Frequencies),
    grammar.hessian: partial(_vibrations, Hessian),
    grammar.thermo: _thermo,
}
