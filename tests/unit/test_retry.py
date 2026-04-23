import pytest

from mlpipe.engine.retry import retry_with_backoff
from mlpipe.exceptions import RetryExhaustedError
from mlpipe.sdk.types import RetryPolicy


@pytest.mark.asyncio
class TestRetryWithBackoff:
    async def test_succeeds_first_try(self):
        calls = []

        async def good():
            calls.append(1)
            return "ok"

        result = await retry_with_backoff(good, policy=RetryPolicy(max_attempts=3))
        assert result == "ok"
        assert len(calls) == 1

    async def test_retries_on_failure(self):
        attempt = 0

        async def flaky():
            nonlocal attempt
            attempt += 1
            if attempt < 3:
                raise ValueError("not yet")
            return "done"

        policy = RetryPolicy(max_attempts=3, base_delay=0.01, max_delay=0.02)
        result = await retry_with_backoff(flaky, policy=policy, step_name="test")
        assert result == "done"
        assert attempt == 3

    async def test_exhausts_retries(self):
        async def always_fail():
            raise RuntimeError("boom")

        policy = RetryPolicy(max_attempts=2, base_delay=0.01, max_delay=0.02)
        with pytest.raises(RetryExhaustedError) as exc_info:
            await retry_with_backoff(always_fail, policy=policy, step_name="bad")

        assert exc_info.value.attempts == 2
        assert exc_info.value.step_name == "bad"

    async def test_sync_function(self):
        def sync_fn():
            return 42

        result = await retry_with_backoff(sync_fn, policy=RetryPolicy(max_attempts=1))
        assert result == 42
