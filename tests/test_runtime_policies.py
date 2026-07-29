from app.tts.runtime import CircuitBreaker, CircuitOpenError, CircuitState, RetryPolicy


def test_retry_policy_caps_delay() -> None:
    policy = RetryPolicy(
        max_attempts=5,
        initial_delay_seconds=0.5,
        max_delay_seconds=1.0,
        multiplier=2.0,
    )
    assert policy.delay_for_attempt(1) == 0.5
    assert policy.delay_for_attempt(2) == 1.0
    assert policy.delay_for_attempt(4) == 1.0


def test_circuit_breaker_opens_and_resets() -> None:
    breaker = CircuitBreaker(failure_threshold=2, recovery_seconds=60.0)
    breaker.record_failure()
    assert breaker.state is CircuitState.CLOSED
    breaker.record_failure()
    assert breaker.state is CircuitState.OPEN
    try:
        breaker.allow_request()
    except CircuitOpenError:
        pass
    else:
        raise AssertionError("open circuit must reject requests")
    breaker.reset()
    assert breaker.state is CircuitState.CLOSED
