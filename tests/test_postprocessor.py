from app.models import Finding, RedactionRect
from app.pii_detection.postprocessor import consolidate_findings


def test_consolidate_prefers_broader_contact_block_finding():
    narrow = Finding(
        id="narrow",
        document_id="doc",
        page=0,
        text="Testgatan 54A",
        category="ADDRESS",
        confidence=0.82,
        source="regex:address",
        rects=[RedactionRect(page=0, x0=10, y0=10, x1=80, y1=20)],
    )
    broad = Finding(
        id="broad",
        document_id="doc",
        page=0,
        text="Testgatan 54A, S-131 42 Nacka, Sweden",
        category="ADDRESS",
        confidence=0.92,
        source="contact-block:address",
        rects=[RedactionRect(page=0, x0=10, y0=10, x1=180, y1=20)],
    )

    result = consolidate_findings([narrow, broad])

    assert len(result) == 1
    assert result[0].id == "broad"
