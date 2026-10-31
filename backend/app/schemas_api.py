"""Response and request bodies for the API. The frontend generates its types from these."""

from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel

# SQLite drops the timezone; every stored time is UTC.
UtcDatetime = Annotated[
    datetime, AfterValidator(lambda d: d if d.tzinfo else d.replace(tzinfo=UTC))
]

Status = Literal["processing", "failed", "in_review", "approving", "approved"]
Kind = Literal["symptom", "finding", "diagnosis", "medication", "follow_up"]
ItemStatus = Literal["verified", "rejected", "removed"]
Section = Literal["subjective", "objective", "assessment", "plan"]


class PatientOut(BaseModel):
    id: str
    name: str
    birth_date: str | None
    gender: str | None


class ConsultationSummary(BaseModel):
    id: int
    patient_fhir_id: str
    status: Status
    stage: str | None
    error: str | None
    created_at: UtcDatetime


class LineOut(BaseModel):
    line_no: int
    speaker: Literal["doctor", "patient"]
    start_ms: int
    text: str


class EvidenceOut(BaseModel):
    line: int
    quote: str


class ItemOut(BaseModel):
    id: int
    seq: int
    kind: Kind
    status: ItemStatus
    data: dict[str, str | None]
    evidence: list[EvidenceOut]
    rejection_reason: str | None


class FlagOut(BaseModel):
    id: int
    item_id: int
    code: str
    message: str
    fhir_reference: str | None


class SentenceOut(BaseModel):
    id: int
    section: Section
    position: int
    text: str
    item_ids: list[int]


class ToolCallOut(BaseModel):
    position: int
    tool: str
    arguments: str
    result: str


class ConsultationDetail(ConsultationSummary):
    started_at: UtcDatetime | None
    fhir_encounter_id: str | None
    lines: list[LineOut]
    items: list[ItemOut]
    flags: list[FlagOut]
    note: list[SentenceOut]
    tool_calls: list[ToolCallOut]


class SentenceIn(BaseModel):
    section: Section
    text: str
    item_ids: list[int]


class NoteIn(BaseModel):
    sentences: list[SentenceIn]


class FhirRecords(BaseModel):
    encounter_id: str
    resources: list[dict[str, object]]


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorOut(BaseModel):
    error: ErrorBody
