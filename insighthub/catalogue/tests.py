from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import TestCase
from django.urls import reverse

from .models import Topic
from surveys.models import Survey


User = get_user_model()


class TopicViewTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="topicmanager",
            password="StrongTestPassword123!",
        )

        manager_group, _ = Group.objects.get_or_create(
            name="Survey Managers"
        )

        topic_permissions = Permission.objects.filter(
            content_type__app_label="catalogue",
            content_type__model="topic",
            codename__in=[
                "add_topic",
                "change_topic",
                "delete_topic",
                "view_topic",
            ],
        )

        manager_group.permissions.add(*topic_permissions)
        self.user.groups.add(manager_group)

        self.client.force_login(self.user)

        self.topic = Topic.objects.create(
            title="Test Topic",
            description="Test Description",
        )

    def test_topic_list_view(self):
        response = self.client.get(
            reverse("catalogue:topic-list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Topic")

    def test_topic_detail_view(self):
        response = self.client.get(
            reverse(
                "catalogue:topic-detail",
                kwargs={"pk": self.topic.pk},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test Topic")
        self.assertContains(response, "Test Description")

    def test_topic_create_view(self):
        response = self.client.post(
            reverse("catalogue:topic-create"),
            {
                "title": "New Topic",
                "description": "New Description",
            },
        )

        self.assertRedirects(
            response,
            reverse("catalogue:topic-list"),
        )
        self.assertTrue(
            Topic.objects.filter(title="New Topic").exists()
        )

    def test_topic_update_view(self):
        response = self.client.post(
            reverse(
                "catalogue:topic-update",
                kwargs={"pk": self.topic.pk},
            ),
            {
                "title": "Updated Topic",
                "description": "Updated Description",
            },
        )

        self.topic.refresh_from_db()

        self.assertRedirects(
            response,
            reverse("catalogue:topic-list"),
        )
        self.assertEqual(self.topic.title, "Updated Topic")
        self.assertEqual(
            self.topic.description,
            "Updated Description",
        )

    def test_topic_delete_view(self):
        response = self.client.post(
            reverse(
                "catalogue:topic-delete",
                kwargs={"pk": self.topic.pk},
            )
        )

        self.assertRedirects(
            response,
            reverse("catalogue:topic-list"),
        )
        self.assertFalse(
            Topic.objects.filter(pk=self.topic.pk).exists()
        )

    def test_topic_create_rejects_duplicate_title(self):
        response = self.client.post(
            reverse("catalogue:topic-create"),
            {
                "title": "test topic",
                "description": "Another Description",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Topic.objects.count(), 1)
        self.assertContains(
            response,
            "A topic with this title already exists.",
        )

    def test_topic_update_allows_unchanged_title(self):
        response = self.client.post(
            reverse(
                "catalogue:topic-update",
                kwargs={"pk": self.topic.pk},
            ),
            {
                "title": "Test Topic",
                "description": "Updated Description",
            },
        )

        self.topic.refresh_from_db()

        self.assertRedirects(
            response,
            reverse("catalogue:topic-list"),
        )
        self.assertEqual(self.topic.title, "Test Topic")
        self.assertEqual(
            self.topic.description,
            "Updated Description",
        )

    def test_topic_update_rejects_duplicate_title(self):
        another_topic = Topic.objects.create(
            title="Another Topic",
            description="Another Description",
        )

        response = self.client.post(
            reverse(
                "catalogue:topic-update",
                kwargs={"pk": self.topic.pk},
            ),
            {
                "title": another_topic.title,
                "description": "Updated Description",
            },
        )

        self.topic.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.topic.title, "Test Topic")
        self.assertContains(
            response,
            "A topic with this title already exists.",
        )

    def test_topic_with_survey_cannot_be_deleted(self):
        Survey.objects.create(
            title="Protected Survey",
            description="Test survey",
            topic=self.topic,
            launch_date=date.today(),
            expiration_date=date.today() + timedelta(days=7),
        )

        response = self.client.post(
            reverse(
                "catalogue:topic-delete",
                kwargs={"pk": self.topic.pk},
            ),
            follow=True,
        )

        self.assertContains(
            response,
            "This topic cannot be deleted because it has related surveys.",
        )

        self.assertTrue(
            Topic.objects.filter(pk=self.topic.pk).exists()
        )


class TopicPermissionTests(TestCase):

    def setUp(self):
        self.topic = Topic.objects.create(
            title="Permission Test Topic"
        )

        self.contributor = User.objects.create_user(
            username="contributor",
            password="StrongTestPassword123!",
        )

        self.manager = User.objects.create_user(
            username="manager",
            password="StrongTestPassword123!",
        )

        manager_group, _ = Group.objects.get_or_create(
            name="Survey Managers"
        )

        permissions = Permission.objects.filter(
            content_type__app_label="catalogue",
            content_type__model="topic",
            codename__in=[
                "add_topic",
                "change_topic",
                "delete_topic",
            ],
        )

        manager_group.permissions.add(*permissions)
        self.manager.groups.add(manager_group)

        self.create_url = reverse("catalogue:topic-create")

        self.update_url = reverse(
            "catalogue:topic-update",
            kwargs={"pk": self.topic.pk},
        )

        self.delete_url = reverse(
            "catalogue:topic-delete",
            kwargs={"pk": self.topic.pk},
        )

    def test_anonymous_cannot_create_topic(self):
        response = self.client.get(self.create_url)

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={self.create_url}",
        )

    def test_anonymous_cannot_edit_topic(self):
        response = self.client.get(self.update_url)

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={self.update_url}",
        )

    def test_anonymous_cannot_delete_topic(self):
        response = self.client.get(self.delete_url)

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={self.delete_url}",
        )

    def test_contributor_cannot_create_topic(self):
        self.client.force_login(self.contributor)

        response = self.client.get(self.create_url)

        self.assertEqual(response.status_code, 403)

    def test_contributor_cannot_edit_topic(self):
        self.client.force_login(self.contributor)

        response = self.client.get(self.update_url)

        self.assertEqual(response.status_code, 403)

    def test_contributor_cannot_delete_topic(self):
        self.client.force_login(self.contributor)

        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 403)

    def test_manager_can_create_topic(self):
        self.client.force_login(self.manager)

        response = self.client.get(self.create_url)

        self.assertEqual(response.status_code, 200)

    def test_manager_can_edit_topic(self):
        self.client.force_login(self.manager)

        response = self.client.get(self.update_url)

        self.assertEqual(response.status_code, 200)

    def test_manager_can_access_delete_confirmation(self):
        self.client.force_login(self.manager)

        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 200)

    def test_anonymous_can_browse_topics(self):
        response = self.client.get(
            reverse("catalogue:topic-list")
        )

        self.assertEqual(response.status_code, 200)

        response = self.client.get(
            reverse(
                "catalogue:topic-detail",
                kwargs={"pk": self.topic.pk},
            )
        )

        self.assertEqual(response.status_code, 200)