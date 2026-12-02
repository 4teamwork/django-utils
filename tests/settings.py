from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from configurations import Configuration
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport

from django_utils.settings.logging import LogMixin
from django_utils.settings.sentry import SentryMixin


_directory = TemporaryDirectory()
_base_dir = Path(_directory.name)
(_base_dir / "log").mkdir()


class Base(Configuration):
    BASE_DIR = _base_dir
    SECRET_KEY = "django-utils-test-key"
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
    DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
    ROOT_URLCONF = "tests.urls"
    INSTALLED_APPS = [
        "django.contrib.auth",
        "django.contrib.contenttypes",
        "django.contrib.sessions",
        "rest_framework",
        "django_utils",
        "tests",
    ]
    MIDDLEWARE = [
        "django.contrib.sessions.middleware.SessionMiddleware",
        "django.contrib.auth.middleware.AuthenticationMiddleware",
    ]
    REST_FRAMEWORK = {"DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"]}
    MEDIA_ROOT = BASE_DIR / "media"
    SENDFILE_ROOT = MEDIA_ROOT
    SENDFILE_BACKEND = "django_sendfile.backends.development"
    IANUS_USER_DELETE_HOOKS = "django_utils.webhooks.delete_user.default_delete_hooks"
    IANUS_DELETE_HOOK_API_TOKEN = "test-token"


class OfflineTransport(Transport):
    def capture_envelope(self, envelope: Envelope) -> None:
        self.last_event = envelope.get_event()


class Testing(LogMixin, SentryMixin, Base):
    SENTRY_DSN = "https://public@example.invalid/1"
    SENTRY_TAGS = {"product": "test"}

    @classmethod
    def make_sentry_init_kwargs(cls) -> dict[str, Any]:
        return {**super().make_sentry_init_kwargs(), "transport": OfflineTransport}
