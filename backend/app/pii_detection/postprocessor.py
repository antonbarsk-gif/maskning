from __future__ import annotations

from app.models import Finding


SOURCE_PRIORITY = {
    "manual": 100,
    "contact-block": 80,
    "regex": 70,
    "openai-privacy-filter": 60,
    "ollama": 50,
    "context-rule": 40,
}


def _source_priority(source: str) -> int:
    for prefix, priority in SOURCE_PRIORITY.items():
        if source.startswith(prefix):
            return priority
    return 10


def _bounds(finding: Finding) -> tuple[float, float, float, float] | None:
    if not finding.rects:
        return None
    return (
        min(rect.x0 for rect in finding.rects),
        min(rect.y0 for rect in finding.rects),
        max(rect.x1 for rect in finding.rects),
        max(rect.y1 for rect in finding.rects),
    )


def _overlap_ratio(a: Finding, b: Finding) -> float:
    a_bounds = _bounds(a)
    b_bounds = _bounds(b)
    if not a_bounds or not b_bounds or a.page != b.page:
        return 0
    ax0, ay0, ax1, ay1 = a_bounds
    bx0, by0, bx1, by1 = b_bounds
    ix0, iy0 = max(ax0, bx0), max(ay0, by0)
    ix1, iy1 = min(ax1, bx1), min(ay1, by1)
    if ix1 <= ix0 or iy1 <= iy0:
        return 0
    intersection = (ix1 - ix0) * (iy1 - iy0)
    smaller = min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0))
    return intersection / smaller if smaller else 0


def _score(finding: Finding) -> tuple[float, int, int]:
    return (finding.confidence, _source_priority(finding.source), len(finding.text or ""))


def consolidate_findings(findings: list[Finding]) -> list[Finding]:
    ordered = sorted(findings, key=_score, reverse=True)
    kept: list[Finding] = []
    for candidate in ordered:
        candidate_text = (candidate.text or "").strip().lower()
        duplicate = False
        for existing in kept:
            existing_text = (existing.text or "").strip().lower()
            same_text = candidate.page == existing.page and candidate.category == existing.category and candidate_text == existing_text
            nested_text = candidate.page == existing.page and candidate.category == existing.category and candidate_text and existing_text and (candidate_text in existing_text or existing_text in candidate_text)
            overlapping = candidate.category == existing.category and _overlap_ratio(candidate, existing) >= 0.8
            if same_text or (nested_text and overlapping):
                duplicate = True
                break
        if not duplicate:
            kept.append(candidate)
    return sorted(kept, key=lambda finding: (finding.page, finding.category, -(finding.confidence), finding.text))
