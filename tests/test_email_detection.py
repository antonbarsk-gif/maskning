from app.pii_detection.regex_detectors import detect_regex


def test_email_detection():
    text = "Kontakta kalle.karlsson@example.test för besked."
    words = [
        {"page": 0, "text": "kalle.karlsson@example.test", "start": 9, "end": 35, "x0": 10, "y0": 10, "x1": 120, "y1": 20}
    ]
    findings = detect_regex("doc", 0, text, words)
    assert any(f.category == "EMAIL" for f in findings)
