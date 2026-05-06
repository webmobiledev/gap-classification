from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from model.data import seeded_examples
from model.recommender import GapRecommender


def build_recommender(low_confidence_threshold: float = 0.58) -> GapRecommender:
    train = seeded_examples(seed=41, per_label=24)
    return GapRecommender.from_training_examples(
        rules_path=ROOT / "rules" / "rules.yaml",
        examples=[item.gap for item in train],
        labels=[item.label for item in train],
        low_confidence_threshold=low_confidence_threshold,
    )


def test_rules_store_has_minimum_entries() -> None:
    payload = json.loads((ROOT / "rules" / "rules.yaml").read_text())
    assert len(payload["rules"]) >= 10


def test_hallucination_guard_drops_invalid_action() -> None:
    recommender = build_recommender()
    gap = {
        "scope_item": "J999",
        "gap_type": "EXTRA_CUSTOM",
        "severity": "M",
        "score": 70,
        "custom_field_excess": 3,
        "custom_code_count": 0,
        "scope_active": True,
        "standard_scope_available": True,
    }
    candidate = {
        "recommended_action": "INVENT_NEW_ACTION",
        "confidence": 0.99,
        "rationale": "RULE_EXTRA_CUSTOM_FIELDS_v1: fabricated output.",
        "evidence_refs": ["RULE_EXTRA_CUSTOM_FIELDS_v1"],
    }
    result = recommender.guard.validate(gap, candidate)
    assert result["recommended_action"] == "MANUAL_REVIEW"
    assert result["confidence"] <= 0.5
    assert result["evidence_refs"] == ["RULE_GUARDRAIL_REJECT_v1"]


def test_hallucination_guard_drops_unknown_evidence_ref() -> None:
    recommender = build_recommender()
    gap = {
        "scope_item": "J998",
        "gap_type": "MISSING",
        "severity": "H",
        "score": 88,
        "custom_field_excess": 0,
        "custom_code_count": 0,
        "scope_active": False,
        "standard_scope_available": True,
    }
    candidate = {
        "recommended_action": "USE_STANDARD_SCOPE_ITEM",
        "confidence": 0.92,
        "rationale": "PRECEDENT_FAKE_J45_2024 supports this.",
        "evidence_refs": ["PRECEDENT_FAKE_J45_2024"],
    }
    result = recommender.guard.validate(gap, candidate)
    assert result["recommended_action"] == "MANUAL_REVIEW"
    assert result["evidence_refs"] == ["RULE_GUARDRAIL_REJECT_v1"]


def test_low_confidence_manual_review_logs_event(tmp_path: Path) -> None:
    recommender = build_recommender(low_confidence_threshold=1.1)
    gap = {
        "scope_item": "J777",
        "gap_type": "UNKNOWN",
        "severity": "L",
        "score": 40,
        "custom_field_excess": 0,
        "custom_code_count": 0,
        "scope_active": True,
        "standard_scope_available": False,
    }
    log_path = tmp_path / "events.log"
    result = recommender.recommend(gap, log_path=log_path)
    assert result["recommended_action"] == "MANUAL_REVIEW"
    content = log_path.read_text()
    assert "low_confidence_manual_review" in content


def test_examples_cover_all_actions() -> None:
    expected = {
        "ACTIVATE_SCOPE_ITEM",
        "MANUAL_REVIEW",
        "MIGRATE_USER_EXIT_TO_BADI",
        "REDUCE_CUSTOM_FIELDS",
        "USE_STANDARD_SCOPE_ITEM",
    }
    seen = set()
    for path in (ROOT / "examples").glob("*.json"):
        payload = json.loads(path.read_text())
        seen.add(payload["output"]["recommended_action"])
    assert seen == expected
