"""Stage 5: SOAP note sentences, each citing verified items.

Code drops any sentence that cites an unknown item, cites nothing, or contains a
number that is not in the items it cites.
"""

import json
from dataclasses import dataclass
from typing import Literal

from app.pipeline import groq_client, prompts
from app.pipeline.evidence import ungrounded_numbers
from app.pipeline.schemas import SoapNote
from app.pipeline.verify import CheckedItem

MAX_OUTPUT_TOKENS = 2_000
Section = Literal["subjective", "objective", "assessment", "plan"]


@dataclass(frozen=True)
class Sentence:
    section: Section
    position: int
    text: str
    item_seqs: list[int]


@dataclass(frozen=True)
class NoteResult:
    sentences: list[Sentence]
    dropped: int


def item_id(seq: int) -> str:
    return f"i{seq}"


def item_row(c: CheckedItem) -> str:
    fields = c.item.model_dump(exclude={"evidence"})
    return json.dumps({"id": item_id(c.seq), "kind": c.kind, **fields}, ensure_ascii=False)


def note_row(c: CheckedItem) -> str:
    """The item with its quotes, so the note keeps the wording that fields leave out."""
    return json.dumps(
        {"id": item_id(c.seq), "kind": c.kind, **c.item.model_dump(exclude={"evidence"})}
        | {"quotes": [ev.quote for ev in c.item.evidence]},
        ensure_ascii=False,
    )


def item_text(c: CheckedItem) -> str:
    values = [str(v) for v in c.item.model_dump(exclude={"evidence"}).values() if v]
    return " ".join(values + [ev.quote for ev in c.item.evidence])


def check_note(note: SoapNote, items: list[CheckedItem]) -> NoteResult:
    by_id = {item_id(c.seq): c for c in items}
    kept: list[Sentence] = []
    dropped = 0
    for s in note.sentences:
        cited = [by_id.get(i) for i in s.item_ids]
        known = [c for c in cited if c is not None]
        if not s.item_ids or len(known) != len(cited):
            dropped += 1
            continue
        if ungrounded_numbers(s.text, [item_text(c) for c in known]):
            dropped += 1
            continue
        position = sum(1 for k in kept if k.section == s.section)
        kept.append(Sentence(s.section, position, s.text, [c.seq for c in known]))
    return NoteResult(kept, dropped)


def write_note(items: list[CheckedItem]) -> NoteResult:
    verified = [c for c in items if c.verified]
    if not verified:
        return NoteResult([], 0)
    note = groq_client.structured(
        SoapNote,
        prompts.NOTE_SYSTEM,
        prompts.items_block([note_row(c) for c in verified]),
        MAX_OUTPUT_TOKENS,
    )
    return check_note(note, verified)
