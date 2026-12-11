from swiss_courses_mcp.core.ratelimit import HostRateLimiter


async def test_second_request_to_same_host_waits() -> None:
    now = [100.0]
    slept: list[float] = []

    async def sleep(seconds: float) -> None:
        slept.append(seconds)
        now[0] += seconds

    limiter = HostRateLimiter(interval=1.0, clock=lambda: now[0], sleep=sleep)
    await limiter.wait("a.ch")
    await limiter.wait("b.ch")
    now[0] += 0.25
    await limiter.wait("a.ch")
    assert slept == [0.75]
    now[0] += 5
    await limiter.wait("a.ch")
    assert slept == [0.75]
