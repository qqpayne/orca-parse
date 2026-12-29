"""Check frequency-table completeness and imaginary modes."""

from collections.abc import Iterator

from ...core.report import Check, CheckResult, Evidence
from ...core.source import Span
from ..model import Calculation
from .model import Frequencies


def _imaginary(freq: Frequencies, expected: int) -> CheckResult:
    count = len(freq.imaginary_modes)
    return CheckResult(
        "frequencies.imaginary",
        count == expected if freq.modes_complete else None,
        f"Expected {expected} imaginary modes, observed {count}",
        freq.id,
        tuple(Evidence(m.frequency, m.source) for m in freq.imaginary_modes),
    )


def frequency_results(
    freq: Frequencies,
    ended: bool,
    expected: int | None,
) -> Iterator[CheckResult]:
    complete = freq.modes_complete
    count = len(freq.modes)
    yield CheckResult(
        "frequencies.modes",
        complete if ended or complete or freq.table_ended else None,
        f"Observed {count} modes",
        freq.id,
        (Evidence(count, Span(freq.modes[0].source.start, freq.modes[-1].source.end)),)
        if count
        else (),
    )
    if expected is not None:
        yield _imaginary(freq, expected)


def require_imaginary_modes(expected: int) -> Check[Calculation]:
    """Build a check for standalone final frequency tables."""
    if expected < 0:
        raise ValueError("Mode count cannot be negative")

    def check_modes(calc: Calculation) -> Iterator[CheckResult]:
        for freq in calc.find_all(Frequencies):
            yield _imaginary(freq, expected)

    return check_modes
