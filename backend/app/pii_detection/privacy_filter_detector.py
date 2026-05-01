from __future__ import annotations

import uuid

from app.models import Finding, RedactionRect


LABEL_MAP = {
    "private_person": ("NAME", "HIGH", "Personnamn eller privat personreferens enligt OpenAI Privacy Filter."),
    "private_address": ("ADDRESS", "HIGH", "Privat adress enligt OpenAI Privacy Filter."),
    "private_email": ("EMAIL", "MEDIUM", "E-postadress enligt OpenAI Privacy Filter."),
    "private_phone": ("PHONE", "MEDIUM", "Telefonnummer enligt OpenAI Privacy Filter."),
    "private_url": ("OTHER", "LOW", "Privat URL eller länk enligt OpenAI Privacy Filter."),
    "private_date": ("OTHER", "MEDIUM", "Privat datum enligt OpenAI Privacy Filter."),
    "account_number": ("FINANCIAL", "HIGH", "Kontonummer eller annan kontoidentifierare enligt OpenAI Privacy Filter."),
    "secret": ("OTHER", "VERY_HIGH", "Hemlig uppgift, lösenord eller nyckel enligt OpenAI Privacy Filter."),
    "redacted": ("OTHER", "MEDIUM", "Personuppgift enligt OpenAI Privacy Filter."),
}


def _rects_for_span(words: list[dict], start: int, end: int) -> list[RedactionRect]:
    rects = []
    for word in words:
        if word["end"] > start and word["start"] < end:
            rects.append(
                RedactionRect(
                    page=word["page"],
                    x0=word["x0"],
                    y0=word["y0"],
                    x1=word["x1"],
                    y1=word["y1"],
                )
            )
    return rects


class PrivacyFilterDetector:
    def __init__(self, enabled: bool = True, device: str = "cpu"):
        self.enabled = enabled
        self.device = device
        self._opf = None

    def _client(self):
        if self._opf is None:
            from opf._api import OPF

            self._opf = OPF(device=self.device, output_mode="typed")
        return self._opf

    def detect(self, document_id: str, page: int, text: str, words: list[dict]) -> tuple[list[Finding], str | None]:
        if not self.enabled or not text.strip():
            return [], None
        try:
            result = self._client().redact(text)
        except Exception as exc:
            return [], f"OpenAI Privacy Filter hoppades över: {exc}"

        findings: list[Finding] = []
        for span in result.detected_spans:
            category, sensitivity, reason = LABEL_MAP.get(span.label, ("OTHER", "MEDIUM", "Personuppgift enligt OpenAI Privacy Filter."))
            findings.append(
                Finding(
                    id=str(uuid.uuid4()),
                    document_id=document_id,
                    page=page,
                    text=span.text,
                    category=category,
                    sensitivity=sensitivity,
                    confidence=0.86,
                    reason=reason,
                    recommended_action="MASK" if sensitivity in {"HIGH", "VERY_HIGH"} else "REVIEW",
                    source=f"openai-privacy-filter:{span.label}",
                    legal_basis_hint="Lokalt OpenAI Privacy Filter-lager. Kräver mänsklig granskning.",
                    requires_human_review=True,
                    rects=_rects_for_span(words, span.start, span.end),
                )
            )
        return findings, getattr(result, "warning", None)
