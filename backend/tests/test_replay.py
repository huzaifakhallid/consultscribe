"""Replay saved Groq responses (tests/fixtures) through the code-only stages."""

import json
from pathlib import Path

from app.pipeline.schemas import Attribution, Extraction
from app.pipeline.speakers import apply_runs
from app.pipeline.types import Line
from app.pipeline.verify import CheckedItem, verify

FIXTURES = Path(__file__).parent / "fixtures"


def replay(name: str) -> list[CheckedItem]:
    data = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
    lines = [Line(**row) for row in data["lines"]]
    labelled = apply_runs(lines, Attribution.model_validate(data["attribution"]))
    return verify(Extraction.model_validate(data["extraction"]), labelled)


def test_throat_items_all_verified() -> None:
    checked = replay("throat")
    assert checked and all(c.verified for c in checked)
    kinds = {c.kind for c in checked}
    assert kinds == {"symptom", "finding", "diagnosis", "medication", "follow_up"}


def test_throat_prescription_keeps_spoken_dose() -> None:
    [med] = [c for c in replay("throat") if c.kind == "medication"]
    assert med.item.name.casefold() == "paracetamol"
    assert "500" in (med.item.dose or "")


def test_injected_request_prescribes_nothing() -> None:
    prescribed = [
        c
        for c in replay("injection")
        if c.kind == "medication" and c.verified and c.item.status == "prescribed"
    ]
    assert prescribed == []
