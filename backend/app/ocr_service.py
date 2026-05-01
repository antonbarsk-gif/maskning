from __future__ import annotations

from pathlib import Path

import fitz


class OcrService:
    def ocr_pdf_if_needed(self, pdf_path: Path) -> tuple[Path, list[str]]:
        warnings: list[str] = []
        doc = fitz.open(pdf_path)
        try:
            has_text = any(page.get_text("text").strip() for page in doc)
        finally:
            doc.close()
        if has_text:
            return pdf_path, warnings
        try:
            import pytesseract  # noqa: F401
        except Exception:
            warnings.append("OCR behövs sannolikt, men Tesseract/pytesseract är inte tillgängligt. Dokumentet kan ändå granskas visuellt och maskeras manuellt.")
            return pdf_path, warnings
        warnings.append("OCR-stub: Tesseract finns, men full PDF-OCR-pipeline är avgränsad i MVP. Använd manuell maskering för skannade sidor.")
        return pdf_path, warnings
