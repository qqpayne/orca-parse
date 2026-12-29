"""Immutable findings, their evidence and aggregate status."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import StrEnum

from .source import Span


class Status(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class Evidence:
    value: str | int | float | bool | None
    source: Span | None = None


@dataclass(frozen=True, slots=True)
class CheckResult:
    code: str
    passed: bool | None
    message: str
    node_id: str | None = None
    evidence: tuple[Evidence, ...] = ()

    @property
    def status(self) -> Status:
        if self.passed is None:
            return Status.UNKNOWN
        return Status.PASS if self.passed else Status.FAIL


@dataclass(frozen=True, slots=True)
class Report:
    results: tuple[CheckResult, ...]

    @property
    def failures(self) -> tuple[CheckResult, ...]:
        return tuple(r for r in self.results if r.passed is False)

    def by_code(self, code: str) -> tuple[CheckResult, ...]:
        return tuple(r for r in self.results if r.code == code)

    @property
    def status(self) -> Status:
        if self.failures:
            return Status.FAIL
        if any(r.passed is None for r in self.results):
            return Status.UNKNOWN
        return Status.PASS

    @property
    def ok(self) -> bool:
        return self.status == Status.PASS


type Check[T] = Callable[[T], Iterable[CheckResult]]
