"""Record real Groq responses for the replay tests. Makes live calls; run by hand.

usage: uv run python -m tests.record_fixtures <name> <audio>
Saves tests/fixtures/<name>.json with the transcript lines, the speaker runs
and the extraction exactly as the model returned them. Use mock audio only.
"""

import json
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

from app.pipeline import groq_client, prompts
from app.pipeline.extract import MAX_OUTPUT_TOKENS as EXTRACT_TOKENS
from app.pipeline.schemas import Attribution, Extraction
from app.pipeline.speakers import MAX_OUTPUT_TOKENS as SPEAKER_TOKENS
from app.pipeline.speakers import apply_runs
from app.pipeline.transcribe import transcribe

name, audio = sys.argv[1], Path(sys.argv[2])
with tempfile.TemporaryDirectory() as work:
    lines = transcribe(audio, Path(work))
runs = groq_client.structured(
    Attribution,
    prompts.SPEAKERS_SYSTEM,
    prompts.transcript_block(lines, with_speakers=False),
    SPEAKER_TOKENS,
)
labelled = apply_runs(lines, runs)
extraction = groq_client.structured(
    Extraction,
    prompts.EXTRACT_SYSTEM,
    prompts.transcript_block(labelled, with_speakers=True),
    EXTRACT_TOKENS,
)
fixture = {
    "prompts": [prompts.SPEAKERS_VERSION, prompts.EXTRACT_VERSION],
    "lines": [asdict(ln) for ln in lines],
    "attribution": runs.model_dump(),
    "extraction": extraction.model_dump(),
}
out = Path(__file__).parent / "fixtures" / f"{name}.json"
out.write_text(json.dumps(fixture, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"saved {out}")
