"""The only module that talks to Groq.

One rate limiter for the whole process keeps us inside 10 requests and
8,000 tokens a minute by waiting before a call. SDK retries are off: a 429
or any other error goes straight back to the caller.
"""

import logging
import threading
import time
from collections import deque
from collections.abc import Callable
from pathlib import Path

from groq import Groq
from groq.types.audio import Transcription
from langchain.agents.middleware import AgentMiddleware, AgentState, before_model
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.runtime import Runtime
from pydantic import BaseModel

from app.settings import get_settings

log = logging.getLogger(__name__)

MAX_REQUESTS_PER_MINUTE = 10
MAX_TOKENS_PER_MINUTE = 8_000


class RateLimiter:
    def __init__(
        self,
        max_requests: int,
        max_tokens: int,
        window: float = 60.0,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.max_requests = max_requests
        self.max_tokens = max_tokens
        self.window = window
        self.clock = clock
        self.sleep = sleep
        self.calls: deque[tuple[float, int]] = deque()
        self.lock = threading.Lock()

    def acquire(self, tokens: int) -> None:
        if tokens > self.max_tokens:
            raise ValueError(f"one call needs {tokens} tokens, over the {self.max_tokens} limit")
        with self.lock:
            while True:
                now = self.clock()
                while self.calls and self.calls[0][0] <= now - self.window:
                    self.calls.popleft()
                used = sum(t for _, t in self.calls)
                if len(self.calls) < self.max_requests and used + tokens <= self.max_tokens:
                    self.calls.append((now, tokens))
                    return
                self.sleep(self.calls[0][0] + self.window - now)


limiter = RateLimiter(MAX_REQUESTS_PER_MINUTE, MAX_TOKENS_PER_MINUTE)


def estimate_tokens(text: str) -> int:
    return len(text) // 3 + 1


def chat_model(max_tokens: int) -> ChatGroq:
    s = get_settings()
    return ChatGroq(
        model=s.llm_model,
        api_key=s.groq_api_key,  # type: ignore[arg-type]
        temperature=0,
        max_tokens=max_tokens,
        max_retries=0,
        reasoning_effort="low",
    )


def structured[T: BaseModel](schema: type[T], system: str, user: str, max_tokens: int) -> T:
    """One strict JSON-schema call. `max_tokens` caps the output, reasoning included."""
    limiter.acquire(estimate_tokens(system + user) + max_tokens)
    runnable = chat_model(max_tokens).with_structured_output(
        schema, method="json_schema", strict=True, include_raw=True
    )
    out = runnable.invoke([SystemMessage(system), HumanMessage(user)])
    assert isinstance(out, dict)
    raw = out["raw"]
    if raw.response_metadata.get("finish_reason") == "length":
        raise RuntimeError(
            f"The model reached the {max_tokens}-token output limit before finishing "
            f"({schema.__name__}). The recording may be too dense for one pass."
        )
    if out["parsing_error"] is not None:
        raise out["parsing_error"]
    usage = raw.usage_metadata or {}
    log.info(
        "%s: %s input + %s output tokens",
        schema.__name__,
        usage.get("input_tokens"),
        usage.get("output_tokens"),
    )
    result = out["parsed"]
    assert isinstance(result, schema)
    return result


TOOL_SCHEMA_TOKENS = 600


def rate_limit_middleware(system: str, max_tokens: int) -> AgentMiddleware:
    """Wait before each agent model call, like every other Groq call."""

    @before_model
    def wait_for_budget(state: AgentState, runtime: Runtime[object]) -> None:
        text = system + "".join(str(m.content) for m in state["messages"])
        limiter.acquire(estimate_tokens(text) + TOOL_SCHEMA_TOKENS + max_tokens)

    return wait_for_budget


def transcribe(flac: Path) -> Transcription:
    s = get_settings()
    limiter.acquire(0)
    client = Groq(api_key=s.groq_api_key, max_retries=0)
    with flac.open("rb") as f:
        return client.audio.transcriptions.create(
            file=(flac.name, f.read()),
            model=s.stt_model,
            response_format="verbose_json",
            language="en",
            temperature=0,
        )
