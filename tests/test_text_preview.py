from app.anonymization.text_preview import build_text_preview
from app.models import Finding


def test_text_preview_redact_annotate_and_hash():
    finding = Finding(id="1", document_id="doc", page=0, text="Karin Testsson", category="NAME", confidence=1)
    text = "Karin Testsson skickade dokumentet."

    assert build_text_preview(text, [finding], strategy="redact") == "[NAME] skickade dokumentet."
    assert build_text_preview(text, [finding], strategy="annotate") == "<NAME: Karin Testsson> skickade dokumentet."
    hashed = build_text_preview(text, [finding], strategy="hash", salt="doc")
    assert hashed.startswith("<NAME_")
    assert "Karin Testsson" not in hashed
