from dataclasses import dataclass
from typing import Literal

Speaker = Literal["doctor", "patient"]


@dataclass(frozen=True)
class Segment:
    start: float
    text: str


@dataclass(frozen=True)
class Line:
    line_no: int
    start_ms: int
    text: str
    speaker: Speaker | None = None
