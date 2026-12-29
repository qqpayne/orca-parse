"""Checks for top-level electronic energy and gradient stages."""

from collections.abc import Iterator

from ...core.report import CheckResult, Evidence
from .model import Evaluation


def evaluation_results(evaluation: Evaluation, ended: bool) -> Iterator[CheckResult]:
    energy = evaluation.energy
    source = evaluation.sources.get("energy")
    yield CheckResult(
        "evaluation.energy",
        energy is not None if ended or energy is not None else None,
        "Final single point energy",
        evaluation.id,
        (Evidence(energy, source),) if source else (),
    )
    if evaluation.method == "engrad":
        gradient = evaluation.gradient
        rows = len(gradient.vectors) if gradient else 0
        atoms = len(evaluation.geometry.atoms) if evaluation.geometry else None
        complete = (
            rows > 0
            and atoms in (None, rows)
            and gradient is not None
            and gradient.norm is not None
        )
        yield CheckResult(
            "evaluation.gradient",
            complete if complete or ended else None,
            f"Cartesian gradient for {rows} atoms and its norm",
            evaluation.id,
            (
                Evidence(rows, evaluation.sources["gradient"]),
                Evidence(gradient.norm, evaluation.sources.get("gradient_norm")),
            )
            if gradient
            else (),
        )
