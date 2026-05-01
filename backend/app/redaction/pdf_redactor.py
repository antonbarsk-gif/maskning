from __future__ import annotations

from pathlib import Path

import fitz

from app.models import Finding


class PdfRedactor:
    def redact(self, source_pdf: Path, output_pdf: Path, findings: list[Finding]) -> None:
        doc = fitz.open(source_pdf)
        try:
            doc.set_metadata({})
            for finding in findings:
                for rect in finding.rects:
                    page = doc[rect.page]
                    pdf_rect = fitz.Rect(rect.x0, rect.y0, rect.x1, rect.y1)
                    page.add_redact_annot(pdf_rect, fill=(0, 0, 0))
            for page in doc:
                page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS)
            output_pdf.parent.mkdir(parents=True, exist_ok=True)
            doc.save(output_pdf, garbage=4, deflate=True, clean=True)
        finally:
            doc.close()
