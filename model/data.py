from __future__ import annotations

from dataclasses import dataclass
import random


@dataclass(frozen=True)
class LabeledGap:
    gap: dict
    label: str


def _missing_gap(i: int, rng: random.Random) -> LabeledGap:
    score = rng.randint(82, 97)
    severity = "H" if score >= 90 else "M"
    return LabeledGap(
        gap={
            "scope_item": f"J{100 + i}",
            "gap_type": "MISSING",
            "severity": severity,
            "score": score,
            "custom_field_excess": 0,
            "custom_code_count": 0,
            "scope_active": False,
            "standard_scope_available": True,
            "customer_name": "ACME Corp" if i % 7 == 0 else "",
        },
        label="USE_STANDARD_SCOPE_ITEM",
    )


def _extra_custom_gap(i: int, rng: random.Random) -> LabeledGap:
    excess = rng.randint(2, 7)
    score = rng.randint(58, 88)
    severity = "H" if excess >= 5 else "M"
    return LabeledGap(
        gap={
            "scope_item": f"J{200 + i}",
            "gap_type": "EXTRA_CUSTOM",
            "severity": severity,
            "score": score,
            "custom_field_excess": excess,
            "custom_code_count": 0,
            "scope_active": True,
            "standard_scope_available": True,
            "customer_name": "",
        },
        label="REDUCE_CUSTOM_FIELDS",
    )


def _custom_code_gap(i: int, rng: random.Random) -> LabeledGap:
    count = rng.randint(2, 8)
    score = rng.randint(63, 96)
    severity = "H" if count >= 5 else "M"
    return LabeledGap(
        gap={
            "scope_item": f"J{300 + i}",
            "gap_type": "CUSTOM_CODE_RISK",
            "severity": severity,
            "score": score,
            "custom_field_excess": 0,
            "custom_code_count": count,
            "scope_active": True,
            "standard_scope_available": True,
            "customer_name": "Globex" if i % 9 == 0 else "",
        },
        label="MIGRATE_USER_EXIT_TO_BADI",
    )


def _deactivated_gap(i: int, rng: random.Random) -> LabeledGap:
    score = rng.randint(75, 93)
    severity = "H" if score >= 85 else "M"
    return LabeledGap(
        gap={
            "scope_item": f"J{400 + i}",
            "gap_type": "DEACTIVATED",
            "severity": severity,
            "score": score,
            "custom_field_excess": 0,
            "custom_code_count": 0,
            "scope_active": False,
            "standard_scope_available": True,
            "customer_name": "",
        },
        label="ACTIVATE_SCOPE_ITEM",
    )


def _manual_review_gap(i: int, rng: random.Random) -> LabeledGap:
    variant = i % 4
    if variant == 0:
        gap = {
            "scope_item": f"J{500 + i}",
            "gap_type": "UNKNOWN",
            "severity": "L",
            "score": rng.randint(20, 48),
            "custom_field_excess": 0,
            "custom_code_count": 0,
            "scope_active": True,
            "standard_scope_available": False,
            "customer_name": "",
        }
    elif variant == 1:
        gap = {
            "scope_item": f"J{500 + i}",
            "gap_type": "EXTRA_CUSTOM",
            "severity": "L",
            "score": rng.randint(32, 50),
            "custom_field_excess": 1,
            "custom_code_count": 0,
            "scope_active": True,
            "standard_scope_available": True,
            "customer_name": "",
        }
    elif variant == 2:
        gap = {
            "scope_item": f"J{500 + i}",
            "gap_type": "CUSTOM_CODE_RISK",
            "severity": "L",
            "score": rng.randint(35, 54),
            "custom_field_excess": 0,
            "custom_code_count": 1,
            "scope_active": True,
            "standard_scope_available": True,
            "customer_name": "",
        }
    else:
        gap = {
            "scope_item": f"J{500 + i}",
            "gap_type": "MISSING",
            "severity": "M",
            "score": rng.randint(52, 63),
            "custom_field_excess": 0,
            "custom_code_count": 0,
            "scope_active": False,
            "standard_scope_available": False,
            "customer_name": "Initech",
        }
    return LabeledGap(gap=gap, label="MANUAL_REVIEW")


def seeded_examples(seed: int, per_label: int = 20) -> list[LabeledGap]:
    rng = random.Random(seed)
    examples: list[LabeledGap] = []
    generators = (
        _missing_gap,
        _extra_custom_gap,
        _custom_code_gap,
        _deactivated_gap,
        _manual_review_gap,
    )
    for gen in generators:
        for i in range(per_label):
            examples.append(gen(i, rng))
    rng.shuffle(examples)
    return examples

