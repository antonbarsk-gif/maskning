from __future__ import annotations

from pathlib import Path

import fitz

from app.models import Finding


def extract_text(pdf_path: Path) -> str:
    doc = fitz.open(pdf_path)
    try:
        return "\n".join(page.get_text("text") for page in doc)
    finally:
        doc.close()


def verify_removed(pdf_path: Path, findings: list[Finding]) -> tuple[bool, list[str]]:
    exported_text = extract_text(pdf_path).lower()
    terms = [f.text.strip() for f in findings if f.text and len(f.text.strip()) >= 4]
    remaining = sorted({term for term in terms if term.lower() in exported_text})
    return not remaining, remaining
