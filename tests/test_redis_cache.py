"""Tests for RedisCache using a mocked client (no network)."""

from unittest.mock import MagicMock

from src.core.redis_cache import RedisCache


def make_cache():
    cache = RedisCache()  # REDIS_ENABLED=false in conftest, so no connection is attempted
    cache.enabled = True
    cache.redis_client = MagicMock()
    return cache


def test_set_returns_false_for_unserialisable_data():
    cache = make_cache()
    cache.redis_client.setex.side_effect = TypeError("boom")
    assert cache.set("k", {"a": 1}) is False


def test_set_and_get_roundtrip_through_client():
    cache = make_cache()
    cache.redis_client.setex.return_value = True
    assert cache.set("k", {"a": 1}) is True
    cache.redis_client.get.return_value = cache.redis_client.setex.call_args.args[2]
    assert cache.get("k")["a"] == 1


def test_disabled_cache_is_noop():
    cache = RedisCache()
    assert cache.enabled is False
    assert cache.get("k") is None
    assert cache.set("k", {}) is False
