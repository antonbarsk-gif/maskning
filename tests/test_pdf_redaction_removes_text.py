from pathlib import Path

import fitz

from app.models import Finding, RedactionRect
from app.redaction.pdf_redactor import PdfRedactor
from app.redaction.verification import extract_text, verify_removed


def test_pdf_redaction_removes_text(tmp_path: Path):
    source = tmp_path / "source.pdf"
    output = tmp_path / "redacted.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Hemligt personnummer 19900101-1234", fontsize=12)
    doc.save(source)
    doc.close()

    doc = fitz.open(source)
    rects = doc[0].search_for("19900101-1234")
    doc.close()
    finding = Finding(
        id="f1",
        document_id="d1",
        page=0,
        text="19900101-1234",
        category="PERSONNUMMER",
        sensitivity="VERY_HIGH",
        confidence=1,
        reason="test",
        rects=[RedactionRect(page=0, x0=rects[0].x0, y0=rects[0].y0, x1=rects[0].x1, y1=rects[0].y1)],
        status="APPROVED",
    )
    PdfRedactor().redact(source, output, [finding])
    assert "19900101-1234" not in extract_text(output)
    ok, remaining = verify_removed(output, [finding])
    assert ok
    assert remaining == []
