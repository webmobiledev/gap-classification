from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from model.data import seeded_examples
from model.recommender import GapRecommender


def build_recommender() -> GapRecommender:
    train = seeded_examples(seed=41, per_label=24)
    return GapRecommender.from_training_examples(
        rules_path=ROOT / "rules" / "rules.yaml",
        examples=[item.gap for item in train],
        labels=[item.label for item in train],
    )


def main() -> None:
    eval_path = ROOT / "eval" / "eval_set.json"
    report_path = ROOT / "eval" / "report.md"
    log_path = ROOT / "eval" / "low_confidence_log.txt"
    log_path.write_text("")

    eval_set = json.loads(eval_path.read_text())
    recommender = build_recommender()

    labels = ["USE_STANDARD_SCOPE_ITEM", "REDUCE_CUSTOM_FIELDS", "MIGRATE_USER_EXIT_TO_BADI", "ACTIVATE_SCOPE_ITEM", "MANUAL_REVIEW"]
    confusion = {actual: {pred: 0 for pred in labels} for actual in labels}
    total = len(eval_set)
    correct = 0
    hallucinations = 0
    calibration_errors: list[float] = []

    for item in eval_set:
        result = recommender.recommend(item["gap"], log_path=log_path)
        predicted = result["recommended_action"]
        actual = item["label"]
        confusion[actual][predicted] += 1
        is_correct = int(predicted == actual)
        correct += is_correct
        calibration_errors.append(abs(float(result["confidence"]) - is_correct))
        if result["evidence_refs"] == ["RULE_GUARDRAIL_REJECT_v1"]:
            hallucinations += 1

    accuracy = correct / total
    hallucination_rate = hallucinations / total
    mean_calibration = sum(calibration_errors) / len(calibration_errors)

    lines = [
        "# Evaluation Report",
        "",
        f"- examples: {total}",
        f"- accuracy: {accuracy:.4f}",
        f"- hallucination_rate: {hallucination_rate:.4f}",
        f"- mean_confidence_calibration_error: {mean_calibration:.4f}",
        "",
        "## Confusion Matrix",
        "",
        "| actual \\ predicted | " + " | ".join(labels) + " |",
        "|---|" + "|".join(["---"] * len(labels)) + "|",
    ]
    for actual in labels:
        row = [str(confusion[actual][pred]) for pred in labels]
        lines.append(f"| {actual} | " + " | ".join(row) + " |")

    report_path.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

