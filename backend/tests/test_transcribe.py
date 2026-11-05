from pathlib import Path

import pytest

from app.pipeline.errors import StageError
from app.pipeline.transcribe import check_length, probe_seconds, split_sentences
from app.pipeline.types import Segment


def test_splits_sentences_and_keeps_segment_start() -> None:
    lines = split_sentences(
        [Segment(0.0, " Hello there. How are you?"), Segment(2.5, " Not great, my throat")]
        + [Segment(4.0, " hurts.")]
    )
    assert [(ln.line_no, ln.start_ms, ln.text) for ln in lines] == [
        (1, 0, "Hello there."),
        (2, 0, "How are you?"),
        (3, 2500, "Not great, my throat hurts."),
    ]


def test_trailing_text_without_full_stop_is_kept() -> None:
    lines = split_sentences([Segment(1.0, "okay so")])
    assert [ln.text for ln in lines] == ["okay so"]


def test_six_minutes_is_allowed() -> None:
    check_length(360)


def test_over_six_minutes_is_refused() -> None:
    with pytest.raises(StageError, match="6:01 long"):
        check_length(361)


def test_unreadable_audio_error_hides_the_server_path(tmp_path: Path) -> None:
    audio = tmp_path / "upload.part"
    audio.write_bytes(b"hello")
    with pytest.raises(StageError) as caught:
        probe_seconds(audio)
    assert "Invalid data" in caught.value.message
    assert str(tmp_path) not in caught.value.message
