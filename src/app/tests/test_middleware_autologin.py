from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse


class AutoLoginMiddlewareTests(TestCase):
    """AUTO_LOGIN_USERNAME logs every anonymous request in as that user."""

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="owner", password="x"
        )

    @override_settings(AUTO_LOGIN_USERNAME="owner")
    def test_anonymous_request_is_logged_in(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.id)

    @override_settings(AUTO_LOGIN_USERNAME="")
    def test_disabled_keeps_login_required(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)

    @override_settings(AUTO_LOGIN_USERNAME="ghost")
    def test_unknown_user_keeps_login_required(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 302)
