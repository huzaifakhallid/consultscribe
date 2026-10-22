"""Stage 2: label each line doctor or patient."""

from dataclasses import replace

from app.pipeline import groq_client, prompts
from app.pipeline.errors import StageError
from app.pipeline.schemas import Attribution
from app.pipeline.types import Line

STAGE = "label speakers"
MAX_OUTPUT_TOKENS = 2_000


def apply_runs(lines: list[Line], attribution: Attribution) -> list[Line]:
    """Check every line is covered exactly once, in order, then label the lines."""
    speakers = []
    expected = 1
    for run in attribution.runs:
        if run.start_line != expected or run.end_line < run.start_line:
            raise StageError(
                STAGE,
                f"Speaker runs do not cover the lines in order: expected a run starting at "
                f"line {expected}, got {run.start_line}-{run.end_line}.",
            )
        speakers.extend([run.speaker] * (run.end_line - run.start_line + 1))
        expected = run.end_line + 1
    if expected != len(lines) + 1:
        raise StageError(
            STAGE, f"Speaker runs end at line {expected - 1} but there are {len(lines)} lines."
        )
    return [replace(ln, speaker=sp) for ln, sp in zip(lines, speakers, strict=True)]


def label_speakers(lines: list[Line]) -> list[Line]:
    attribution = groq_client.structured(
        Attribution,
        prompts.SPEAKERS_SYSTEM,
        prompts.transcript_block(lines, with_speakers=False),
        MAX_OUTPUT_TOKENS,
    )
    return apply_runs(lines, attribution)
