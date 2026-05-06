from __future__ import annotations

import json
import re
from pathlib import Path


REF_RE = re.compile(r"\b(?:RULE|PRECEDENT)_[A-Z0-9_]+(?:_v\d+)?\b")


class RecommendationGuard:
    def __init__(self, rules_store, allowed_actions: list[str], fallback_ref: str) -> None:
        self.rules_store = rules_store
        self.allowed_actions = set(allowed_actions)
        self.fallback_ref = fallback_ref

    def fallback(self, gap: dict, reason: str) -> dict:
        rationale = self.rules_store.rationale_for([self.fallback_ref], gap)
        return {
            "recommended_action": "MANUAL_REVIEW",
            "confidence": 0.5,
            "rationale": rationale[:280],
            "evidence_refs": [self.fallback_ref],
            "_guard_reason": reason,
        }

    def validate(self, gap: dict, candidate: dict) -> dict:
        if candidate.get("recommended_action") not in self.allowed_actions:
            return self.fallback(gap, "invalid_action")
        refs = candidate.get("evidence_refs", [])
        if not refs or any(not self.rules_store.has_rule(ref) for ref in refs):
            return self.fallback(gap, "invalid_evidence")
        rationale = candidate.get("rationale", "")
        if not rationale or len(rationale) > 280:
            return self.fallback(gap, "invalid_rationale_length")
        mentioned_refs = REF_RE.findall(rationale)
        if any(ref not in refs for ref in mentioned_refs):
            return self.fallback(gap, "rationale_references_unknown_rule")
        confidence = float(candidate.get("confidence", 0.0))
        if not 0.0 <= confidence <= 1.0:
            return self.fallback(gap, "invalid_confidence")
        clean = dict(candidate)
        clean.pop("_guard_reason", None)
        return clean


def append_log(path: str | Path, payload: dict) -> None:
    log_path = Path(path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, sort_keys=True) + "\n")

