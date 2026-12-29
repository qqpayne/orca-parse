"""Markers for the ORCA version and run termination."""

from dataclasses import dataclass

from ..core.tokens import Token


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
