import sentry_sdk
from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.test import SimpleTestCase
from django.test import TestCase
from rest_framework import serializers
from sentry_sdk.integrations.django import DjangoIntegration

from django_utils.serializer.fields.protected_image_field import ProtectedImageField
from tests.models import Attachment
from tests.settings import OfflineTransport


class AttachmentSerializer(serializers.ModelSerializer):
    file = ProtectedImageField()

    class Meta:
        model = Attachment
        fields = ["file"]


class ConfigurationTests(SimpleTestCase):
    def test_startup_configures_logging(self) -> None:
        self.assertTrue(apps.is_installed("django_utils"))
        self.assertEqual(settings.LOGGING["handlers"]["file"]["filename"], settings.BASE_DIR / "log" / "django.log")
        self.assertEqual(settings.LOGGING["loggers"]["django"]["handlers"], ["stream"])
        self.assertEqual(settings.LOGGING["loggers"]["django"]["level"], "WARNING")

    def test_sentry_setup(self) -> None:
        client = sentry_sdk.get_client()
        self.assertIsInstance(client.get_integration(DjangoIntegration), DjangoIntegration)
        self.assertIsInstance(client.transport, OfflineTransport)
        sentry_sdk.capture_message("Django startup completed")
        self.assertEqual(client.transport.last_event["message"], "Django startup completed")
        self.assertEqual(client.transport.last_event["tags"]["product"], "test")


class RuntimeTests(TestCase):
    def test_session_authentication_on_staff_view(self) -> None:
        response = self.client.get("/staff/")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response["WWW-Authenticate"], "Session")
        self.client.force_login(get_user_model().objects.create_user("member"))
        self.assertEqual(self.client.get("/staff/").status_code, 403)
        self.client.force_login(get_user_model().objects.create_user("staff", is_staff=True))
        self.assertEqual(self.client.get("/staff/").status_code, 204)

    def test_protected_file_round_trip(self) -> None:
        attachment = Attachment.objects.create(file=ContentFile(b"file contents", name="example.txt"))
        url = AttachmentSerializer(attachment).data["file"]
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(get_user_model().objects.create_user("reader"))
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), b"file contents")
        attachment.delete()
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_deletion_webhook(self) -> None:
        user = get_user_model().objects.create_user("member")
        data = {"userid": user.username}
        token = {"HTTP_AUTHORIZATION": f"Token {settings.IANUS_DELETE_HOOK_API_TOKEN}"}
        inquire = "/api/auth/delete_user/inquire/"
        delete = "/api/auth/delete_user/delete/"

        self.assertEqual(self.client.post(delete, data).status_code, 401)
        self.assertEqual(self.client.post(delete, data, HTTP_AUTHORIZATION="Token wrong").status_code, 401)
        self.assertTrue(get_user_model().objects.filter(pk=user.pk).exists())
        self.assertEqual(self.client.post(inquire, data, **token).status_code, 204)
        self.assertTrue(get_user_model().objects.filter(pk=user.pk).exists())
        self.assertEqual(self.client.post(delete, data, **token).status_code, 204)
        self.assertFalse(get_user_model().objects.filter(pk=user.pk).exists())
        self.assertEqual(self.client.post(delete, data, **token).status_code, 204)
