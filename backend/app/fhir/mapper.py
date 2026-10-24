"""Turn an approved consultation into one FHIR R4 transaction bundle.

Pure function, no I/O. Denied symptoms, current or stopped medications and
follow-ups are not mapped: they stay in the note only. Codes and units are
added only for temperature, heart rate and blood pressure.
"""

import base64
import re
import uuid
from dataclasses import dataclass
from datetime import datetime

from app.fhir.client import ID_SYSTEM, PRACTITIONER_ID, Json
from app.pipeline.schemas import Diagnosis, Finding, Medication, Symptom
from app.pipeline.verify import ItemData

LOINC = "http://loinc.org"
UCUM = "http://unitsofmeasure.org"
NAMESPACE = uuid.UUID("6f1c2a52-2f7e-4a39-9d2e-6c1f1f3c7a10")


@dataclass(frozen=True)
class ApprovedItem:
    seq: int
    item: ItemData


@dataclass(frozen=True)
class Approval:
    consultation_id: int
    patient_id: str
    started_at: datetime
    approved_at: datetime
    items: list[ApprovedItem]
    note_text: str


def full_url(identifier: str) -> str:
    return f"urn:uuid:{uuid.uuid5(NAMESPACE, identifier)}"


def entry(resource: Json, identifier: str) -> Json:
    resource["identifier"] = [{"system": ID_SYSTEM, "value": identifier}]
    rtype = resource["resourceType"]
    return {
        "fullUrl": full_url(identifier),
        "resource": resource,
        "request": {
            "method": "POST",
            "url": rtype,
            "ifNoneExist": f"identifier={ID_SYSTEM}|{identifier}",
        },
    }


def coded(system: str, code: str) -> Json:
    return {"coding": [{"system": system, "code": code}]}


def condition(a: Approval, encounter: str, name: str, category: Json, verification: str) -> Json:
    return {
        "resourceType": "Condition",
        "clinicalStatus": coded(
            "http://terminology.hl7.org/CodeSystem/condition-clinical", "active"
        ),
        "verificationStatus": coded(
            "http://terminology.hl7.org/CodeSystem/condition-ver-status", verification
        ),
        "category": [category],
        "code": {"text": name},
        "subject": {"reference": f"Patient/{a.patient_id}"},
        "encounter": {"reference": encounter},
        "recordedDate": a.approved_at.isoformat(),
        "recorder": {"reference": f"Practitioner/{PRACTITIONER_ID}"},
    }


def number(text: str | None) -> float | None:
    if text and re.fullmatch(r"\d+(\.\d+)?", text.strip()):
        return float(text)
    return None


def quantity(value: float, unit: str, code: str) -> Json:
    return {"value": value, "unit": unit, "system": UCUM, "code": code}


def vital(name: str, loinc: str, display: str) -> Json:
    return {"coding": [{"system": LOINC, "code": loinc, "display": display}], "text": name}


def observation_value(f: Finding) -> tuple[Json, Json] | None:
    """LOINC code and value for the three vitals we support, or None for plain text."""
    name = f.name.casefold()
    unit = (f.unit or "").casefold()
    value = number(f.value)
    if (
        "temperature" in name
        and value is not None
        and unit in ("", "c", "°c", "degrees", "celsius", "degrees celsius")
    ):
        if 30 <= value <= 45:
            return vital(f.name, "8310-5", "Body temperature"), {
                "valueQuantity": quantity(value, "°C", "Cel")
            }
    if ("heart rate" in name or "pulse" in name) and value is not None:
        return vital(f.name, "8867-4", "Heart rate"), {
            "valueQuantity": quantity(value, "beats/minute", "/min")
        }
    bp = re.fullmatch(r"\s*(\d+)\s*/\s*(\d+)\s*", f.value or "")
    if "blood pressure" in name and bp:

        def part(code: str, display: str, v: str) -> Json:
            return {
                "code": {"coding": [{"system": LOINC, "code": code, "display": display}]},
                "valueQuantity": quantity(float(v), "mmHg", "mm[Hg]"),
            }

        return vital(f.name, "85354-9", "Blood pressure panel"), {
            "component": [
                part("8480-6", "Systolic blood pressure", bp.group(1)),
                part("8462-4", "Diastolic blood pressure", bp.group(2)),
            ]
        }
    return None


def observation(a: Approval, encounter: str, f: Finding) -> Json:
    resource: Json = {
        "resourceType": "Observation",
        "status": "final",
        "subject": {"reference": f"Patient/{a.patient_id}"},
        "encounter": {"reference": encounter},
        "effectiveDateTime": a.started_at.isoformat(),
        "performer": [{"reference": f"Practitioner/{PRACTITIONER_ID}"}],
    }
    coded_value = observation_value(f)
    if coded_value:
        code, value = coded_value
        resource["category"] = [
            coded("http://terminology.hl7.org/CodeSystem/observation-category", "vital-signs")
        ]
        resource["code"] = code
        resource.update(value)
    else:
        resource["code"] = {"text": f.name}
        spoken = " ".join(p for p in (f.value, f.unit) if p)
        if spoken:
            resource["valueString"] = spoken
    return resource


def medication_request(a: Approval, encounter: str, m: Medication) -> Json:
    resource: Json = {
        "resourceType": "MedicationRequest",
        "status": "active",
        "intent": "plan",
        "medicationCodeableConcept": {"text": m.name},
        "subject": {"reference": f"Patient/{a.patient_id}"},
        "encounter": {"reference": encounter},
        "authoredOn": a.approved_at.isoformat(),
        "requester": {"reference": f"Practitioner/{PRACTITIONER_ID}"},
    }
    dosage = " ".join(p for p in (m.dose, m.route, m.frequency, m.duration) if p)
    if dosage:
        resource["dosageInstruction"] = [{"text": dosage}]
    return resource


def document(a: Approval, encounter: str) -> Json:
    data = base64.b64encode(a.note_text.encode("utf-8")).decode("ascii")
    return {
        "resourceType": "DocumentReference",
        "status": "current",
        "docStatus": "final",
        "type": {"coding": [{"system": LOINC, "code": "11506-3", "display": "Progress note"}]},
        "subject": {"reference": f"Patient/{a.patient_id}"},
        "date": a.approved_at.isoformat(),
        "author": [{"reference": f"Practitioner/{PRACTITIONER_ID}"}],
        "content": [
            {
                "attachment": {
                    "contentType": "text/plain; charset=utf-8",
                    "data": data,
                    "title": "SOAP note",
                }
            }
        ],
        "context": {"encounter": [{"reference": encounter}]},
    }


def item_resource(a: Approval, encounter: str, item: ItemData) -> Json | None:
    match item:
        case Symptom(assertion="present"):
            return condition(a, encounter, item.name, {"text": "Symptom"}, "unconfirmed")
        case Diagnosis():
            category = coded(
                "http://terminology.hl7.org/CodeSystem/condition-category", "encounter-diagnosis"
            )
            status = "confirmed" if item.certainty == "confirmed" else "provisional"
            return condition(a, encounter, item.name, category, status)
        case Finding():
            return observation(a, encounter, item)
        case Medication(status="prescribed"):
            return medication_request(a, encounter, item)
        case _:
            return None


def build_bundle(a: Approval) -> Json:
    base = f"consultation-{a.consultation_id}"
    encounter_url = full_url(base)
    encounter: Json = {
        "resourceType": "Encounter",
        "status": "finished",
        "class": {
            "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
            "code": "AMB",
            "display": "ambulatory",
        },
        "subject": {"reference": f"Patient/{a.patient_id}"},
        "participant": [{"individual": {"reference": f"Practitioner/{PRACTITIONER_ID}"}}],
        "period": {"start": a.started_at.isoformat()},
    }
    entries = [entry(encounter, base)]
    for approved in a.items:
        resource = item_resource(a, encounter_url, approved.item)
        if resource:
            entries.append(entry(resource, f"{base}-item-{approved.seq}"))
    entries.append(entry(document(a, encounter_url), f"{base}-note"))
    return {"resourceType": "Bundle", "type": "transaction", "entry": entries}
