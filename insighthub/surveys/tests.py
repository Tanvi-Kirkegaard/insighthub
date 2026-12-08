from datetime import timedelta, date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalogue.models import Topic
from .models import Survey, Question, Choice
from .forms import SurveyForm, QuestionForm


User = get_user_model()


class SurveyViewTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="surveyowner",
            password="StrongTestPassword123!",
        )

        contributor_group, _ = Group.objects.get_or_create(
            name="Survey Contributors"
        )

        add_permission = Permission.objects.get(
            codename="add_survey",
            content_type__app_label="surveys",
            content_type__model="survey",
        )

        contributor_group.permissions.add(add_permission)
        self.user.groups.add(contributor_group)

        self.client.force_login(self.user)

        self.topic = Topic.objects.create(
            title="Test Topic",
            description="This is a test topic."
        )

        self.survey = Survey.objects.create(
            title="Test Survey",
            description="This is a test survey.",
            topic=self.topic,
            owner=self.user,
            launch_date=timezone.localdate() + timedelta(days=1),
            expiration_date=timezone.localdate() + timedelta(days=8),
        )

    def test_survey_list_displays_specific_survey(self):
        url = reverse(
            'surveys:survey-detail',
            kwargs={'pk': self.survey.pk},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "surveys/survey_detail.html"
        )
        self.assertContains(response, self.survey.title)
        self.assertContains(response, self.survey.description)

    def test_survey_creation_with_valid_data(self):
        response = self.client.post(
            reverse('surveys:survey-create'),
            {
                'title': 'New Survey',
                'description': 'New Survey Description',
                'topic': self.topic.pk,
                'launch_date': timezone.localdate(),
                'expiration_date': (
                    timezone.localdate() + timedelta(days=7)
                ),
            },
        )

        self.assertEqual(Survey.objects.count(), 2)
        self.assertTrue(
            Survey.objects.filter(title='New Survey').exists()
        )
        self.assertRedirects(
            response,
            reverse('surveys:survey-list')
        )

        new_survey = Survey.objects.get(title='New Survey')
        self.assertEqual(new_survey.owner, self.user)

    def test_survey_detail_displays_specific_survey(self):
        response = self.client.get(
            reverse(
                'surveys:survey-detail',
                kwargs={'pk': self.survey.pk},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "surveys/survey_detail.html"
        )
        self.assertContains(response, self.survey.title)
        self.assertContains(response, self.survey.description)

    def test_survey_creation_with_invalid_data(self):
        response = self.client.post(
            reverse('surveys:survey-create'),
            {
                'title': '',
                'description': 'A newly created test survey.',
                'topic': self.topic.pk,
                'launch_date': timezone.localdate(),
                'expiration_date': (
                    timezone.localdate() + timedelta(days=14)
                ),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            Survey.objects.filter(
                description='A newly created test survey.'
            ).exists()
        )
        self.assertIn(
            'title',
            response.context['form'].errors,
        )

    def test_survey_update_with_valid_data(self):
        response = self.client.post(
            reverse(
                'surveys:survey-update',
                kwargs={'pk': self.survey.pk}
            ),
            {
                'title': 'Updated Survey',
                'description': 'Updated Survey Description',
                'topic': self.topic.pk,
                'launch_date': self.survey.launch_date,
                'expiration_date': self.survey.expiration_date,
            },
        )

        self.survey.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.survey.title, 'Updated Survey')
        self.assertEqual(
            self.survey.description,
            'Updated Survey Description'
        )
        self.assertEqual(self.survey.owner, self.user)
        self.assertRedirects(
            response,
            reverse('surveys:survey-list')
        )

    def test_survey_delete_removes_survey(self):
        response = self.client.post(
            reverse(
                'surveys:survey-delete',
                kwargs={'pk': self.survey.pk}
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Survey.objects.filter(pk=self.survey.pk).exists()
        )
        self.assertRedirects(
            response,
            reverse('surveys:survey-list')
        )

    def test_survey_create_rejects_expiration_before_launch(self):
        response = self.client.post(
            reverse('surveys:survey-create'),
            {
                'title': 'Invalid Schedule Survey',
                'description': 'This survey has invalid dates.',
                'topic': self.topic.pk,
                'launch_date': (
                    timezone.localdate() + timedelta(days=7)
                ),
                'expiration_date': (
                    timezone.localdate() + timedelta(days=3)
                ),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            Survey.objects.filter(
                title='Invalid Schedule Survey'
            ).exists()
        )
        self.assertContains(
            response,
            "Expiration date must be after the launch date."
        )

    def test_survey_create_rejects_past_launch_date(self):
        response = self.client.post(
            reverse('surveys:survey-create'),
            {
                'title': 'Past Survey',
                'description': 'Survey with an invalid launch date.',
                'topic': self.topic.pk,
                'launch_date': (
                    timezone.localdate() - timedelta(days=1)
                ),
                'expiration_date': (
                    timezone.localdate() + timedelta(days=7)
                ),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            Survey.objects.filter(title='Past Survey').exists()
        )
        self.assertContains(
            response,
            "The launch date cannot be in the past."
        )

    def test_survey_detail_displays_created_date(self):
        response = self.client.get(
            reverse(
                'surveys:survey-detail',
                kwargs={'pk': self.survey.pk},
            )
        )

        self.assertContains(
            response,
            self.survey.created_at.strftime('%d %b %Y')
        )

    def test_survey_detail_displays_required_questions(self):
        question = Question.objects.create(
            survey=self.survey,
            text="This is a required test question.",
            question_type=Question.TEXT,
            is_required=True,
            order=1,
        )

        response = self.client.get(
            reverse(
                'surveys:survey-detail',
                kwargs={'pk': self.survey.pk},
            )
        )

        self.assertContains(response, question.text)
        self.assertContains(response, "Required")

    def test_survey_detail_does_not_display_required_for_optional_questions(self):
        question = Question.objects.create(
            survey=self.survey,
            text="This is an optional test question.",
            question_type=Question.TEXT,
            is_required=False,
            order=1,
        )

        response = self.client.get(
            reverse(
                'surveys:survey-detail',
                kwargs={'pk': self.survey.pk},
            )
        )

        self.assertContains(response, question.text)
        self.assertNotContains(response, "Required")

    def test_survey_form_has_help_text(self):
        form = SurveyForm()

        self.assertTrue(form.fields['title'].help_text)


class QuestionViewTests(TestCase):

    def setUp(self):
        # Authenticate the owner for Question CRUD tests.
        self.user = User.objects.create_user(
            username="questionowner",
            password="StrongTestPassword123!",
        )

        self.topic = Topic.objects.create(
            title='Test Topic',
            description='Test Description',
        )

        self.survey = Survey.objects.create(
            title='Test Survey',
            description='Test Survey Description',
            topic=self.topic,
            owner=self.user,
            launch_date=timezone.localdate() + timedelta(days=1),
            expiration_date=timezone.localdate() + timedelta(days=8),
        )

        self.client.force_login(self.user)

    def test_question_creation(self):
        response = self.client.post(
            reverse(
                'surveys:question-create',
                kwargs={'survey_pk': self.survey.pk},
            ),
            {
                "survey": self.survey.pk,
                "text": "How useful was this survey?",
                "question_type": "text",
                "is_required": True,
                "order": 1,
            },
        )

        self.assertTrue(
            Question.objects.filter(
                text="How useful was this survey?"
            ).exists()
        )

        question = Question.objects.get(
            text="How useful was this survey?"
        )
        self.assertEqual(question.survey, self.survey)

    def test_question_update(self):
        question = Question.objects.create(
            survey=self.survey,
            text="How useful was this survey?",
            question_type="text",
            is_required=True,
            order=1,
        )

        response = self.client.post(
            reverse(
                "surveys:question-update",
                kwargs={'pk': question.pk}
            ),
            {
                "survey": self.survey.pk,
                "text": "How useful was the updated survey?",
                "question_type": "text",
                "is_required": True,
                "order": 1,
            }
        )

        question.refresh_from_db()

        self.assertEqual(
            question.text,
            "How useful was the updated survey?"
        )
        self.assertEqual(Question.objects.count(), 1)

    def test_question_delete(self):
        question = Question.objects.create(
            survey=self.survey,
            text="How useful was this survey?",
            question_type="text",
            is_required=True,
            order=1,
        )

        response = self.client.post(
            reverse(
                "surveys:question-delete",
                kwargs={'pk': question.pk}
            ),
        )

        self.assertFalse(
            Question.objects.filter(pk=question.pk).exists()
        )

    def test_question_creation_rejects_short_text(self):
        response = self.client.post(
            reverse(
                "surveys:question-create",
                kwargs={"survey_pk": self.survey.pk},
            ),
            {
                "survey": self.survey.pk,
                "text": "Short",
                "question_type": "text",
                "is_required": True,
                "order": 1,
            }
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            Question.objects.filter(text="Short").exists()
        )
        self.assertContains(
            response,
            "The question must contain at least 10 characters.",
        )

    def test_survey_detail_displays_question(self):
        Question.objects.create(
            survey=self.survey,
            text="How useful was this survey?",
            question_type="text",
            is_required=True,
            order=1,
        )

        response = self.client.get(
            reverse(
                "surveys:survey-detail",
                kwargs={'pk': self.survey.pk}
            ),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "How useful was this survey?"
        )

    def test_choice_creation(self):
        response = self.client.post(
            reverse("surveys:choice-create"),
            {
                "text": "Very satisfied"
            }
        )

        self.assertEqual(Choice.objects.count(), 1)
        self.assertEqual(
            Choice.objects.get(text="Very satisfied").text,
            "Very satisfied",
        )
        self.assertRedirects(
            response,
            reverse("surveys:survey-list"),
        )

    def test_question_creation_with_choice(self):
        choice_one = Choice.objects.create(
            text="Very satisfied",
        )

        choice_two = Choice.objects.create(
            text="Satisfied",
        )

        response = self.client.post(
            reverse(
                "surveys:question-create",
                kwargs={"survey_pk": self.survey.pk},
            ),
            {
                "survey": self.survey.pk,
                "text": "How satisfied are you with this survey?",
                "question_type": Question.SINGLE_CHOICE,
                "choices": [choice_one.pk, choice_two.pk],
                "is_required": True,
                "order": 1,
            },
        )

        question = Question.objects.get(
            text="How satisfied are you with this survey?"
        )

        self.assertEqual(question.choices.count(), 2)
        self.assertIn(choice_one, question.choices.all())
        self.assertIn(choice_two, question.choices.all())
        self.assertRedirects(
            response,
            reverse(
                "surveys:survey-detail",
                kwargs={'pk': self.survey.pk}
            ),
        )

    def test_question_form_has_help_text(self):
        form = QuestionForm()

        self.assertTrue(form.fields['text'].help_text)


class QuestionFormTests(TestCase):

    def test_question_rejects_choices(self) -> None:
        topic = Topic.objects.create(title="Test Topic")

        survey = Survey.objects.create(
            title="Test Survey",
            topic=topic,
            launch_date=date.today(),
            expiration_date=date.today() + timedelta(days=7)
        )

        choice = Choice.objects.create(text="Satisfied")

        form = QuestionForm(
            data={
                "survey": survey.pk,
                "text": "How satisfied are you with this survey?",
                "question_type": Question.TEXT,
                "choices": [choice.pk],
                "is_required": True,
                "order": 1,
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn(
            "Text questions cannot have answer choices.",
            form.errors["choices"],
        )


class SurveyPermissionTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner",
            password="StrongTestPassword123!",
        )

        self.other_user = User.objects.create_user(
            username="otheruser",
            password="StrongTestPassword123!",
        )

        self.manager = User.objects.create_user(
            username="manager",
            password="StrongTestPassword123!",
        )

        manager_group, _ = Group.objects.get_or_create(
            name="Survey Managers"
        )
        self.manager.groups.add(manager_group)

        self.topic = Topic.objects.create(
            title="Permission Test Topic"
        )

        self.survey = Survey.objects.create(
            title="Permission Test Survey",
            topic=self.topic,
            owner=self.owner,
            launch_date=timezone.localdate(),
            expiration_date=(
                timezone.localdate() + timedelta(days=7)
            ),
        )

        self.edit_url = reverse(
            "surveys:survey-update",
            kwargs={"pk": self.survey.pk},
        )

        self.delete_url = reverse(
            "surveys:survey-delete",
            kwargs={"pk": self.survey.pk},
        )

    def test_anonymous_cannot_edit_survey(self):
        response = self.client.get(self.edit_url)

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={self.edit_url}",
        )

    def test_anonymous_cannot_delete_survey(self):
        response = self.client.get(self.delete_url)

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={self.delete_url}",
        )

    def test_owner_can_edit_survey(self):
        self.client.force_login(self.owner)

        response = self.client.get(self.edit_url)

        self.assertEqual(response.status_code, 200)

    def test_owner_can_access_delete_confirmation(self):
        self.client.force_login(self.owner)

        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 200)

    def test_non_owner_cannot_edit_survey(self):
        self.client.force_login(self.other_user)

        response = self.client.get(self.edit_url)

        self.assertEqual(response.status_code, 403)

    def test_non_owner_cannot_delete_survey(self):
        self.client.force_login(self.other_user)

        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 403)

    def test_manager_can_edit_any_survey(self):
        self.client.force_login(self.manager)

        response = self.client.get(self.edit_url)

        self.assertEqual(response.status_code, 200)

    def test_manager_can_access_delete_confirmation(self):
        self.client.force_login(self.manager)

        response = self.client.get(self.delete_url)

        self.assertEqual(response.status_code, 200)

    def test_launched_survey_cannot_change_title_via_post(self):
        self.survey.launch_date = timezone.localdate()
        self.survey.save(update_fields=["launch_date"])

        self.client.force_login(self.owner)

        original_title = self.survey.title

        response = self.client.post(
            self.edit_url,
            {
                "title": "Unauthorized Title Change",
                "description": self.survey.description,
                "topic": self.topic.pk,
                "launch_date": self.survey.launch_date,
                "expiration_date": self.survey.expiration_date,
            },
        )

        self.survey.refresh_from_db()

        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.survey.title, original_title)


class QuestionPermissionTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            username="question_owner",
            password="StrongTestPassword123!",
        )

        self.other_user = User.objects.create_user(
            username="question_other",
            password="StrongTestPassword123!",
        )

        self.manager = User.objects.create_user(
            username="question_manager",
            password="StrongTestPassword123!",
        )

        self.collaborator = User.objects.create_user(
            username="question_collaborator",
            password="StrongTestPassword123!",
        )

        manager_group, _ = Group.objects.get_or_create(
            name="Survey Managers"
        )
        self.manager.groups.add(manager_group)

        self.topic = Topic.objects.create(
            title="Question Permission Topic"
        )

        self.survey = Survey.objects.create(
            title="Question Permission Survey",
            topic=self.topic,
            owner=self.owner,
            launch_date=timezone.localdate() + timedelta(days=1),
            expiration_date=(timezone.localdate() + timedelta(days=8)),
        )

        self.survey.collaborators.add(self.collaborator)

        self.question = Question.objects.create(
            survey=self.survey,
            text="How useful is this questionnaire?",
            question_type=Question.TEXT,
            is_required=True,
            order=1,
        )

        self.create_url = reverse(
            "surveys:question-create",
            kwargs={"survey_pk": self.survey.pk},
        )

        self.update_url = reverse(
            "surveys:question-update",
            kwargs={"pk": self.question.pk},
        )

        self.delete_url = reverse(
            "surveys:question-delete",
            kwargs={"pk": self.question.pk},
        )

        self.survey_update_url = reverse(
            "surveys:survey-update",
            kwargs={"pk": self.survey.pk},
        )

        self.survey_delete_url = reverse(
            "surveys:survey-delete",
            kwargs={"pk": self.survey.pk},
        )

    def test_anonymous_cannot_manage_questions(self):
        for url in (
            self.create_url,
            self.update_url,
            self.delete_url,
        ):
            with self.subTest(url=url):
                response = self.client.get(url)

                self.assertRedirects(
                    response,
                    f"{reverse('accounts:login')}?next={url}",
                )

    def test_owner_can_manage_questions(self):
        self.client.force_login(self.owner)

        for url in (
            self.create_url,
            self.update_url,
            self.delete_url,
        ):
            with self.subTest(url=url):
                response = self.client.get(url)

                self.assertEqual(response.status_code, 200)

    def test_non_owner_cannot_manage_questions(self):
        self.client.force_login(self.other_user)

        for url in (
            self.create_url,
            self.update_url,
            self.delete_url,
        ):
            with self.subTest(url=url):
                response = self.client.get(url)

                self.assertEqual(response.status_code, 403)

    def test_manager_can_manage_questions(self):
        self.client.force_login(self.manager)

        for url in (
            self.create_url,
            self.update_url,
            self.delete_url,
        ):
            with self.subTest(url=url):
                response = self.client.get(url)

                self.assertEqual(response.status_code, 200)

    def test_non_owner_cannot_create_question_via_post(self):
        self.client.force_login(self.other_user)

        initial_count = Question.objects.count()

        response = self.client.post(
            self.create_url,
            {
                "text": "Can I create this question?",
                "question_type": Question.TEXT,
                "is_required": True,
                "order": 2,
            },
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            Question.objects.count(),
            initial_count,
        )

    def test_non_owner_cannot_update_question_via_post(self):
        self.client.force_login(self.other_user)

        original_text = self.question.text

        response = self.client.post(
            self.update_url,
            {
                "text": "Unauthorized updated question",
                "question_type": Question.TEXT,
                "is_required": True,
                "order": 1,
            },
        )

        self.question.refresh_from_db()

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            self.question.text,
            original_text,
        )

    def test_non_owner_cannot_delete_question_via_post(self):
        self.client.force_login(self.other_user)

        response = self.client.post(self.delete_url)

        self.assertEqual(response.status_code, 403)
        self.assertTrue(
            Question.objects.filter(
                pk=self.question.pk
            ).exists()
        )

    def test_anonymous_cannot_delete_question_via_post(self):
        response = self.client.post(self.delete_url)

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={self.delete_url}",
        )

        self.assertTrue(
            Question.objects.filter(
                pk=self.question.pk
            ).exists()
        )

    def test_collaborator_can_manage_questions(self):
        self.client.force_login(self.collaborator)

        for url in (
            self.create_url,
            self.update_url,
            self.delete_url,
        ):
            with self.subTest(url=url):
                response = self.client.get(url)

                self.assertEqual(response.status_code, 200)

    def test_collaborator_cannot_edit_survey(self):
        self.client.force_login(self.collaborator)

        response = self.client.get(
            self.survey_update_url
        )

        self.assertEqual(response.status_code, 403)

    def test_collaborator_cannot_delete_survey(self):
        self.client.force_login(self.collaborator)

        response = self.client.get(
            self.survey_delete_url
        )

        self.assertEqual(response.status_code, 403)

    def test_launched_survey_blocks_question_creation(self):
        self.survey.launch_date = timezone.localdate()
        self.survey.save(update_fields=["launch_date"])

        self.client.force_login(self.owner)

        initial_count = Question.objects.count()

        response = self.client.post(
            self.create_url,
            {
                "text": "Can this question be added after launch?",
                "question_type": Question.TEXT,
                "is_required": True,
                "order": 2,
            },
        )

        self.assertEqual(response.status_code, 403)

        self.assertEqual(
            Question.objects.count(),
            initial_count,
        )

    def test_launched_survey_blocks_question_update(self):
        self.survey.launch_date = timezone.localdate()
        self.survey.save(update_fields=["launch_date"])

        self.client.force_login(self.owner)

        original_text = self.question.text

        response = self.client.post(
            self.update_url,
            {
                "text": "This question should not be updated.",
                "question_type": Question.TEXT,
                "is_required": True,
                "order": 1,
            },
        )

        self.question.refresh_from_db()

        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.question.text, original_text)

    def test_launched_survey_blocks_question_deletion(self):
        self.survey.launch_date = timezone.localdate()
        self.survey.save(update_fields=["launch_date"])

        self.client.force_login(self.owner)

        response = self.client.post(self.delete_url)

        self.assertEqual(response.status_code, 403)

        self.assertTrue(
            Question.objects.filter(
                pk=self.question.pk
            ).exists()
        )