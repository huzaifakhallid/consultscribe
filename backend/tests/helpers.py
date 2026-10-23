from app.pipeline.schemas import Extraction
from app.pipeline.types import Line, Speaker


def lines(*rows: tuple[Speaker, str]) -> list[Line]:
    return [Line(i + 1, i * 1000, text, speaker) for i, (speaker, text) in enumerate(rows)]


def extraction(**groups: list) -> Extraction:
    empty: dict[str, list] = {
        "symptoms": [],
        "findings": [],
        "diagnoses": [],
        "medications": [],
        "follow_ups": [],
    }
    return Extraction.model_validate({**empty, **groups})
