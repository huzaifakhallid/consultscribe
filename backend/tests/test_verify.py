from app.pipeline.verify import verify
from tests.helpers import extraction, lines

TRANSCRIPT = lines(
    ("doctor", "What brings you in today?"),
    ("patient", "I've had a sore throat and fever for 3 days. No cough."),
    ("doctor", "Your temperature is 38.4 and your tonsils look swollen."),
    ("doctor", "This is tonsillitis. Take paracetamol 500 milligrams every 6 hours."),
    ("doctor", "Come back in 1 week if it is no better."),
)


def ev(line: int, quote: str) -> dict:
    return {"line": line, "quote": quote}


def symptom(**kw: object) -> dict:
    base = {
        "name": "Sore throat",
        "assertion": "present",
        "duration": "3 days",
        "severity": None,
        "evidence": [ev(2, "sore throat and fever for 3 days")],
    }
    return {**base, **kw}


def med(**kw: object) -> dict:
    base = {
        "name": "Paracetamol",
        "status": "prescribed",
        "dose": "500 milligrams",
        "route": None,
        "frequency": "every 6 hours",
        "duration": None,
        "evidence": [ev(4, "Take paracetamol 500 milligrams every 6 hours")],
    }
    return {**base, **kw}


def only(**groups: list) -> str | None:
    [item] = verify(extraction(**groups), TRANSCRIPT)
    return item.rejection


def test_grounded_symptom_passes() -> None:
    assert only(symptoms=[symptom()]) is None


def test_no_evidence_rejected() -> None:
    assert only(symptoms=[symptom(evidence=[])]) == "No evidence was given."


def test_missing_line_rejected() -> None:
    assert only(symptoms=[symptom(evidence=[ev(99, "sore throat")])]) == "Line 99 does not exist."


def test_invented_quote_rejected() -> None:
    rejection = only(symptoms=[symptom(name="Earache", evidence=[ev(2, "my ear hurts badly")])])
    assert rejection == 'The quote "my ear hurts badly" is not in line 2.'


def test_quote_on_wrong_line_rejected() -> None:
    assert only(symptoms=[symptom(evidence=[ev(3, "sore throat")])]) is not None


def test_finding_number_must_be_quoted() -> None:
    finding = {
        "name": "Temperature",
        "value": "39.4",
        "unit": "C",
        "evidence": [ev(3, "Your temperature is 38.4")],
    }
    assert only(findings=[finding]) == "The number 39.4 in value is not in the quotes."


def test_finding_with_quoted_number_passes() -> None:
    finding = {
        "name": "Temperature",
        "value": "38.4",
        "unit": None,
        "evidence": [ev(3, "Your temperature is 38.4")],
    }
    assert only(findings=[finding]) is None


def test_dose_number_must_be_quoted() -> None:
    assert only(medications=[med(dose="1000 milligrams")]) == (
        "The number 1000 in dose is not in the quotes."
    )


def test_frequency_number_must_be_quoted() -> None:
    assert only(medications=[med(frequency="every 4 hours")]) == (
        "The number 4 in frequency is not in the quotes."
    )


def test_symptom_duration_number_must_be_quoted() -> None:
    assert only(symptoms=[symptom(duration="5 days")]) == (
        "The number 5 in duration is not in the quotes."
    )


def test_follow_up_timeframe_must_be_quoted() -> None:
    follow_up = {
        "instruction": "Return if no better",
        "timeframe": "2 weeks",
        "evidence": [ev(5, "Come back in 1 week if it is no better")],
    }
    assert only(follow_ups=[follow_up]) == "The number 2 in timeframe is not in the quotes."


def test_prescription_quoting_doctor_passes() -> None:
    assert only(medications=[med()]) is None


def test_prescription_quoting_only_patient_rejected() -> None:
    rejection = only(
        medications=[med(evidence=[ev(2, "sore throat and fever")], dose=None, frequency=None)]
    )
    assert rejection == "A prescribed medication must quote the doctor."


def test_current_medication_may_quote_patient() -> None:
    current = med(
        status="current", dose=None, frequency=None, evidence=[ev(2, "sore throat and fever")]
    )
    assert only(medications=[current]) is None


def test_diagnosis_must_quote_doctor() -> None:
    diagnosis = {
        "name": "Tonsillitis",
        "certainty": "confirmed",
        "evidence": [ev(2, "I've had a sore throat")],
    }
    assert only(diagnoses=[diagnosis]) == "A diagnosis must quote the doctor."


def test_diagnosis_quoting_doctor_passes() -> None:
    diagnosis = {
        "name": "Tonsillitis",
        "certainty": "confirmed",
        "evidence": [ev(4, "This is tonsillitis")],
    }
    assert only(diagnoses=[diagnosis]) is None


def test_follow_up_must_quote_doctor() -> None:
    follow_up = {"instruction": "Rest", "timeframe": None, "evidence": [ev(2, "No cough")]}
    assert only(follow_ups=[follow_up]) == "A follow-up must quote the doctor."


def test_items_numbered_in_kind_order() -> None:
    checked = verify(extraction(medications=[med()], symptoms=[symptom()]), TRANSCRIPT)
    assert [(c.seq, c.kind) for c in checked] == [(1, "symptom"), (2, "medication")]
