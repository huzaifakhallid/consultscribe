"""SQLite tables (see docs/SPEC.md, Data)."""

from collections.abc import Iterator
from datetime import UTC, datetime
from functools import lru_cache

from sqlalchemy import JSON, ForeignKey, String, create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

from app.settings import get_settings

type JsonValue = dict[str, object] | list[object]


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    type_annotation_map = {JsonValue: JSON}


class Consultation(Base):
    __tablename__ = "consultations"
    id: Mapped[int] = mapped_column(primary_key=True)
    patient_fhir_id: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(16))
    stage: Mapped[str | None]
    error: Mapped[str | None]
    audio_path: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    started_at: Mapped[datetime | None]
    fhir_encounter_id: Mapped[str | None]

    lines: Mapped[list["TranscriptLine"]] = relationship(
        order_by="TranscriptLine.line_no", cascade="all, delete-orphan"
    )
    items: Mapped[list["Item"]] = relationship(order_by="Item.seq", cascade="all, delete-orphan")
    flags: Mapped[list["Flag"]] = relationship(order_by="Flag.id", cascade="all, delete-orphan")
    note_sentences: Mapped[list["NoteSentence"]] = relationship(
        order_by="NoteSentence.id", cascade="all, delete-orphan"
    )
    tool_calls: Mapped[list["ToolCall"]] = relationship(
        order_by="ToolCall.position", cascade="all, delete-orphan"
    )


class TranscriptLine(Base):
    __tablename__ = "lines"
    consultation_id: Mapped[int] = mapped_column(ForeignKey("consultations.id"), primary_key=True)
    line_no: Mapped[int] = mapped_column(primary_key=True)
    speaker: Mapped[str]
    start_ms: Mapped[int]
    text: Mapped[str]


class Item(Base):
    __tablename__ = "items"
    id: Mapped[int] = mapped_column(primary_key=True)
    consultation_id: Mapped[int] = mapped_column(ForeignKey("consultations.id"), index=True)
    seq: Mapped[int]
    kind: Mapped[str]
    status: Mapped[str]
    data: Mapped[JsonValue]
    evidence: Mapped[JsonValue]
    rejection_reason: Mapped[str | None]


class Flag(Base):
    __tablename__ = "flags"
    id: Mapped[int] = mapped_column(primary_key=True)
    consultation_id: Mapped[int] = mapped_column(ForeignKey("consultations.id"), index=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"))
    code: Mapped[str]
    message: Mapped[str]
    fhir_reference: Mapped[str | None]


class NoteSentence(Base):
    __tablename__ = "note_sentences"
    id: Mapped[int] = mapped_column(primary_key=True)
    consultation_id: Mapped[int] = mapped_column(ForeignKey("consultations.id"), index=True)
    section: Mapped[str]
    position: Mapped[int]
    text: Mapped[str]
    item_ids: Mapped[JsonValue]


class ToolCall(Base):
    __tablename__ = "tool_calls"
    consultation_id: Mapped[int] = mapped_column(ForeignKey("consultations.id"), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True)
    tool: Mapped[str]
    arguments: Mapped[str]
    result: Mapped[str]


@lru_cache
def engine() -> Engine:
    path = get_settings().database_path
    path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False})


def init_db() -> None:
    Base.metadata.create_all(engine())


def session() -> Iterator[Session]:
    with Session(engine()) as s:
        yield s
