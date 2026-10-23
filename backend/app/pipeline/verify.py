"""Stage 4: code-only checks. The first failing rule rejects the item."""

from dataclasses import dataclass
from typing import Literal

from app.pipeline.evidence import quote_in_line, ungrounded_numbers
from app.pipeline.schemas import Diagnosis, Extraction, Finding, FollowUp, Medication, Symptom
from app.pipeline.types import Line

Kind = Literal["symptom", "finding", "diagnosis", "medication", "follow_up"]
ItemData = Symptom | Finding | Diagnosis | Medication | FollowUp


@dataclass(frozen=True)
class CheckedItem:
    seq: int
    kind: Kind
    item: ItemData
    rejection: str | None

    @property
    def verified(self) -> bool:
        return self.rejection is None


def numeric_fields(item: ItemData) -> dict[str, str | None]:
    match item:
        case Symptom():
            return {"duration": item.duration}
        case Finding():
            return {"value": item.value}
        case Medication():
            return {"dose": item.dose, "frequency": item.frequency, "duration": item.duration}
        case FollowUp():
            return {"timeframe": item.timeframe}
        case Diagnosis():
            return {}


def needs_doctor(item: ItemData) -> bool:
    match item:
        case Diagnosis() | FollowUp():
            return True
        case Medication():
            return item.status == "prescribed"
        case _:
            return False


def check(item: ItemData, lines: dict[int, Line]) -> str | None:
    if not item.evidence:
        return "No evidence was given."
    for ev in item.evidence:
        if ev.line not in lines:
            return f"Line {ev.line} does not exist."
    for ev in item.evidence:
        if not quote_in_line(ev.quote, lines[ev.line].text):
            return f'The quote "{ev.quote}" is not in line {ev.line}.'
    quotes = [ev.quote for ev in item.evidence]
    for field, value in numeric_fields(item).items():
        if value:
            missing = ungrounded_numbers(value, quotes)
            if missing:
                return f"The number {missing[0]} in {field} is not in the quotes."
    if needs_doctor(item) and not any(lines[ev.line].speaker == "doctor" for ev in item.evidence):
        label = (
            "A prescribed medication"
            if isinstance(item, Medication)
            else ("A diagnosis" if isinstance(item, Diagnosis) else "A follow-up")
        )
        return f"{label} must quote the doctor."
    return None


def verify(extraction: Extraction, lines: list[Line]) -> list[CheckedItem]:
    by_no = {ln.line_no: ln for ln in lines}
    groups: list[
        tuple[
            Kind,
            list[Symptom] | list[Finding] | list[Diagnosis] | list[Medication] | list[FollowUp],
        ]
    ] = [
        ("symptom", extraction.symptoms),
        ("finding", extraction.findings),
        ("diagnosis", extraction.diagnoses),
        ("medication", extraction.medications),
        ("follow_up", extraction.follow_ups),
    ]
    checked: list[CheckedItem] = []
    for kind, items in groups:
        for item in items:
            checked.append(CheckedItem(len(checked) + 1, kind, item, check(item, by_no)))
    return checked
