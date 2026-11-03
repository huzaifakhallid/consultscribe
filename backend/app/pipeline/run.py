"""Command line: run stages 1 to 4 on one file and print the result.

usage: uv run python -m app.pipeline.run clip.m4a
"""

import logging
import sys
import tempfile
from pathlib import Path

from app.pipeline.extract import extract
from app.pipeline.speakers import label_speakers
from app.pipeline.transcribe import transcribe
from app.pipeline.verify import CheckedItem, verify


def describe(c: CheckedItem) -> str:
    fields = c.item.model_dump(exclude={"evidence"})
    name = fields.pop("name", None) or fields.pop("instruction")
    extra = ", ".join(f"{k}={v}" for k, v in fields.items() if v is not None)
    return f"#{c.seq} {c.kind}: {name}" + (f" ({extra})" if extra else "")


def main(audio: Path) -> None:
    with tempfile.TemporaryDirectory() as work:
        lines = transcribe(audio, Path(work))
    lines = label_speakers(lines)
    checked = verify(extract(lines), lines)

    print("TRANSCRIPT")
    for ln in lines:
        print(f"  L{ln.line_no} [{ln.speaker}] {ln.text}")
    print("\nVERIFIED ITEMS")
    for c in (c for c in checked if c.verified):
        print(f"  {describe(c)}")
        for ev in c.item.evidence:
            print(f'      L{ev.line}: "{ev.quote}"')
    print("\nREJECTED ITEMS")
    for c in (c for c in checked if not c.verified):
        print(f"  {describe(c)}\n      reason: {c.rejection}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    main(Path(sys.argv[1]))
