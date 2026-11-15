"""Load mechanisms/matrix.toml and answer what the library does and does not separate."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MATRIX_PATH = ROOT / "mechanisms" / "matrix.toml"

OFF_VOCABULARY = "off-vocabulary"
UNSTATED = "unstated"


@dataclass(frozen=True)
class Cell:
    mechanism: str
    shock_class: str
    outcome: str
    basis: str
    source: str
    quote: str


@dataclass(frozen=True)
class Matrix:
    outcomes: tuple[str, ...]
    mechanisms: dict[str, dict]
    classes: dict[str, str]
    cells: dict[tuple[str, str], Cell]

    def outcome(self, mechanism: str, shock_class: str) -> str:
        """The stated outcome, or UNSTATED when the prose makes no prediction."""
        self._require(mechanism, shock_class)
        cell = self.cells.get((mechanism, shock_class))
        return cell.outcome if cell else UNSTATED

    def scorable(self, mechanism: str, shock_class: str) -> bool:
        return self.outcome(mechanism, shock_class) in self.outcomes

    def separated(self, a: str, b: str, shock_class: str) -> bool:
        """True when both mechanisms state a Task 1 outcome for the class and they differ."""
        return (
            self.scorable(a, shock_class)
            and self.scorable(b, shock_class)
            and self.outcome(a, shock_class) != self.outcome(b, shock_class)
        )

    def separating_classes(self, a: str, b: str) -> list[str]:
        return [c for c in self.classes if self.separated(a, b, c)]

    def unseparated_pairs(self) -> list[tuple[str, str]]:
        """Mechanism pairs that no shock class separates on Task 1 outcomes."""
        return [
            (a, b)
            for a, b in combinations(sorted(self.mechanisms), 2)
            if not self.separating_classes(a, b)
        ]

    def unpredicted_outcomes(self) -> list[str]:
        stated = {cell.outcome for cell in self.cells.values()}
        return [o for o in self.outcomes if o not in stated]

    def off_vocabulary_cells(self) -> list[Cell]:
        return [c for c in self.cells.values() if c.outcome == OFF_VOCABULARY]

    def unstated_count(self) -> int:
        return len(self.mechanisms) * len(self.classes) - len(self.cells)

    def mixture(self, weights: dict[str, float], shock_class: str) -> dict[str, float]:
        """Outcome distribution implied by prior weights over mechanisms.

        Weight on a mechanism with no Task 1 prediction for the class is returned under
        UNSTATED or OFF_VOCABULARY. It is never redistributed onto an outcome.
        """
        total = sum(weights.values())
        if abs(total - 1.0) > 1e-9:
            raise ValueError(f"mechanism weights sum to {total}, expected 1")
        result = {o: 0.0 for o in (*self.outcomes, OFF_VOCABULARY, UNSTATED)}
        for mechanism, weight in weights.items():
            if weight < 0:
                raise ValueError(f"negative weight for {mechanism}")
            result[self.outcome(mechanism, shock_class)] += weight
        return result

    def _require(self, mechanism: str, shock_class: str) -> None:
        if mechanism not in self.mechanisms:
            raise KeyError(f"unknown mechanism: {mechanism}")
        if shock_class not in self.classes:
            raise KeyError(f"unknown shock class: {shock_class}")


def load(path: Path = MATRIX_PATH) -> Matrix:
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    outcomes = tuple(raw["outcomes"])
    mechanisms = raw["mechanisms"]
    classes = raw["classes"]
    cells: dict[tuple[str, str], Cell] = {}
    for entry in raw.get("cell", []):
        cell = Cell(
            mechanism=entry["mechanism"],
            shock_class=entry["class"],
            outcome=entry["outcome"],
            basis=entry["basis"],
            source=entry["source"],
            quote=entry["quote"],
        )
        key = (cell.mechanism, cell.shock_class)
        if cell.mechanism not in mechanisms:
            raise ValueError(f"cell names unknown mechanism: {cell.mechanism}")
        if cell.shock_class not in classes:
            raise ValueError(f"cell names unknown class: {cell.shock_class}")
        if cell.outcome not in outcomes and cell.outcome != OFF_VOCABULARY:
            raise ValueError(f"cell {key} has unknown outcome: {cell.outcome}")
        if cell.basis not in ("direct", "contrast"):
            raise ValueError(f"cell {key} has unknown basis: {cell.basis}")
        if key in cells:
            raise ValueError(f"duplicate cell: {key}")
        cells[key] = cell
    return Matrix(outcomes, mechanisms, classes, cells)


def normalise(text: str) -> str:
    """Collapse whitespace so a quote matches prose that wraps across lines."""
    return " ".join(text.split())


def quote_present(quote: str, source: str, root: Path = ROOT) -> bool:
    return normalise(quote) in normalise((root / source).read_text(encoding="utf-8"))
