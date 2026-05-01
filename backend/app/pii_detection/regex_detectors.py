from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import Iterable

from app.models import Finding, RedactionRect


@dataclass(frozen=True)
class PatternRule:
    name: str
    regex: re.Pattern[str]
    category: str
    sensitivity: str
    confidence: float
    reason: str
    legal_hint: str


RULES = [
    PatternRule("personnummer", re.compile(r"\b(?:19|20)?\d{6}[-+ ]?\d{4}\b"), "PERSONNUMMER", "VERY_HIGH", 0.98, "Svenskt personnummer eller samordningsnummer-liknande format.", "IMY: personnummer/samordningsnummer är extra skyddsvärda."),
    PatternRule("email", re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I), "EMAIL", "MEDIUM", 0.97, "E-postadress kan identifiera en person.", "Direkt personuppgift."),
    PatternRule("phone", re.compile(r"(?<!\w)(?:\+46|0046|0)[ \t]?(?:\d[ \t-]?){7,13}\b"), "PHONE", "MEDIUM", 0.9, "Telefonnummer kan identifiera eller kontakta en person.", "Direkt personuppgift."),
    PatternRule("iban", re.compile(r"\bSE\d{2}(?:\s?\d{4}){5}\b", re.I), "FINANCIAL", "HIGH", 0.95, "IBAN/bankuppgift.", "Ekonomisk uppgift, extra skyddsvärd i många sammanhang."),
    PatternRule("bankgiro_plusgiro", re.compile(r"\b(?:bankgiro|bg|plusgiro|pg)\s*[:#]?\s*\d{2,4}[- ]?\d{4}\b", re.I), "FINANCIAL", "HIGH", 0.9, "Bankgiro/plusgiro-liknande uppgift.", "Ekonomisk uppgift."),
    PatternRule("ip", re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "IP_ADDRESS", "LOW", 0.75, "IP-adress kan vara personuppgift beroende på kontext.", "Möjlig indirekt identifierare."),
    PatternRule("registration", re.compile(r"\b[A-HJ-PR-UW-Z]{3}\s?\d{2}[A-HJ-PR-UW-Z0-9]\b"), "REGISTRATION_NUMBER", "LOW", 0.68, "Registreringsnummer kan vara indirekt identifierare.", "Möjlig indirekt identifierare."),
    PatternRule("address", re.compile(r"\b[A-ZÅÄÖ][A-Za-zÅÄÖåäöéÉ.-]{2,}(?:gatan|vägen|gränd|torget|leden|backen|stigen|väg)\s+\d{1,4}[A-Za-z]?\b"), "ADDRESS", "HIGH", 0.82, "Adressliknande uppgift.", "Direkt eller indirekt personuppgift."),
    PatternRule("url", re.compile(r"\b(?:https?://)?(?:www\.)?(?:linkedin\.com/in/[A-Za-z0-9_.%-]+|[A-Za-z0-9.-]+\.[A-Z]{2,}/[^\s]+)\b", re.I), "URL_IDENTIFIER", "LOW", 0.78, "Personlig URL eller profil kan vara indirekt identifierare.", "Möjlig indirekt identifierare."),
]

CONTEXT_KEYWORDS = {
    "HEALTH": ["sjuk", "sjukfrånvaro", "diagnos", "rehab", "rehabilitering", "läkarintyg", "medicin", "behandling", "arbetsförmåga"],
    "UNION_MEMBERSHIP": ["fack", "facklig", "medlem i", "ombud", "förhandling"],
    "CRIMINAL_OFFENCE": ["misstänkt", "dömd", "brott", "polisanmälan", "åtal", "häktning", "beslag", "dom"],
    "PROTECTED_IDENTITY": ["skyddad identitet", "skyddad folkbokföring", "sekretessmarkering"],
    "CHILD": ["barn", "underårig", "vårdnadshavare", "född 20"],
}


def _rects_for_span(words: list[dict], start: int, end: int) -> list[RedactionRect]:
    rects = []
    for word in words:
        if word["end"] > start and word["start"] < end:
            rects.append(RedactionRect(page=word["page"], x0=word["x0"], y0=word["y0"], x1=word["x1"], y1=word["y1"]))
    return rects


def _expand_address_span(text: str, start: int, end: int) -> tuple[int, int]:
    tail = text[end : end + 90]
    extra = re.match(r"(?:,?\s+(?:S-)?\d{3}\s?\d{2}\s+[A-ZÅÄÖ][\wÅÄÖåäöéÉ.-]+(?:,?\s+[A-ZÅÄÖ][\wÅÄÖåäöéÉ.-]+)?)", tail)
    if extra:
        end += extra.end()
    return start, end


def _make_finding(
    document_id: str,
    page: int,
    text: str,
    category: str,
    sensitivity: str,
    confidence: float,
    reason: str,
    source: str,
    legal_hint: str,
    rects: list[RedactionRect],
) -> Finding:
    return Finding(
        id=str(uuid.uuid4()),
        document_id=document_id,
        page=page,
        text=text,
        category=category,
        sensitivity=sensitivity,
        confidence=confidence,
        reason=reason,
        recommended_action="MASK" if confidence >= 0.85 else "REVIEW",
        source=source,
        legal_basis_hint=legal_hint,
        rects=rects,
    )


def _line_spans(text: str) -> list[tuple[int, int, str]]:
    spans = []
    cursor = 0
    for line in text.splitlines():
        start = cursor
        end = start + len(line)
        spans.append((start, end, line))
        cursor = end + 1
    if len(spans) <= 1 and text:
        return [(0, len(text), text)]
    return spans


def detect_contact_blocks(document_id: str, page: int, text: str, words: list[dict]) -> list[Finding]:
    findings: list[Finding] = []
    lines = _line_spans(text)

    name_pattern = re.compile(r"[A-ZÅÄÖ][A-Za-zÅÄÖåäöéÉ.-]+(?:\s+[A-ZÅÄÖ][A-Za-zÅÄÖåäöéÉ.-]+){1,3}")

    for start, _end, line in lines:
        title_match = re.search(r"\bCurriculum\s+Vitae\s*[–-]\s*(" + name_pattern.pattern + r")\b", line, re.I)
        if title_match:
            value = title_match.group(1).strip()
            value_start = start + title_match.start(1)
            findings.append(
                _make_finding(
                    document_id,
                    page,
                    value,
                    "NAME",
                    "HIGH",
                    0.88,
                    "Namn i CV-rubrik.",
                    "contact-block:cv-title-name",
                    "Direkt personuppgift.",
                    _rects_for_span(words, value_start, value_start + len(value)),
                )
            )

    contact_line_indexes: set[int] = set()
    for index, (_start, _end, line) in enumerate(lines):
        if re.search(r"\b(?:address|adress|mobile|mobil|phone|telefon|tel|e-?mail|epost|e-post)\s*:", line, re.I) or "linkedin.com/in/" in line.lower():
            contact_line_indexes.add(index)

    candidate_name_indexes = set(range(min(12, len(lines))))
    for index in contact_line_indexes:
        for previous in range(max(0, index - 3), index):
            candidate_name_indexes.add(previous)

    for index in sorted(candidate_name_indexes):
        if index >= len(lines):
            continue
        start, _end, line = lines[index]
        stripped = line.strip()
        if not stripped:
            continue
        if name_pattern.fullmatch(stripped) and not re.search(r"\b(?:Referenser|References|Curriculum|Address|Adress|Mobile|Telefon|E-mail)\b", stripped, re.I):
            offset = line.find(stripped)
            findings.append(
                _make_finding(
                    document_id,
                    page,
                    stripped,
                    "NAME",
                    "HIGH",
                    0.82,
                    "Namnliknande rad i dokumentets kontakt-/rubrikdel.",
                    "contact-block:name",
                    "Direkt personuppgift.",
                    _rects_for_span(words, start + offset, start + offset + len(stripped)),
                )
            )

    field_patterns = [
        ("address", re.compile(r"\b(?:address|adress)\s*:\s*(.+)", re.I), "ADDRESS", "HIGH", 0.92, "Adressfält i kontaktblock.", "Direkt eller indirekt personuppgift."),
        ("phone", re.compile(r"\b(?:mobile|mobil|phone|telefon|tel)\s*:\s*((?:\+46|0046|0)[ \t]?(?:\d[ \t-]?){7,13})", re.I), "PHONE", "MEDIUM", 0.94, "Telefonfält i kontaktblock.", "Direkt personuppgift."),
        ("email", re.compile(r"\b(?:e-?mail|epost|e-post)\s*:\s*([A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,})", re.I), "EMAIL", "MEDIUM", 0.98, "E-postfält i kontaktblock.", "Direkt personuppgift."),
        ("linkedin", re.compile(r"\b(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_.%-]+", re.I), "URL_IDENTIFIER", "LOW", 0.84, "LinkedIn-profil i kontaktblock.", "Möjlig indirekt identifierare."),
        ("possible_birth_date", re.compile(r"^\s*((?:19|20)\d{2}-\d{2}-\d{2})\s*$"), "DATE_OF_BIRTH", "MEDIUM", 0.64, "Datum i kontaktblock. Kan vara födelsedatum, men kräver mänsklig granskning.", "Möjlig indirekt identifierare."),
    ]
    for start, _end, line in lines:
        for name, pattern, category, sensitivity, confidence, reason, legal_hint in field_patterns:
            for match in pattern.finditer(line):
                value = match.group(1) if match.lastindex else match.group(0)
                value_start = start + match.start(1) if match.lastindex else start + match.start(0)
                value_end = value_start + len(value)
                if category == "ADDRESS":
                    value_start, value_end = _expand_address_span(text, value_start, value_end)
                    value = text[value_start:value_end]
                findings.append(
                    _make_finding(
                        document_id,
                        page,
                        value.strip(),
                        category,
                        sensitivity,
                        confidence,
                        reason,
                        f"contact-block:{name}",
                        legal_hint,
                        _rects_for_span(words, value_start, value_end),
                    )
                )
    return findings


def detect_regex(document_id: str, page: int, text: str, words: list[dict]) -> list[Finding]:
    findings: list[Finding] = []
    seen: set[tuple[str, str, int]] = set()
    for rule in RULES:
        for match in rule.regex.finditer(text):
            start, end = match.start(), match.end()
            if rule.category == "ADDRESS":
                start, end = _expand_address_span(text, start, end)
            matched_text = text[start:end]
            key = (rule.category, matched_text, start)
            if key in seen:
                continue
            seen.add(key)
            findings.append(
                _make_finding(
                    document_id,
                    page,
                    matched_text,
                    rule.category,
                    rule.sensitivity,
                    rule.confidence,
                    rule.reason,
                    f"regex:{rule.name}",
                    rule.legal_hint,
                    _rects_for_span(words, start, end),
                )
            )
    findings.extend(detect_contact_blocks(document_id, page, text, words))
    lower = text.lower()
    for category, keywords in CONTEXT_KEYWORDS.items():
        for kw in keywords:
            idx = lower.find(kw)
            if idx == -1:
                continue
            sensitivity = "VERY_HIGH" if category == "PROTECTED_IDENTITY" else "HIGH"
            findings.append(
                Finding(
                    id=str(uuid.uuid4()),
                    document_id=document_id,
                    page=page,
                    text=text[idx : idx + len(kw)],
                    category=category,
                    sensitivity=sensitivity,
                    confidence=0.72,
                    reason=f"Kontextordet '{kw}' kan indikera skyddsvärd uppgift och kräver mänsklig granskning.",
                    recommended_action="REVIEW",
                    source="context-rule",
                    legal_basis_hint="Kontextregel i lokal kunskapsbank.",
                    rects=_rects_for_span(words, idx, idx + len(kw)),
                )
            )
    return findings


def merge_findings(findings: Iterable[Finding]) -> list[Finding]:
    merged: list[Finding] = []
    keys = set()
    for finding in findings:
        key = (finding.page, finding.category, finding.text.strip().lower(), tuple((r.x0, r.y0, r.x1, r.y1) for r in finding.rects))
        if key not in keys:
            keys.add(key)
            merged.append(finding)
    return merged
