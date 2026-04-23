from mlpipe.engine.cache import compute_cache_key


class TestComputeCacheKey:
    def test_deterministic(self):
        k1 = compute_cache_key("step1", {"x": 1}, {"lr": 0.01})
        k2 = compute_cache_key("step1", {"x": 1}, {"lr": 0.01})
        assert k1 == k2

    def test_different_inputs_different_key(self):
        k1 = compute_cache_key("step1", {"x": 1}, {})
        k2 = compute_cache_key("step1", {"x": 2}, {})
        assert k1 != k2

    def test_different_step_different_key(self):
        k1 = compute_cache_key("step1", {}, {})
        k2 = compute_cache_key("step2", {}, {})
        assert k1 != k2

    def test_key_is_sha256_hex(self):
        k = compute_cache_key("s", {}, {})
        assert len(k) == 64
        assert all(c in "0123456789abcdef" for c in k)

    def test_order_independent(self):
        k1 = compute_cache_key("s", {"a": 1, "b": 2}, {})
        k2 = compute_cache_key("s", {"b": 2, "a": 1}, {})
        assert k1 == k2
