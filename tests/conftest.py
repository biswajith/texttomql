"""Shared pytest setup: keep the suite hermetic (no network, no real services)."""

import os

# Must be set before any project module is imported: config reads the environment at import time
# and redis_cache creates a module-level RedisCache() that would otherwise try to connect.
os.environ["REDIS_ENABLED"] = "false"
os.environ.setdefault("ANTHROPIC_API_KEY", "test-key-not-real")
