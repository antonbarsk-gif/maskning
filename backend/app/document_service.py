from __future__ import annotations

import shutil
from pathlib import Path

import fitz
from PIL import Image

from app.config import ALLOWED_EXTENSIONS, DISCLAIMER, MAX_UPLOAD_BYTES
from app.models import DocumentSummary, Finding, PageText
from app.ocr_service import OcrService
from app.pii_detection.llm_detector import LlmDetector
from app.pii_detection.postprocessor import consolidate_findings
from app.pii_detection.privacy_filter_detector import PrivacyFilterDetector
from app.pii_detection.regex_detectors import detect_regex, merge_findings
from app.pii_detection.rules_engine import RulesEngine
from app.storage.file_store import FileStore


class DocumentService:
    def __init__(self, store: FileStore):
        self.store = store
        self.ocr = OcrService()
        self.rules = RulesEngine()
        self.llm = LlmDetector()
        self.privacy_filter = PrivacyFilterDetector()

    async def ingest(self, filename: str, content: bytes) -> DocumentSummary:
        if len(content) > MAX_UPLOAD_BYTES:
            raise ValueError("Filen är större än maxgränsen 25 MB.")
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ValueError("Filtypen stöds inte i MVP.")
        document_id, doc_dir = self.store.create_document_dir()
        original = doc_dir / f"original{ext}"
        original.write_bytes(content)
        pdf_path = self._to_pdf(original, ext, doc_dir)
        work_pdf = doc_dir / "work.pdf"
        shutil.copyfile(pdf_path, work_pdf)
        processed_pdf, warnings = self.ocr.ocr_pdf_if_needed(work_pdf)
        pages = self.extract_pages(document_id, processed_pdf)
        all_findings = []
        for page_text in pages:
            all_findings.extend(detect_regex(document_id, page_text.page, page_text.text, page_text.words))
        findings = consolidate_findings(self.rules.apply_review_logic(merge_findings(all_findings)))
        warnings = list(dict.fromkeys(warnings))
        self.store.write_json(document_id, "meta.json", {"id": document_id, "filename": filename, "status": "FAST_READY", "pages": len(pages), "warnings": warnings})
        self.store.write_json(document_id, "pages.json", [p.model_dump() for p in pages])
        self.store.write_json(document_id, "findings.json", [f.model_dump(mode="json") for f in findings])
        return DocumentSummary(id=document_id, filename=filename, status="FAST_READY", pages=len(pages), warnings=warnings, disclaimer=DISCLAIMER)

    async def run_deep_analysis(self, document_id: str) -> dict:
        meta = self.store.read_json(document_id, "meta.json")
        if not meta:
            raise ValueError("Dokumentet saknas.")
        if meta.get("status") == "DEEP_RUNNING":
            return meta
        meta["status"] = "DEEP_RUNNING"
        self.store.write_json(document_id, "meta.json", meta)

        warnings = list(meta.get("warnings", []))
        pages = [PageText.model_validate(page) for page in self.store.read_json(document_id, "pages.json", [])]
        existing = self.store.read_json(document_id, "findings.json", [])
        deep_findings = []
        for page_text in pages:
            privacy_findings, privacy_warning = self.privacy_filter.detect(document_id, page_text.page, page_text.text, page_text.words)
            deep_findings.extend(privacy_findings)
            if privacy_warning:
                warnings.append(privacy_warning)
            llm_findings, llm_warning = await self.llm.detect(document_id, page_text.page, page_text.text)
            deep_findings.extend(llm_findings)
            if llm_warning:
                warnings.append(llm_warning)

        enriched = self.rules.apply_review_logic(deep_findings)
        merged = self._merge_preserving_existing(existing, [f.model_dump(mode="json") for f in enriched])
        consolidated = consolidate_findings([Finding.model_validate(item) for item in merged])
        self.store.write_json(document_id, "findings.json", [f.model_dump(mode="json") for f in consolidated])
        meta["status"] = "READY"
        meta["warnings"] = list(dict.fromkeys(warnings))
        self.store.write_json(document_id, "meta.json", meta)
        return meta

    def _merge_preserving_existing(self, existing: list[dict], incoming: list[dict]) -> list[dict]:
        keys = {(item.get("page"), item.get("category"), (item.get("text") or "").strip().lower(), item.get("source")) for item in existing}
        merged = list(existing)
        for item in incoming:
            key = (item.get("page"), item.get("category"), (item.get("text") or "").strip().lower(), item.get("source"))
            if key not in keys:
                keys.add(key)
                merged.append(item)
        return merged

    def _to_pdf(self, original: Path, ext: str, doc_dir: Path) -> Path:
        if ext == ".pdf":
            return original
        pdf_path = doc_dir / "converted.pdf"
        if ext in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
            image = Image.open(original).convert("RGB")
            image.save(pdf_path)
            return pdf_path
        if ext == ".docx":
            from docx import Document

            self._docx_to_simple_pdf(Document(original), pdf_path)
            return pdf_path
        raise ValueError("Filtypen stöds inte.")

    def _docx_to_simple_pdf(self, document, pdf_path: Path) -> None:
        pdf = fitz.open()
        page_width = 595
        page_height = 842
        margin_x = 50
        margin_y = 50
        line_height = 15
        font_size = 10.5
        usable_chars = 92
        y = margin_y
        page = pdf.new_page(width=page_width, height=page_height)

        def new_page():
            nonlocal page, y
            page = pdf.new_page(width=page_width, height=page_height)
            y = margin_y

        def add_line(line: str, bold: bool = False):
            nonlocal y
            if y > page_height - margin_y:
                new_page()
            page.insert_text((margin_x, y), line, fontsize=font_size, fontname="helv", render_mode=0)
            y += line_height if not bold else line_height + 2

        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if not text:
                y += line_height
                if y > page_height - margin_y:
                    new_page()
                continue
            words = text.split()
            line = ""
            for word in words:
                candidate = f"{line} {word}".strip()
                if len(candidate) > usable_chars and line:
                    add_line(line)
                    line = word
                else:
                    line = candidate
            if line:
                add_line(line)
        if pdf.page_count == 0:
            pdf.new_page(width=page_width, height=page_height)
        pdf.save(pdf_path)
        pdf.close()

    def extract_pages(self, document_id: str, pdf_path: Path) -> list[PageText]:
        doc = fitz.open(pdf_path)
        pages: list[PageText] = []
        try:
            for page_index, page in enumerate(doc):
                words_raw = page.get_text("words")
                words = []
                text_parts = []
                cursor = 0
                previous_line_key = None
                for raw in sorted(words_raw, key=lambda w: (w[5], w[6], w[7])):
                    word_text = raw[4]
                    line_key = (raw[5], raw[6])
                    if text_parts and previous_line_key != line_key:
                        text_parts.append("\n")
                        cursor += 1
                    elif text_parts:
                        text_parts.append(" ")
                        cursor += 1
                    start = cursor
                    text_parts.append(word_text)
                    cursor += len(word_text)
                    words.append({"page": page_index, "text": word_text, "start": start, "end": cursor, "x0": raw[0], "y0": raw[1], "x1": raw[2], "y1": raw[3]})
                    previous_line_key = line_key
                page_text = "".join(text_parts)
                pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
                pix.save(self.store.path(document_id) / "pages" / f"{page_index}.png")
                pages.append(PageText(page=page_index, width=page.rect.width, height=page.rect.height, text=page_text, words=words))
        finally:
            doc.close()
        return pages

    def summary(self, document_id: str) -> DocumentSummary:
        meta = self.store.read_json(document_id, "meta.json")
        return DocumentSummary(**meta, disclaimer=DISCLAIMER)
