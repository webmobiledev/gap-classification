from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable


@dataclass
class Prediction:
    action: str
    confidence: float
    probabilities: dict[str, float]


class GapActionClassifier:
    def __init__(self) -> None:
        self.actions: list[str] = []
        self.numeric_centroids: dict[str, dict[str, float]] = {}
        self.categorical_modes: dict[str, dict[str, object]] = {}

    @staticmethod
    def _features(gap: dict) -> dict:
        return {
            "gap_type": gap.get("gap_type", "UNKNOWN"),
            "severity": gap.get("severity", "L"),
            "score": float(gap.get("score", 0)),
            "custom_field_excess": float(gap.get("custom_field_excess", 0)),
            "custom_code_count": float(gap.get("custom_code_count", 0)),
            "scope_active": bool(gap.get("scope_active", True)),
            "standard_scope_available": bool(gap.get("standard_scope_available", True)),
        }

    def fit(self, examples: Iterable[dict], labels: Iterable[str]) -> "GapActionClassifier":
        grouped_numeric: dict[str, dict[str, list[float]]] = {}
        grouped_categorical: dict[str, dict[str, list[object]]] = {}

        for example, label in zip(examples, labels):
            features = self._features(example)
            grouped_numeric.setdefault(
                label,
                {
                    "score": [],
                    "custom_field_excess": [],
                    "custom_code_count": [],
                },
            )
            grouped_categorical.setdefault(
                label,
                {
                    "gap_type": [],
                    "severity": [],
                    "scope_active": [],
                    "standard_scope_available": [],
                },
            )

            grouped_numeric[label]["score"].append(features["score"])
            grouped_numeric[label]["custom_field_excess"].append(features["custom_field_excess"])
            grouped_numeric[label]["custom_code_count"].append(features["custom_code_count"])

            grouped_categorical[label]["gap_type"].append(features["gap_type"])
            grouped_categorical[label]["severity"].append(features["severity"])
            grouped_categorical[label]["scope_active"].append(features["scope_active"])
            grouped_categorical[label]["standard_scope_available"].append(features["standard_scope_available"])

        self.actions = sorted(grouped_numeric.keys())
        self.numeric_centroids = {}
        self.categorical_modes = {}

        for label in self.actions:
            self.numeric_centroids[label] = {
                key: sum(values) / len(values) for key, values in grouped_numeric[label].items()
            }
            self.categorical_modes[label] = {
                key: max(set(values), key=values.count) for key, values in grouped_categorical[label].items()
            }
        return self

    def _distance(self, action: str, features: dict) -> float:
        centroid = self.numeric_centroids[action]
        modes = self.categorical_modes[action]

        distance = 0.0
        distance += ((features["score"] - centroid["score"]) / 100.0) ** 2
        distance += ((features["custom_field_excess"] - centroid["custom_field_excess"]) / 10.0) ** 2
        distance += ((features["custom_code_count"] - centroid["custom_code_count"]) / 10.0) ** 2

        if features["gap_type"] != modes["gap_type"]:
            distance += 2.5
        if features["severity"] != modes["severity"]:
            distance += 1.0
        if features["scope_active"] != modes["scope_active"]:
            distance += 1.5
        if features["standard_scope_available"] != modes["standard_scope_available"]:
            distance += 1.5

        return distance

    def predict(self, gap: dict) -> Prediction:
        features = self._features(gap)
        scores: dict[str, float] = {}
        for action in self.actions:
            distance = self._distance(action, features)
            scores[action] = math.exp(-distance)

        total = sum(scores.values()) or 1.0
        probabilities = {action: score / total for action, score in scores.items()}
        best_action = max(probabilities, key=probabilities.get)
        return Prediction(
            action=best_action,
            confidence=float(probabilities[best_action]),
            probabilities={key: float(value) for key, value in probabilities.items()},
        )
