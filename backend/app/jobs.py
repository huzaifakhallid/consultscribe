"""Background job: run the pipeline for one consultation and save each stage's result.

Stages themselves never touch the database. A failure stores the real error and
marks the consultation failed.
"""

import logging
import tempfile
from pathlib import Path

from sqlalchemy import update
from sqlalchemy.orm import Session

from app import db
from app.pipeline.agent import run_agent
from app.pipeline.errors import StageError
from app.pipeline.extract import extract
from app.pipeline.note import write_note
from app.pipeline.speakers import label_speakers
from app.pipeline.transcribe import transcribe
from app.pipeline.verify import verify

log = logging.getLogger(__name__)

RESTART_ERROR = "The server restarted while this consultation was processing. Upload it again."


def set_stage(s: Session, c: db.Consultation, stage: str) -> None:
    c.stage = stage
    s.commit()


def run(s: Session, c: db.Consultation) -> None:
    set_stage(s, c, "transcribe")
    with tempfile.TemporaryDirectory() as work:
        lines = transcribe(Path(c.audio_path), Path(work))

    set_stage(s, c, "label speakers")
    lines = label_speakers(lines)
    c.lines = [
        db.TranscriptLine(
            line_no=ln.line_no, speaker=ln.speaker, start_ms=ln.start_ms, text=ln.text
        )
        for ln in lines
    ]

    set_stage(s, c, "extract")
    extraction = extract(lines)

    set_stage(s, c, "verify")
    checked = verify(extraction, lines)
    items = {
        ch.seq: db.Item(
            seq=ch.seq,
            kind=ch.kind,
            status="verified" if ch.verified else "rejected",
            data=ch.item.model_dump(exclude={"evidence"}),
            evidence=[ev.model_dump() for ev in ch.item.evidence],
            rejection_reason=ch.rejection,
        )
        for ch in checked
    }
    c.items = list(items.values())
    s.flush()

    set_stage(s, c, "note")
    note = write_note(checked)
    c.note_sentences = [
        db.NoteSentence(
            section=n.section,
            position=n.position,
            text=n.text,
            item_ids=[items[q].id for q in n.item_seqs],
        )
        for n in note.sentences
    ]
    if note.dropped:
        log.info("consultation %s: %d note sentences failed the checks", c.id, note.dropped)

    set_stage(s, c, "agent")
    result = run_agent(c.patient_fhir_id, checked)
    c.flags = [
        db.Flag(
            item_id=items[f.item_seq].id,
            code=f.code,
            message=f.message,
            fhir_reference=f.fhir_reference,
        )
        for f in result.flags
    ]
    c.tool_calls = [
        db.ToolCall(position=t.position, tool=t.tool, arguments=t.arguments, result=t.result)
        for t in result.tool_calls
    ]
    c.status = "in_review"
    c.stage = None
    s.commit()


def process_consultation(consultation_id: int) -> None:
    with Session(db.engine()) as s:
        c = s.get_one(db.Consultation, consultation_id)
        c.started_at = db.utcnow()
        try:
            run(s, c)
        except Exception as exc:
            s.rollback()
            c = s.get_one(db.Consultation, consultation_id)
            c.status = "failed"
            c.error = exc.message if isinstance(exc, StageError) else f"{type(exc).__name__}: {exc}"
            s.commit()
            log.error(
                "consultation %s failed at %s: %s", consultation_id, c.stage, type(exc).__name__
            )


def fail_interrupted() -> None:
    with Session(db.engine()) as s:
        s.execute(
            update(db.Consultation)
            .where(db.Consultation.status == "processing")
            .values(status="failed", error=RESTART_ERROR)
        )
        s.commit()
