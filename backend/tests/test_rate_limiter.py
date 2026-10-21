import pytest

from app.pipeline.groq_client import RateLimiter


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.slept: list[float] = []

    def time(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


def make(clock: FakeClock) -> RateLimiter:
    return RateLimiter(10, 8_000, clock=clock.time, sleep=clock.sleep)


def test_under_limits_does_not_wait() -> None:
    clock = FakeClock()
    limiter = make(clock)
    for _ in range(10):
        limiter.acquire(500)
    assert clock.slept == []


def test_eleventh_request_waits_for_window() -> None:
    clock = FakeClock()
    limiter = make(clock)
    for _ in range(11):
        limiter.acquire(10)
    assert clock.slept == [60.0]


def test_token_budget_waits() -> None:
    clock = FakeClock()
    limiter = make(clock)
    limiter.acquire(6_000)
    clock.now = 20.0
    limiter.acquire(3_000)
    assert clock.slept == [40.0]


def test_call_over_budget_is_refused() -> None:
    with pytest.raises(ValueError):
        make(FakeClock()).acquire(8_001)
