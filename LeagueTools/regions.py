"""Typed HUD observations and their legacy JSON representation."""

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from numbers import Real

from detectors import HUD


def _fraction(value: object, field: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, Real)
        or not 0 <= value <= 1
        or not math.isfinite(value)
    ):
        raise ValueError(f"{field} must be a finite number between 0 and 1")
    return float(value)


@dataclass(frozen=True, slots=True)
class AnchorEvidence:
    health: bool
    level: bool
    gold: bool

    def __post_init__(self) -> None:
        if not all(
            isinstance(value, bool) for value in (self.health, self.level, self.gold)
        ):
            raise ValueError("anchor values must be booleans")

    @classmethod
    def from_row(cls, row: object) -> "AnchorEvidence":
        if not isinstance(row, Mapping) or row.keys() != {"health", "level", "gold"}:
            raise ValueError("anchors must contain exactly health, level and gold")
        return cls(row["health"], row["level"], row["gold"])

    def to_row(self) -> dict[str, bool]:
        return {"health": self.health, "level": self.level, "gold": self.gold}


def supported(evidence: Mapping[str, bool] | AnchorEvidence) -> bool:
    if isinstance(evidence, AnchorEvidence):
        count = sum((evidence.health, evidence.level, evidence.gold))
        return count >= HUD.min_region_anchors
    anchors = ("health", "level", "gold")
    return sum(evidence.get(key) is True for key in anchors) >= HUD.min_region_anchors


@dataclass(frozen=True, slots=True)
class HudObservation:
    health: float | None
    recall: float
    kda: bool
    anchors: AnchorEvidence | None = None

    def __post_init__(self) -> None:
        if self.health is not None:
            object.__setattr__(self, "health", _fraction(self.health, "health"))
        object.__setattr__(self, "recall", _fraction(self.recall, "recall"))
        if not isinstance(self.kda, bool):
            raise ValueError("kda must be a boolean")
        if self.anchors is not None:
            if not isinstance(self.anchors, AnchorEvidence):
                raise ValueError("anchors must be AnchorEvidence")
            if self.kda or not supported(self.anchors):
                raise ValueError(
                    "fallback anchors require hidden KDA and sufficient evidence"
                )
            if self.anchors.health != self.alive:
                raise ValueError(
                    "health anchor is inconsistent with the health reading"
                )

    @property
    def alive(self) -> bool:
        return self.health is not None and self.health > 0

    @property
    def in_game(self) -> bool:
        return self.kda or self.anchors is not None

    @classmethod
    def from_row(cls, row: object) -> "HudObservation":
        if not isinstance(row, (list, tuple)) or len(row) not in (3, 4):
            raise ValueError("HUD observation must be a three- or four-field array")
        health, recall, kda = row[:3]
        if type(kda) not in (int, bool) or kda not in (0, 1):
            raise ValueError("kda must be 0, 1 or a boolean")
        anchors = AnchorEvidence.from_row(row[3]) if len(row) == 4 else None
        return cls(health, recall, bool(kda), anchors)

    def to_row(self) -> list[float | int | None | dict[str, bool]]:
        row: list[float | int | None | dict[str, bool]] = [
            self.health,
            self.recall,
            int(self.kda),
        ]
        if self.anchors is not None:
            row.append(self.anchors.to_row())
        return row


def observations(rows: Iterable[object]) -> list[HudObservation]:
    """Normalize legacy arrays and typed observations, with row-level errors."""
    result = []
    for index, row in enumerate(rows):
        try:
            observation = (
                row if isinstance(row, HudObservation) else HudObservation.from_row(row)
            )
        except ValueError as error:
            raise ValueError(f"HUD observation at index {index}: {error}") from error
        result.append(observation)
    return result


def in_game(sample: HudObservation | list | tuple) -> bool:
    """Accept the raw KDA flag or corroborated bottom-HUD anchors."""
    if not isinstance(sample, HudObservation):
        sample = HudObservation.from_row(sample)
    return sample.in_game
