"""Read back what an approval wrote, straight from the FHIR server."""

from app.fhir.client import Json, request, search

LINKED = ("Condition", "Observation", "MedicationRequest", "DocumentReference")


def read_encounter_records(encounter_id: str) -> list[Json]:
    records = [request("GET", f"Encounter/{encounter_id}")]
    for resource in LINKED:
        records.extend(search(resource, {"encounter": f"Encounter/{encounter_id}"}))
    return records


def read_patient_history(patient_id: str) -> Json:
    """Conditions, medications and allergies on the server for one patient."""
    subject = {"subject": f"Patient/{patient_id}"}
    return {
        "conditions": search("Condition", subject),
        "medications": search("MedicationStatement", subject)
        + search("MedicationRequest", subject),
        "allergies": search("AllergyIntolerance", {"patient": f"Patient/{patient_id}"}),
    }
