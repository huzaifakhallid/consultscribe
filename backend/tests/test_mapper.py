from datetime import UTC, datetime

from app.fhir.mapper import Approval, ApprovedItem, build_bundle
from app.pipeline.schemas import Diagnosis, Finding, FollowUp, Medication, Symptom

T = datetime(2026, 10, 24, 10, 0, tzinfo=UTC)


def approval(*items: object) -> Approval:
    return Approval(
        consultation_id=42,
        patient_id="demo-patient-1",
        started_at=T,
        approved_at=T,
        items=[ApprovedItem(i + 1, item) for i, item in enumerate(items)],  # type: ignore[arg-type]
        note_text="S: Sore throat.",
    )


def resources(a: Approval) -> list[dict]:
    return [e["resource"] for e in build_bundle(a)["entry"]]


def symptom(name: str, assertion: str) -> Symptom:
    return Symptom.model_validate(
        {"name": name, "assertion": assertion, "duration": None, "severity": None, "evidence": []}
    )


def finding(name: str, value: str | None, unit: str | None = None) -> Finding:
    return Finding(name=name, value=value, unit=unit, evidence=[])


def med(status: str) -> Medication:
    return Medication.model_validate(
        {
            "name": "Paracetamol",
            "status": status,
            "dose": "500 mg",
            "route": None,
            "frequency": "every 6 hours",
            "duration": None,
            "evidence": [],
        }
    )


def test_encounter_first_and_note_last() -> None:
    types = [r["resourceType"] for r in resources(approval(symptom("Fever", "present")))]
    assert types == ["Encounter", "Condition", "DocumentReference"]


def test_every_entry_is_conditional_on_its_identifier() -> None:
    bundle = build_bundle(approval(symptom("Fever", "present")))
    for e in bundle["entry"]:
        value = e["resource"]["identifier"][0]["value"]
        assert e["request"]["ifNoneExist"].endswith(f"|{value}")
    values = [e["resource"]["identifier"][0]["value"] for e in bundle["entry"]]
    assert values == ["consultation-42", "consultation-42-item-1", "consultation-42-note"]


def test_bundle_is_stable_across_runs() -> None:
    a = approval(symptom("Fever", "present"))
    assert build_bundle(a) == build_bundle(a)


def test_denied_symptom_current_med_and_follow_up_stay_in_note() -> None:
    follow_up = FollowUp(instruction="Return", timeframe="1 week", evidence=[])
    types = [
        r["resourceType"]
        for r in resources(
            approval(symptom("Cough", "absent"), med("current"), med("stopped"), follow_up)
        )
    ]
    assert types == ["Encounter", "DocumentReference"]


def test_present_symptom_is_unconfirmed_condition() -> None:
    [_, c, _] = resources(approval(symptom("Fever", "present")))
    assert c["category"] == [{"text": "Symptom"}]
    assert c["verificationStatus"]["coding"][0]["code"] == "unconfirmed"


def test_suspected_diagnosis_is_provisional() -> None:
    d = Diagnosis(name="Hypothyroidism", certainty="suspected", evidence=[])
    [_, c, _] = resources(approval(d))
    assert c["verificationStatus"]["coding"][0]["code"] == "provisional"
    assert c["category"][0]["coding"][0]["code"] == "encounter-diagnosis"


def test_prescription_is_plan_with_dosage_text() -> None:
    [_, m, _] = resources(approval(med("prescribed")))
    assert m["intent"] == "plan"
    assert m["dosageInstruction"] == [{"text": "500 mg every 6 hours"}]


def test_temperature_gets_loinc_and_celsius() -> None:
    [_, o, _] = resources(approval(finding("Temperature", "38.4")))
    assert o["code"]["coding"][0]["code"] == "8310-5"
    assert o["valueQuantity"] == {
        "value": 38.4,
        "unit": "°C",
        "system": "http://unitsofmeasure.org",
        "code": "Cel",
    }


def test_fahrenheit_temperature_is_not_given_a_unit() -> None:
    [_, o, _] = resources(approval(finding("Temperature", "101", "F")))
    assert o["code"] == {"text": "Temperature"}
    assert o["valueString"] == "101 F"


def test_heart_rate_coded() -> None:
    [_, o, _] = resources(approval(finding("Heart rate", "58")))
    assert o["code"]["coding"][0]["code"] == "8867-4"
    assert o["valueQuantity"]["code"] == "/min"


def test_blood_pressure_has_components() -> None:
    [_, o, _] = resources(approval(finding("Blood pressure", "128/84")))
    assert o["code"]["coding"][0]["code"] == "85354-9"
    assert [c["valueQuantity"]["value"] for c in o["component"]] == [128.0, 84.0]


def test_other_finding_is_text_only() -> None:
    [_, o, _] = resources(approval(finding("Tonsils", "red and swollen")))
    assert o["code"] == {"text": "Tonsils"}
    assert "category" not in o
    assert o["valueString"] == "red and swollen"
