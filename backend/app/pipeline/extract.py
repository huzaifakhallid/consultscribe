"""Stage 3: extract clinical items with quotes."""

from app.pipeline import groq_client, prompts
from app.pipeline.schemas import Extraction
from app.pipeline.types import Line

MAX_OUTPUT_TOKENS = 3_000


def extract(lines: list[Line]) -> Extraction:
    return groq_client.structured(
        Extraction,
        prompts.EXTRACT_SYSTEM,
        prompts.transcript_block(lines, with_speakers=True),
        MAX_OUTPUT_TOKENS,
    )
