from app.pii_detection.regex_detectors import detect_regex


def _words_for(text: str):
    words = []
    cursor = 0
    for index, word in enumerate(text.split()):
        start = text.find(word, cursor)
        end = start + len(word)
        cursor = end
        words.append({"page": 0, "text": word, "start": start, "end": end, "x0": index * 10, "y0": 10, "x1": index * 10 + 8, "y1": 20})
    return words


def test_swedish_address_expands_to_postal_city_country():
    text = "Address: Testgatan 54A, S-131 42 Nacka, Sweden E-mail: test@example.com"
    findings = detect_regex("doc", 0, text, _words_for(text))

    assert any(f.category == "ADDRESS" and f.text == "Testgatan 54A, S-131 42 Nacka, Sweden" for f in findings)
    assert not any(f.category == "REGISTRATION_NUMBER" and "54A" in f.text for f in findings)


def test_cv_contact_block_detection():
    text = "\n".join(
        [
            "Karin Testsson",
            "Address: Testgatan 54A, S-131 42 Nacka, Sweden",
            "E-mail: karin.testsson@example.test",
            "Mobile: +46 737 83 94 81",
            "https://www.linkedin.com/in/karintestsson",
        ]
    )
    findings = detect_regex("doc", 0, text, _words_for(text))

    assert any(f.category == "NAME" and f.text == "Karin Testsson" for f in findings)
    assert any(f.category == "ADDRESS" and "S-131 42 Nacka" in f.text for f in findings)
    assert any(f.category == "EMAIL" and f.text == "karin.testsson@example.test" for f in findings)
    assert any(f.category == "PHONE" and f.text == "+46 737 83 94 81" for f in findings)
    assert any(f.category == "URL_IDENTIFIER" and "linkedin.com/in/karintestsson" in f.text for f in findings)


def test_cv_title_and_footer_contact_name_detection():
    text = "\n".join(
        [
            "Curriculum Vitae - Erik Exempel",
            "IT-kunskaper:",
            "Referenser lamnas pa begaran",
            "",
            "Erik Exempel",
            "Exempelgatan 13A 97434 Lulea",
            "070 68 20 463",
            "erik.exempel@example.test",
            "1990-03-22",
        ]
    )
    findings = detect_regex("doc", 0, text, _words_for(text))

    assert any(f.category == "NAME" and f.text == "Erik Exempel" and f.source == "contact-block:cv-title-name" for f in findings)
    assert any(f.category == "NAME" and f.text == "Erik Exempel" and f.source == "contact-block:name" for f in findings)
    assert any(f.category == "PHONE" and f.text == "070 68 20 463" for f in findings)
    assert any(f.category == "EMAIL" and f.text == "erik.exempel@example.test" for f in findings)
    assert any(f.category == "DATE_OF_BIRTH" and f.text == "1990-03-22" and f.recommended_action == "REVIEW" for f in findings)
