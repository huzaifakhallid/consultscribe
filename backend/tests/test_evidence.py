from app.pipeline.evidence import quote_in_line, ungrounded_numbers

LINE = "Your temperature is 38.4, and I don\u2019t see any swelling."


def test_exact_quote_matches() -> None:
    assert quote_in_line("temperature is 38.4", LINE)


def test_curly_apostrophe_matches_straight() -> None:
    assert quote_in_line("I don't see any swelling", LINE)


def test_partial_number_rejected() -> None:
    assert not quote_in_line("temperature is 38", LINE)


def test_skipped_word_rejected() -> None:
    assert not quote_in_line("temperature 38.4", LINE)


def test_partial_word_rejected() -> None:
    assert not quote_in_line("see any swell", LINE)


def test_punctuation_only_rejected() -> None:
    assert not quote_in_line("...", LINE)


def test_number_found_in_quote() -> None:
    assert ungrounded_numbers("500 mg", ["take 500 milligrams"]) == []


def test_number_missing_from_quote() -> None:
    assert ungrounded_numbers("500 mg", ["take some paracetamol"]) == ["500"]


def test_blood_pressure_number() -> None:
    assert ungrounded_numbers("120/80", ["blood pressure is 120/80"]) == []
