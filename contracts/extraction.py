"""Frozen contract: LLM output schemas for ConsultScribe.

These classes are sent to Groq as strict JSON schemas. Strict mode needs every
property listed in `required` and `additionalProperties: false`, so:
  - optional values are `X | None` with NO default
  - every model forbids extra fields
Copy to backend/app/pipeline/schemas.py in M1. Change it here first, then in the app.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# Stage 2: attribute
class SpeakerRun(Strict):
    start_line: int
    end_line: int
    speaker: Literal["doctor", "patient"]


class Attribution(Strict):
    runs: list[SpeakerRun]


# Stage 3: extract
class Evidence(Strict):
    line: int
    quote: str  # copied exactly from that one line


class Symptom(Strict):
    name: str
    assertion: Literal["present", "absent"]
    duration: str | None
    severity: str | None
    evidence: list[Evidence]


class Finding(Strict):
    name: str
    value: str | None  # as spoken: "38.4", "120/80"
    unit: str | None
    evidence: list[Evidence]


class Diagnosis(Strict):
    name: str
    certainty: Literal["confirmed", "suspected"]
    evidence: list[Evidence]


class Medication(Strict):
    name: str
    status: Literal["prescribed", "current", "stopped"]
    dose: str | None
    route: str | None
    frequency: str | None
    duration: str | None
    evidence: list[Evidence]


class FollowUp(Strict):
    instruction: str
    timeframe: str | None
    evidence: list[Evidence]


class Extraction(Strict):
    symptoms: list[Symptom]
    findings: list[Finding]
    diagnoses: list[Diagnosis]
    medications: list[Medication]
    follow_ups: list[FollowUp]


# Stage 6: note
class NoteSentence(Strict):
    section: Literal["subjective", "objective", "assessment", "plan"]
    text: str
    item_ids: list[str]


class SoapNote(Strict):
    sentences: list[NoteSentence]
