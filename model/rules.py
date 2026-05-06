from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class Rule:
    id: str
    action: str
    description: str
    rationale_template: str
    priority: int
    when: dict


def _match_value(actual, expected) -> bool:
    return actual == expected


def _matches(rule: Rule, gap: dict) -> bool:
    when = rule.when
    if "gap_type" in when and not _match_value(gap.get("gap_type"), when["gap_type"]):
        return False
    if "severity_in" in when and gap.get("severity") not in when["severity_in"]:
        return False
    if "min_score" in when and gap.get("score", 0) < when["min_score"]:
        return False
    if "max_score" in when and gap.get("score", 0) > when["max_score"]:
        return False
    if "min_custom_field_excess" in when and gap.get("custom_field_excess", 0) < when["min_custom_field_excess"]:
        return False
    if "max_custom_field_excess" in when and gap.get("custom_field_excess", 0) > when["max_custom_field_excess"]:
        return False
    if "min_custom_code_count" in when and gap.get("custom_code_count", 0) < when["min_custom_code_count"]:
        return False
    if "standard_scope_available" in when and bool(gap.get("standard_scope_available", False)) != when["standard_scope_available"]:
        return False
    return True


class RulesStore:
    def __init__(self, rules: list[Rule]) -> None:
        self.rules = rules
        self.by_id = {rule.id: rule for rule in rules}

    @classmethod
    def load(cls, path: str | Path) -> "RulesStore":
        payload = json.loads(Path(path).read_text())
        rules = [
            Rule(
                id=item["id"],
                action=item["action"],
                description=item["description"],
                rationale_template=item["rationale_template"],
                priority=int(item["priority"]),
                when=item["when"],
            )
            for item in payload["rules"]
        ]
        return cls(rules)

    def has_rule(self, rule_id: str) -> bool:
        return rule_id in self.by_id

    def for_action(self, gap: dict, action: str) -> list[Rule]:
        matched = [rule for rule in self.rules if rule.action == action and _matches(rule, gap)]
        return sorted(matched, key=lambda rule: rule.priority)

    def rationale_for(self, rule_ids: list[str], gap: dict) -> str:
        if not rule_ids:
            return ""
        primary = self.by_id[rule_ids[0]]
        return primary.rationale_template.format(
            scope_item=gap.get("scope_item", "UNKNOWN"),
            gap_type=gap.get("gap_type", "UNKNOWN"),
            score=gap.get("score", 0),
            customer_name=gap.get("customer_name", ""),
            rule_id=primary.id,
        )

