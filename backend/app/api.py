"""HTTP endpoints (see docs/SPEC.md, API). Edits are allowed only while in_review."""

import shutil
import tempfile
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import db, jobs
from app.fhir.client import FhirRefused, FhirUnreachable, search
from app.fhir.mapper import Approval, ApprovedItem
from app.fhir.reader import read_encounter_records
from app.fhir.writer import write_approval
from app.pipeline.errors import StageError
from app.pipeline.schemas import Diagnosis, Finding, FollowUp, Medication, Symptom
from app.pipeline.transcribe import check_length, probe_seconds
from app.pipeline.verify import ItemData
from app.schemas_api import (
    ConsultationDetail,
    ConsultationSummary,
    FhirRecords,
    NoteIn,
    PatientOut,
)
from app.seed import PATIENT_ALLERGY, PATIENT_NO_HISTORY, PATIENT_ON_MEDICATION
from app.settings import get_settings

DEMO_PATIENTS = (PATIENT_ALLERGY, PATIENT_ON_MEDICATION, PATIENT_NO_HISTORY)
MAX_UPLOAD_BYTES = 50 * 1024 * 1024
SECTION_TITLES = {
    "subjective": "Subjective",
    "objective": "Objective",
    "assessment": "Assessment",
    "plan": "Plan",
}
ITEM_MODELS: dict[str, type[ItemData]] = {
    "symptom": Symptom,
    "finding": Finding,
    "diagnosis": Diagnosis,
    "medication": Medication,
    "follow_up": FollowUp,
}

router = APIRouter(prefix="/api")
DbSession = Annotated[Session, Depends(db.session)]


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def get_consultation(s: Session, consultation_id: int) -> db.Consultation:
    c = s.get(db.Consultation, consultation_id)
    if c is None:
        raise ApiError(404, "not_found", f"Consultation {consultation_id} does not exist.")
    return c


def require_review(c: db.Consultation) -> None:
    if c.status != "in_review":
        raise ApiError(409, "not_editable", f"This consultation is {c.status}; it can't be edited.")


def patient_name(resource: dict[str, object]) -> str:
    names = resource.get("name")
    if isinstance(names, list) and names:
        n = names[0]
        return " ".join([*n.get("given", []), n.get("family", "")]).strip()
    return str(resource["id"])


@router.get("/patients")
def list_patients() -> list[PatientOut]:
    try:
        resources = search("Patient", {"_id": ",".join(DEMO_PATIENTS)})
    except FhirUnreachable as exc:
        raise ApiError(503, "fhir_unreachable", str(exc)) from exc
    found = {str(r["id"]): r for r in resources}
    if missing := [p for p in DEMO_PATIENTS if p not in found]:
        raise ApiError(
            503,
            "not_seeded",
            f"Demo patients missing from FHIR ({', '.join(missing)}). Run the seed command.",
        )
    return [
        PatientOut(
            id=p,
            name=patient_name(found[p]),
            birth_date=str(found[p].get("birthDate") or "") or None,
            gender=str(found[p].get("gender") or "") or None,
        )
        for p in DEMO_PATIENTS
    ]


@router.get("/consultations")
def list_consultations(s: DbSession) -> list[ConsultationSummary]:
    rows = s.scalars(select(db.Consultation).order_by(db.Consultation.id.desc()))
    return [ConsultationSummary.model_validate(c, from_attributes=True) for c in rows]


@router.post("/consultations", status_code=202)
def create_consultation(
    s: DbSession,
    tasks: BackgroundTasks,
    patient: Annotated[str, Form()],
    audio: Annotated[UploadFile, File()],
    is_mock: Annotated[bool, Form()],
) -> ConsultationSummary:
    if not is_mock:
        raise ApiError(400, "not_mock", "Only mock consultations may be uploaded.")
    if patient not in DEMO_PATIENTS:
        raise ApiError(400, "unknown_patient", "Pick one of the demo patients.")
    audio_dir = get_settings().audio_dir
    audio_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=audio_dir, delete=False, suffix=".part") as tmp:
        shutil.copyfileobj(audio.file, tmp)
        tmp_path = Path(tmp.name)
    if tmp_path.stat().st_size > MAX_UPLOAD_BYTES:
        tmp_path.unlink()
        raise ApiError(413, "too_large", "The file is over 50 MB.")
    try:
        check_length(probe_seconds(tmp_path))
    except StageError as exc:
        tmp_path.unlink()
        raise ApiError(422, "bad_audio", exc.message) from exc

    c = db.Consultation(patient_fhir_id=patient, status="processing", audio_path="")
    s.add(c)
    s.flush()
    final = audio_dir / f"{c.id}.audio"
    tmp_path.replace(final)
    c.audio_path = str(final)
    s.commit()
    tasks.add_task(jobs.process_consultation, c.id)
    return ConsultationSummary.model_validate(c, from_attributes=True)


@router.get("/consultations/{consultation_id}")
def read_consultation(consultation_id: int, s: DbSession) -> ConsultationDetail:
    c = get_consultation(s, consultation_id)
    return ConsultationDetail.model_validate(
        {
            **{k: getattr(c, k) for k in ConsultationSummary.model_fields},
            "started_at": c.started_at,
            "fhir_encounter_id": c.fhir_encounter_id,
            "lines": c.lines,
            "items": c.items,
            "flags": c.flags,
            "note": c.note_sentences,
            "tool_calls": c.tool_calls,
        },
        from_attributes=True,
    )


@router.delete("/consultations/{consultation_id}/items/{item_id}")
def remove_item(consultation_id: int, item_id: int, s: DbSession) -> ConsultationDetail:
    c = get_consultation(s, consultation_id)
    require_review(c)
    item = next((i for i in c.items if i.id == item_id), None)
    if item is None or item.status == "rejected":
        raise ApiError(404, "not_found", f"Item {item_id} is not a verified item here.")
    item.status = "removed"
    c.note_sentences = [n for n in c.note_sentences if item_id not in n.item_ids]
    s.commit()
    return read_consultation(consultation_id, s)


@router.put("/consultations/{consultation_id}/note")
def save_note(consultation_id: int, body: NoteIn, s: DbSession) -> ConsultationDetail:
    c = get_consultation(s, consultation_id)
    require_review(c)
    usable = {i.id for i in c.items if i.status == "verified"}
    positions: dict[str, int] = {}
    sentences = []
    for sentence in body.sentences:
        text = sentence.text.strip()
        if not text:
            continue
        if bad := [i for i in sentence.item_ids if i not in usable]:
            raise ApiError(400, "bad_item", f"Sentence cites items that are not verified: {bad}.")
        pos = positions.get(sentence.section, 0)
        positions[sentence.section] = pos + 1
        sentences.append(
            db.NoteSentence(
                section=sentence.section, position=pos, text=text, item_ids=sentence.item_ids
            )
        )
    c.note_sentences = sentences
    s.commit()
    return read_consultation(consultation_id, s)


def note_text(c: db.Consultation) -> str:
    parts = []
    for section, title in SECTION_TITLES.items():
        rows = sorted(
            (n for n in c.note_sentences if n.section == section), key=lambda n: n.position
        )
        if rows:
            parts.append(f"{title}: " + " ".join(n.text for n in rows))
    return "\n".join(parts)


def approval_for(c: db.Consultation) -> Approval:
    items = [
        ApprovedItem(i.seq, ITEM_MODELS[i.kind].model_validate({**i.data, "evidence": i.evidence}))
        for i in c.items
        if i.status == "verified"
    ]
    return Approval(
        consultation_id=c.id,
        patient_id=c.patient_fhir_id,
        started_at=c.started_at or c.created_at,
        approved_at=db.utcnow(),
        items=items,
        note_text=note_text(c),
    )


@router.post("/consultations/{consultation_id}/approve")
def approve(consultation_id: int, s: DbSession) -> ConsultationDetail:
    c = get_consultation(s, consultation_id)
    if c.status not in ("in_review", "approving"):
        raise ApiError(409, "not_approvable", f"This consultation is {c.status}.")
    c.status = "approving"
    s.commit()
    try:
        encounter_id = write_approval(approval_for(c))
    except FhirUnreachable as exc:
        raise ApiError(
            503, "fhir_unreachable", f"{exc}. Nothing was lost: approve again when it is back."
        ) from exc
    except FhirRefused as exc:
        c.status = "in_review"
        s.commit()
        raise ApiError(502, "fhir_refused", f"The FHIR server refused the records: {exc}") from exc
    c.status = "approved"
    c.fhir_encounter_id = encounter_id
    s.commit()
    return read_consultation(consultation_id, s)


@router.get("/consultations/{consultation_id}/fhir")
def fhir_records(consultation_id: int, s: DbSession) -> FhirRecords:
    c = get_consultation(s, consultation_id)
    if c.status != "approved" or not c.fhir_encounter_id:
        raise ApiError(409, "not_approved", "Records exist only after approval.")
    try:
        resources = read_encounter_records(c.fhir_encounter_id)
    except FhirUnreachable as exc:
        raise ApiError(503, "fhir_unreachable", str(exc)) from exc
    return FhirRecords(encounter_id=c.fhir_encounter_id, resources=resources)
