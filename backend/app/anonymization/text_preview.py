from __future__ import annotations

import hashlib
import re

from app.models import Finding


def replacement_for(finding: Finding, strategy: str, salt: str = "") -> str:
    category = finding.category or "OTHER"
    if strategy == "annotate":
        return f"<{category}: {finding.text}>"
    if strategy == "hash":
        digest = hashlib.sha256(f"{salt}:{category}:{finding.text}".encode("utf-8")).hexdigest()[:10]
        return f"<{category}_{digest}>"
    return f"[{category}]"


def build_text_preview(page_text: str, findings: list[Finding], strategy: str = "redact", salt: str = "") -> str:
    preview = page_text
    terms = sorted({finding.text for finding in findings if finding.text and len(finding.text.strip()) >= 3}, key=len, reverse=True)
    finding_by_term = {finding.text: finding for finding in findings if finding.text}
    for term in terms:
        finding = finding_by_term[term]
        replacement = replacement_for(finding, strategy, salt)
        preview = re.sub(re.escape(term), replacement, preview)
    return preview
