"""Stage 1: audio file to numbered sentences."""

import re
import subprocess
from pathlib import Path

from app.pipeline import groq_client
from app.pipeline.errors import StageError
from app.pipeline.types import Line, Segment

STAGE = "transcribe"
MAX_SECONDS = 6 * 60
_SENTENCE_END = re.compile(r"(?<=[.?!])\s+")


def probe_seconds(audio: Path) -> float:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        reason = result.stderr.strip().replace(f"{audio}: ", "")
        raise StageError(STAGE, f"Could not read the audio file: {reason}")
    return float(result.stdout.strip())


def check_length(seconds: float) -> None:
    if seconds > MAX_SECONDS:
        m, s = divmod(round(seconds), 60)
        raise StageError(STAGE, f"The recording is {m}:{s:02d} long. The limit is 6 minutes.")


def to_flac(audio: Path, flac: Path) -> None:
    result = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            audio,
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "flac",
            flac,
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise StageError(STAGE, f"Could not convert the audio: {result.stderr.strip()}")


def split_sentences(segments: list[Segment]) -> list[Line]:
    lines: list[Line] = []
    buffer: list[str] = []
    start = 0.0

    def flush() -> None:
        if buffer:
            text = " ".join(buffer)
            lines.append(Line(line_no=len(lines) + 1, start_ms=round(start * 1000), text=text))
            buffer.clear()

    for seg in segments:
        for part in _SENTENCE_END.split(seg.text.strip()):
            if not part:
                continue
            if not buffer:
                start = seg.start
            buffer.append(part)
            if part[-1] in ".?!":
                flush()
    flush()
    return lines


def transcribe(audio: Path, work_dir: Path) -> list[Line]:
    check_length(probe_seconds(audio))
    flac = work_dir / "audio.flac"
    to_flac(audio, flac)
    result = groq_client.transcribe(flac).to_dict()
    segments = [Segment(start=s["start"], text=s["text"]) for s in result["segments"]]
    lines = split_sentences(segments)
    if not lines:
        raise StageError(STAGE, "No speech was found in the recording.")
    return lines
