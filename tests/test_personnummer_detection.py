from app.pii_detection.regex_detectors import detect_regex


def test_personnummer_detection():
    text = "Anna Andersson har personnummer 19900101-1234."
    words = [
        {"page": 0, "text": "19900101-1234", "start": 34, "end": 47, "x0": 10, "y0": 10, "x1": 90, "y1": 20}
    ]
    findings = detect_regex("doc", 0, text, words)
    assert any(f.category == "PERSONNUMMER" and f.confidence > 0.9 for f in findings)
