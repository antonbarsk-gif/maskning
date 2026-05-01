from __future__ import annotations

import json
from pathlib import Path

from app.config import KNOWLEDGE_DIR
from app.models import Finding, FindingStatus


class RulesEngine:
    def __init__(self, rules_path: Path = KNOWLEDGE_DIR / "rules.json"):
        self.rules_path = rules_path
        self.rules = json.loads(rules_path.read_text(encoding="utf-8")) if rules_path.exists() else {}

    def apply_review_logic(self, findings: list[Finding]) -> list[Finding]:
        for finding in findings:
            if finding.confidence >= 0.85 and finding.category in {"PERSONNUMMER", "EMAIL", "PHONE", "FINANCIAL"}:
                finding.recommended_action = "MASK"
            elif finding.confidence >= 0.45:
                finding.recommended_action = "REVIEW"
            else:
                finding.recommended_action = "IGNORE"
            finding.status = FindingStatus.PROPOSED
            finding.requires_human_review = True
        return findings
