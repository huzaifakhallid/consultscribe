from types import SimpleNamespace

from app.pipeline.agent import AgentContext, raise_flag, summarise_history


def call(
    ctx: AgentContext, item_id: str, code: str, ref: str | None = None, message: str = "Check this."
) -> str:
    runtime = SimpleNamespace(context=ctx)
    return raise_flag.func(item_id, code, message, ref, runtime=runtime)  # type: ignore[union-attr]


def ctx() -> AgentContext:
    return AgentContext(
        patient_id="demo-patient-1",
        item_seqs={1, 2},
        history_refs={"AllergyIntolerance/demo-allergy-1"},
    )


def test_allergy_flag_with_returned_reference_is_raised() -> None:
    c = ctx()
    assert call(c, "i2", "allergy_conflict", "AllergyIntolerance/demo-allergy-1") == "Flag raised."
    assert [(f.item_seq, f.code, f.fhir_reference) for f in c.flags] == [
        (2, "allergy_conflict", "AllergyIntolerance/demo-allergy-1")
    ]
    assert c.tool_calls[0].tool == "raise_flag"


def test_reference_not_returned_by_history_is_refused() -> None:
    c = ctx()
    result = call(c, "i2", "allergy_conflict", "AllergyIntolerance/made-up")
    assert result.startswith("Refused")
    assert c.flags == []


def test_unknown_item_is_refused() -> None:
    assert call(ctx(), "i9", "missing_dose").startswith("Refused")


def test_malformed_item_id_is_refused() -> None:
    assert call(ctx(), "item-1", "missing_dose").startswith("Refused")


def test_unknown_code_is_refused() -> None:
    assert call(ctx(), "i1", "drug_interaction").startswith("Refused")


def test_reference_dropped_for_codes_that_do_not_need_one() -> None:
    c = ctx()
    call(c, "i1", "missing_dose", "AllergyIntolerance/demo-allergy-1")
    assert c.flags[0].fhir_reference is None


def test_duplicate_flag_is_refused() -> None:
    c = ctx()
    call(c, "i1", "missing_dose")
    assert call(c, "i1", "missing_dose").startswith("Refused")


def test_empty_message_is_refused() -> None:
    assert call(ctx(), "i1", "missing_dose", message=" ").startswith("Refused")


def test_history_summary_has_references_and_doses() -> None:
    rows = summarise_history(
        {
            "conditions": [],
            "medications": [
                {
                    "resourceType": "MedicationStatement",
                    "id": "m1",
                    "medicationCodeableConcept": {"text": "Metformin"},
                    "dosage": [{"text": "500 mg twice a day"}],
                }
            ],
            "allergies": [
                {"resourceType": "AllergyIntolerance", "id": "a1", "code": {"text": "Penicillin"}}
            ],
        }
    )
    assert rows == [
        {
            "reference": "MedicationStatement/m1",
            "kind": "medications",
            "text": "Metformin",
            "dose": "500 mg twice a day",
        },
        {"reference": "AllergyIntolerance/a1", "kind": "allergies", "text": "Penicillin"},
    ]
