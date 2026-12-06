from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


User = get_user_model()


class UserRegistrationTests(TestCase):

    def test_registration_page_loads(self):
        response = self.client.get(
            reverse("accounts:register")
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "accounts/register.html",
        )

    def test_valid_registration_creates_user(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "newuser",
                "email": "newuser@example.com",
                "password1": "StrongTestPassword123!",
                "password2": "StrongTestPassword123!",
            },
        )

        self.assertEqual(User.objects.count(), 1)
        self.assertRedirects(
            response,
            reverse("accounts:login"),
        )

    def test_registration_hashes_password(self):
        self.client.post(
            reverse("accounts:register"),
            {
                "username": "newuser",
                "email": "newuser@example.com",
                "password1": "StrongTestPassword123!",
                "password2": "StrongTestPassword123!",
            },
        )

        user = User.objects.get(username="newuser")

        self.assertNotEqual(
            user.password,
            "StrongTestPassword123!",
        )
        self.assertTrue(
            user.check_password("StrongTestPassword123!")
        )

    def test_password_mismatch_rejected(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "newuser",
                "email": "newuser@example.com",
                "password1": "StrongTestPassword123!",
                "password2": "DifferentPassword123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.count(), 0)
        self.assertFormError(
            response.context["form"],
            "password2",
            "The two password fields didn’t match.",
        )

    def test_duplicate_username_rejected(self):
        User.objects.create_user(
            username="existinguser",
            password="StrongTestPassword123!",
        )

        response = self.client.post(
            reverse("accounts:register"),
            {
                "username": "existinguser",
                "email": "another@example.com",
                "password1": "StrongTestPassword123!",
                "password2": "StrongTestPassword123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.count(), 1)
        self.assertIn(
            "username",
            response.context["form"].errors,
        )


class UserAuthenticationTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="testuser",
            email="testuser@example.com",
            password="StrongTestPassword123!",
        )

    def test_login_page_loads(self):
        response = self.client.get(
            reverse("accounts:login")
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "accounts/login.html",
        )

    def test_valid_login(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": "testuser",
                "password": "StrongTestPassword123!",
            },
        )

        self.assertRedirects(
            response,
            reverse("core:home"),
        )

        self.assertEqual(
            int(self.client.session["_auth_user_id"]),
            self.user.pk,
        )

    def test_invalid_login_rejected(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": "testuser",
                "password": "WrongPassword123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

    def test_logout_ends_session(self):
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("accounts:logout")
        )

        self.assertRedirects(
            response,
            reverse("core:home"),
        )
        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

    def test_logout_get_not_allowed(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("accounts:logout")
        )

        self.assertEqual(response.status_code, 405)
        self.assertIn(
            "_auth_user_id",
            self.client.session,
        )

    def test_authenticated_navigation(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("core:home")
        )

        self.assertContains(
            response,
            "Welcome, testuser",
        )
        self.assertContains(
            response,
            reverse("accounts:logout"),
        )

    def test_anonymous_navigation(self):
        response = self.client.get(
            reverse("core:home")
        )

        self.assertContains(
            response,
            reverse("accounts:register"),
        )
        self.assertContains(
            response,
            reverse("accounts:login"),
        )
        self.assertNotContains(
            response,
            "Welcome, testuser",
        )