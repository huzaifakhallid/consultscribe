"""Create the demo Practitioner and three synthetic Patients with fixed ids.

HAPI keeps data in memory, so run this after every HAPI restart:
    uv run python -m app.seed
"""

from app.fhir.client import PRACTITIONER_ID, Json, request

PATIENT_ALLERGY = "demo-patient-1"
PATIENT_ON_MEDICATION = "demo-patient-2"
PATIENT_NO_HISTORY = "demo-patient-3"


def patient(pid: str, family: str, given: str, gender: str, birth: str) -> Json:
    return {
        "resourceType": "Patient",
        "id": pid,
        "name": [{"family": family, "given": [given]}],
        "gender": gender,
        "birthDate": birth,
        "meta": {"tag": [{"code": "synthetic", "display": "Synthetic demo patient"}]},
    }


RESOURCES: list[Json] = [
    {
        "resourceType": "Practitioner",
        "id": PRACTITIONER_ID,
        "name": [{"family": "Rivera", "given": ["Sam"], "prefix": ["Dr"]}],
    },
    patient(PATIENT_ALLERGY, "Malik", "Ayesha", "female", "1988-04-12"),
    patient(PATIENT_ON_MEDICATION, "Farooq", "Omar", "male", "1961-09-03"),
    patient(PATIENT_NO_HISTORY, "Hoffmann", "Lena", "female", "1995-01-27"),
    {
        "resourceType": "AllergyIntolerance",
        "id": "demo-allergy-1",
        "clinicalStatus": {
            "coding": [
                {
                    "system": "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical",
                    "code": "active",
                }
            ]
        },
        "category": ["medication"],
        "criticality": "high",
        "code": {"text": "Penicillin"},
        "patient": {"reference": f"Patient/{PATIENT_ALLERGY}"},
        "reaction": [{"manifestation": [{"text": "Hives and facial swelling"}]}],
    },
    {
        "resourceType": "Condition",
        "id": "demo-condition-2",
        "clinicalStatus": {
            "coding": [
                {
                    "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                    "code": "active",
                }
            ]
        },
        "code": {"text": "Type 2 diabetes"},
        "subject": {"reference": f"Patient/{PATIENT_ON_MEDICATION}"},
    },
    {
        "resourceType": "MedicationStatement",
        "id": "demo-medication-2",
        "status": "active",
        "medicationCodeableConcept": {"text": "Metformin"},
        "subject": {"reference": f"Patient/{PATIENT_ON_MEDICATION}"},
        "dosage": [{"text": "500 mg twice a day"}],
    },
]


def main() -> None:
    for resource in RESOURCES:
        request("PUT", f"{resource['resourceType']}/{resource['id']}", json=resource)
        print(f"seeded {resource['resourceType']}/{resource['id']}")


if __name__ == "__main__":
    main()
