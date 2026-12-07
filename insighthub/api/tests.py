from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework import status

from catalogue.models import Topic
from surveys.models import Survey, Question


class SurveyAPITests(TestCase):

    def setUp(self):
        self.today = timezone.localdate()

        self.topic = Topic.objects.create(
            title="API Test Topic",
        )

        self.active_survey = Survey.objects.create(
            title="Active API Survey",
            topic=self.topic,
            launch_date=self.today,
            expiration_date=self.today + timedelta(days=7),
        )

        self.active_question = Question.objects.create(
            survey=self.active_survey,
            text="What do you think?",
            question_type=Question.TEXT,
            is_required=True,
            order=1,
        )

        self.future_survey = Survey.objects.create(
            title="Future API Survey",
            topic=self.topic,
            launch_date=self.today + timedelta(days=2),
            expiration_date=self.today + timedelta(days=9),
        )

        Question.objects.create(
            survey=self.future_survey,
            text="Future question",
            question_type=Question.TEXT,
            order=1,
        )

        self.expired_survey = Survey.objects.create(
            title="Expired API Survey",
            topic=self.topic,
            launch_date=self.today - timedelta(days=10),
            expiration_date=self.today - timedelta(days=1),
        )

        Question.objects.create(
            survey=self.expired_survey,
            text="Expired question",
            question_type=Question.TEXT,
            order=1,
        )

        self.empty_survey = Survey.objects.create(
            title="Empty API Survey",
            topic=self.topic,
            launch_date=self.today,
            expiration_date=self.today + timedelta(days=7),
        )

        self.list_url = reverse("api:survey-list")

    def test_active_survey_appears_in_list(self):
        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(len(response.data), 1)

        self.assertEqual(
            response.data[0]["id"],
            self.active_survey.pk,
        )

        self.assertEqual(
            response.data[0]["title"],
            "Active API Survey",
        )

    def test_future_survey_is_excluded(self):
        response = self.client.get(self.list_url)

        returned_ids = [
            survey["id"] for survey in response.data
        ]

        self.assertNotIn(
            self.future_survey.pk,
            returned_ids,
        )

    def test_expired_survey_is_excluded(self):
        response = self.client.get(self.list_url)

        returned_ids = [
            survey["id"] for survey in response.data
        ]

        self.assertNotIn(
            self.expired_survey.pk,
            returned_ids,
        )

    def test_survey_without_questions_is_excluded(self):
        response = self.client.get(self.list_url)

        returned_ids = [
            survey["id"] for survey in response.data
        ]

        self.assertNotIn(
            self.empty_survey.pk,
            returned_ids,
        )

    def test_active_survey_detail_is_accessible(self):
        url = reverse(
            "api:survey-detail",
            kwargs={"pk": self.active_survey.pk},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["id"],
            self.active_survey.pk,
        )

    def test_future_survey_detail_returns_404(self):
        url = reverse(
            "api:survey-detail",
            kwargs={"pk": self.future_survey.pk},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_expired_survey_detail_returns_404(self):
        url = reverse(
            "api:survey-detail",
            kwargs={"pk": self.expired_survey.pk},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_empty_survey_detail_returns_404(self):
        url = reverse(
            "api:survey-detail",
            kwargs={"pk": self.empty_survey.pk},
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )