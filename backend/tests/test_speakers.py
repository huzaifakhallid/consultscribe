import pytest

from app.pipeline.errors import StageError
from app.pipeline.schemas import Attribution
from app.pipeline.speakers import apply_runs
from app.pipeline.types import Line

LINES = [Line(i, 0, f"line {i}") for i in range(1, 5)]


def runs(*spans: tuple[int, int, str]) -> Attribution:
    return Attribution.model_validate(
        {"runs": [{"start_line": a, "end_line": b, "speaker": s} for a, b, s in spans]}
    )


def test_full_cover_labels_lines() -> None:
    labelled = apply_runs(LINES, runs((1, 1, "doctor"), (2, 3, "patient"), (4, 4, "doctor")))
    assert [ln.speaker for ln in labelled] == ["doctor", "patient", "patient", "doctor"]


def test_gap_rejected() -> None:
    with pytest.raises(StageError, match="expected a run starting at line 2"):
        apply_runs(LINES, runs((1, 1, "doctor"), (3, 4, "patient")))


def test_overlap_rejected() -> None:
    with pytest.raises(StageError):
        apply_runs(LINES, runs((1, 2, "doctor"), (2, 4, "patient")))


def test_short_cover_rejected() -> None:
    with pytest.raises(StageError, match="end at line 3 but there are 4"):
        apply_runs(LINES, runs((1, 3, "doctor")))


def test_backwards_run_rejected() -> None:
    with pytest.raises(StageError):
        apply_runs(LINES, runs((1, 0, "doctor")))
