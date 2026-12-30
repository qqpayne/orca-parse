"""Markers for the start, version and termination of an ORCA run."""

from dataclasses import dataclass

from ..core.tokens import Token


@dataclass(frozen=True, slots=True)
class OrcaBanner(Token):
    pass


@dataclass(frozen=True, slots=True)
class OrcaVersion(Token):
    version: str


@dataclass(frozen=True, slots=True)
class NormalTermination(Token):
    pass


@dataclass(frozen=True, slots=True)
class ErrorTermination(Token):
    module: str


@dataclass(frozen=True, slots=True)
class ModuleError(Token):
    module: str
    message: str
