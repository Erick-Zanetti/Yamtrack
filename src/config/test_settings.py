import multiprocessing
import sys

from fakeredis import FakeRedisConnection

from .settings import *  # noqa: F403

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,  # noqa: F405
        "TIMEOUT": 18000,  # 5 hours
        "OPTIONS": {
            "CONNECTION_POOL_KWARGS": {"connection_class": FakeRedisConnection},
        },
    },
}

CELERY_TASK_ALWAYS_EAGER = True

TESTING = True

# Steam API key for testing
STEAM_API_KEY = "test_steam_api_key"

# Python 3.14+ defaults to the "forkserver" start method on Linux, which
# Django 5.2's parallel test runner can't clone SQLite test databases for.
if sys.version_info >= (3, 14) and "fork" in multiprocessing.get_all_start_methods():
    multiprocessing.set_start_method("fork", force=True)

# The fork's PasswordFieldStealthMiddleware rewrites the login password placeholder
# ("Enter your password" -> "Senha"); upstream's Playwright tests fill the field by
# that placeholder, so keep responses untouched under test.
_PW_STEALTH = "app.middleware_pwstealth.PasswordFieldStealthMiddleware"
MIDDLEWARE = [m for m in MIDDLEWARE if m != _PW_STEALTH]  # noqa: F405
