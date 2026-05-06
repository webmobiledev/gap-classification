from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .classifier import GapActionClassifier
from .guard import RecommendationGuard, append_log
from .rules import RulesStore


ACTIONS = [
    "USE_STANDARD_SCOPE_ITEM",
    "REDUCE_CUSTOM_FIELDS",
    "MIGRATE_USER_EXIT_TO_BADI",
    "ACTIVATE_SCOPE_ITEM",
    "MANUAL_REVIEW",
]

LOW_CONFIDENCE_REF = "RULE_LOW_CONFIDENCE_MANUAL_v1"
GUARDRAIL_REF = "RULE_GUARDRAIL_REJECT_v1"


@dataclass
class RecommendationResult:
    recommended_action: str
    confidence: float
    rationale: str
    evidence_refs: list[str]


class GapRecommender:
    def __init__(self, classifier: GapActionClassifier, rules_store: RulesStore, low_confidence_threshold: float = 0.58) -> None:
        self.classifier = classifier
        self.rules_store = rules_store
        self.low_confidence_threshold = low_confidence_threshold
        self.guard = RecommendationGuard(rules_store, ACTIONS, GUARDRAIL_REF)

    @classmethod
    def from_training_examples(
        cls,
        rules_path: str | Path,
        examples: Iterable[dict],
        labels: Iterable[str],
        low_confidence_threshold: float = 0.58,
    ) -> "GapRecommender":
        classifier = GapActionClassifier().fit(examples, labels)
        rules_store = RulesStore.load(rules_path)
        return cls(classifier, rules_store, low_confidence_threshold)

    def _candidate_manual_review(self, gap: dict, confidence: float, rule_ref: str) -> dict:
        return {
            "recommended_action": "MANUAL_REVIEW",
            "confidence": min(float(confidence), 0.5),
            "rationale": self.rules_store.rationale_for([rule_ref], gap)[:280],
            "evidence_refs": [rule_ref],
        }

    def recommend(self, gap: dict, log_path: str | Path | None = None) -> dict:
        prediction = self.classifier.predict(gap)
        matched = self.rules_store.for_action(gap, prediction.action)

        if prediction.confidence < self.low_confidence_threshold:
            result = self._candidate_manual_review(gap, prediction.confidence, LOW_CONFIDENCE_REF)
            if log_path is not None:
                append_log(
                    log_path,
                    {
                        "event": "low_confidence_manual_review",
                        "scope_item": gap.get("scope_item"),
                        "predicted_action": prediction.action,
                        "confidence": round(prediction.confidence, 4),
                    },
                )
            return self.guard.validate(gap, result)

        if not matched:
            return self.guard.validate(gap, self._candidate_manual_review(gap, prediction.confidence, "RULE_UNKNOWN_PATTERN_MANUAL_v1"))

        refs = [rule.id for rule in matched[:2]]
        rationale = self.rules_store.rationale_for(refs, gap)[:280]
        candidate = {
            "recommended_action": prediction.action,
            "confidence": round(prediction.confidence, 4),
            "rationale": rationale,
            "evidence_refs": refs,
        }
        return self.guard.validate(gap, candidate)

