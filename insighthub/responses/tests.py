from datetime import timedelta
from unittest.mock import patch

from django import forms
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalogue.models import Topic
from surveys.models import Survey, Question, Choice

from .forms import SurveyResponseForm
from .models import SurveySubmission, Answer
from .services import save_survey_submission


class SurveyResponseFormTests(TestCase):

    def setUp(self):
        self.topic = Topic.objects.create(
            title="Response Test Topic",
        )

        self.survey = Survey.objects.create(
            title="Response Test Survey",
            topic=self.topic,
            launch_date=timezone.localdate(),
            expiration_date=timezone.localdate() + timedelta(days=7),
        )

        self.text_question = Question.objects.create(
            survey=self.survey,
            text="What did you think about this survey?",
            question_type=Question.TEXT,
            is_required=True,
            order=1,
        )

        self.single_question = Question.objects.create(
            survey=self.survey,
            text="How satisfied are you with this survey?",
            question_type=Question.SINGLE_CHOICE,
            is_required=True,
            order=2,
        )

        self.multiple_question = Question.objects.create(
            survey=self.survey,
            text="Which features did you find useful?",
            question_type=Question.MULTIPLE_CHOICE,
            is_required=False,
            order=3,
        )

        self.choice_one = Choice.objects.create(
            text="Very satisfied",
        )

        self.choice_two = Choice.objects.create(
            text="Satisfied",
        )

        self.choice_three = Choice.objects.create(
            text="Neutral",
        )

        self.single_question.choices.add(
            self.choice_one,
            self.choice_two,
        )

        self.multiple_question.choices.add(
            self.choice_one,
            self.choice_two,
            self.choice_three,
        )

    def valid_data(self):
        return {
            f"question_{self.text_question.pk}": "Very useful.",
            f"question_{self.single_question.pk}": str(
                self.choice_one.pk
            ),
            f"question_{self.multiple_question.pk}": [
                str(self.choice_one.pk),
                str(self.choice_two.pk),
            ],
        }

    def test_form_generates_fields_for_all_questions(self):
        form = SurveyResponseForm(survey=self.survey)

        self.assertEqual(len(form.fields), 3)

        self.assertIn(
            f"question_{self.text_question.pk}",
            form.fields,
        )

        self.assertIn(
            f"question_{self.single_question.pk}",
            form.fields,
        )

        self.assertIn(
            f"question_{self.multiple_question.pk}",
            form.fields,
        )

    def test_form_uses_correct_field_types(self):
        form = SurveyResponseForm(survey=self.survey)

        self.assertIsInstance(
            form.fields[f"question_{self.text_question.pk}"],
            forms.CharField,
        )

        self.assertIsInstance(
            form.fields[f"question_{self.single_question.pk}"],
            forms.ModelChoiceField,
        )

        self.assertIsInstance(
            form.fields[f"question_{self.multiple_question.pk}"],
            forms.ModelMultipleChoiceField,
        )

    def test_valid_responses_are_accepted(self):
        form = SurveyResponseForm(
            data=self.valid_data(),
            survey=self.survey,
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_required_text_question_cannot_be_empty(self):
        data = self.valid_data()

        data[f"question_{self.text_question.pk}"] = ""

        form = SurveyResponseForm(
            data=data,
            survey=self.survey,
        )

        self.assertFalse(form.is_valid())

        self.assertIn(
            f"question_{self.text_question.pk}",
            form.errors,
        )

    def test_required_single_choice_cannot_be_empty(self):
        data = self.valid_data()

        data[f"question_{self.single_question.pk}"] = ""

        form = SurveyResponseForm(
            data=data,
            survey=self.survey,
        )

        self.assertFalse(form.is_valid())

        self.assertIn(
            f"question_{self.single_question.pk}",
            form.errors,
        )

    def test_single_choice_rejects_invalid_option(self):
        invalid_choice = Choice.objects.create(
            text="Unrelated option",
        )

        data = self.valid_data()

        data[f"question_{self.single_question.pk}"] = str(
            invalid_choice.pk
        )

        form = SurveyResponseForm(
            data=data,
            survey=self.survey,
        )

        self.assertFalse(form.is_valid())

        self.assertIn(
            f"question_{self.single_question.pk}",
            form.errors,
        )

    def test_multiple_choice_accepts_multiple_selections(self):
        form = SurveyResponseForm(
            data=self.valid_data(),
            survey=self.survey,
        )

        self.assertTrue(form.is_valid(), form.errors)

        selected = form.cleaned_data[
            f"question_{self.multiple_question.pk}"
        ]

        self.assertEqual(selected.count(), 2)

    def test_multiple_choice_rejects_invalid_option(self):
        invalid_choice = Choice.objects.create(
            text="Unrelated multiple-choice option",
        )

        data = self.valid_data()

        data[f"question_{self.multiple_question.pk}"] = [
            str(self.choice_one.pk),
            str(invalid_choice.pk),
        ]

        form = SurveyResponseForm(
            data=data,
            survey=self.survey,
        )

        self.assertFalse(form.is_valid())

        self.assertIn(
            f"question_{self.multiple_question.pk}",
            form.errors,
        )

    def test_optional_question_can_be_unanswered(self):
        data = self.valid_data()

        data.pop(
            f"question_{self.multiple_question.pk}"
        )

        form = SurveyResponseForm(
            data=data,
            survey=self.survey,
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_form_with_no_questions_has_no_fields(self):
        empty_survey = Survey.objects.create(
            title="Empty Survey",
            topic=self.topic,
            launch_date=timezone.localdate(),
            expiration_date=timezone.localdate() + timedelta(days=7),
        )

        form = SurveyResponseForm(
            survey=empty_survey,
        )

        self.assertEqual(len(form.fields), 0)


class SurveySubmissionServiceTests(TestCase):

    def setUp(self):
        self.topic = Topic.objects.create(
            title="Submission Test Topic",
        )

        self.survey = Survey.objects.create(
            title="Submission Test Survey",
            topic=self.topic,
            launch_date=timezone.localdate(),
            expiration_date=timezone.localdate() + timedelta(days=7),
        )

        self.text_question = Question.objects.create(
            survey=self.survey,
            text="What did you think about this survey?",
            question_type=Question.TEXT,
            is_required=True,
            order=1,
        )

        self.single_question = Question.objects.create(
            survey=self.survey,
            text="How satisfied are you with this survey?",
            question_type=Question.SINGLE_CHOICE,
            is_required=True,
            order=2,
        )

        self.multiple_question = Question.objects.create(
            survey=self.survey,
            text="Which features did you find useful?",
            question_type=Question.MULTIPLE_CHOICE,
            is_required=False,
            order=3,
        )

        self.choice_one = Choice.objects.create(
            text="Very satisfied",
        )

        self.choice_two = Choice.objects.create(
            text="Satisfied",
        )

        self.single_question.choices.add(
            self.choice_one,
            self.choice_two,
        )

        self.multiple_question.choices.add(
            self.choice_one,
            self.choice_two,
        )

    def valid_data(self):
        return {
            f"question_{self.text_question.pk}": "Very useful.",
            f"question_{self.single_question.pk}": str(
                self.choice_one.pk
            ),
            f"question_{self.multiple_question.pk}": [
                str(self.choice_one.pk),
                str(self.choice_two.pk),
            ],
        }

    def valid_form(self):
        return SurveyResponseForm(
            data=self.valid_data(),
            survey=self.survey,
        )

    def test_valid_submission_is_saved(self):
        submission = save_survey_submission(
            survey=self.survey,
            form=self.valid_form(),
        )

        self.assertEqual(
            SurveySubmission.objects.count(),
            1,
        )

        self.assertEqual(
            submission.survey,
            self.survey,
        )

        self.assertEqual(
            submission.answers.count(),
            3,
        )

        self.assertIsNotNone(submission.submitted_at)

    def test_text_answer_is_saved(self):
        submission = save_survey_submission(
            survey=self.survey,
            form=self.valid_form(),
        )

        answer = Answer.objects.get(
            submission=submission,
            question=self.text_question,
        )

        self.assertEqual(
            answer.text_answer,
            "Very useful.",
        )

    def test_single_choice_answer_is_saved(self):
        submission = save_survey_submission(
            survey=self.survey,
            form=self.valid_form(),
        )

        answer = Answer.objects.get(
            submission=submission,
            question=self.single_question,
        )

        self.assertEqual(
            list(answer.selected_choices.all()),
            [self.choice_one],
        )

    def test_multiple_choice_answers_are_saved(self):
        submission = save_survey_submission(
            survey=self.survey,
            form=self.valid_form(),
        )

        answer = Answer.objects.get(
            submission=submission,
            question=self.multiple_question,
        )

        self.assertCountEqual(
            list(answer.selected_choices.all()),
            [self.choice_one, self.choice_two],
        )

    def test_invalid_form_does_not_create_submission(self):
        data = self.valid_data()

        data[f"question_{self.text_question.pk}"] = ""

        form = SurveyResponseForm(
            data=data,
            survey=self.survey,
        )

        with self.assertRaises(ValidationError):
            save_survey_submission(
                survey=self.survey,
                form=form,
            )

        self.assertEqual(
            SurveySubmission.objects.count(),
            0,
        )

        self.assertEqual(
            Answer.objects.count(),
            0,
        )

    def test_future_survey_rejects_submission(self):
        self.survey.launch_date = (
            timezone.localdate() + timedelta(days=2)
        )

        self.survey.save()

        with self.assertRaises(ValidationError):
            save_survey_submission(
                survey=self.survey,
                form=self.valid_form(),
            )

        self.assertEqual(
            SurveySubmission.objects.count(),
            0,
        )

    def test_expired_survey_rejects_submission(self):
        self.survey.launch_date = (
            timezone.localdate() - timedelta(days=10)
        )

        self.survey.expiration_date = (
            timezone.localdate() - timedelta(days=1)
        )

        self.survey.save()

        with self.assertRaises(ValidationError):
            save_survey_submission(
                survey=self.survey,
                form=self.valid_form(),
            )

        self.assertEqual(
            SurveySubmission.objects.count(),
            0,
        )

    def test_form_for_different_survey_is_rejected(self):
        another_survey = Survey.objects.create(
            title="Another Submission Survey",
            topic=self.topic,
            launch_date=timezone.localdate(),
            expiration_date=timezone.localdate() + timedelta(days=7),
        )

        with self.assertRaises(ValidationError):
            save_survey_submission(
                survey=another_survey,
                form=self.valid_form(),
            )

        self.assertEqual(
            SurveySubmission.objects.count(),
            0,
        )

    def test_empty_survey_rejects_submission(self):
        empty_survey = Survey.objects.create(
            title="Empty Submission Survey",
            topic=self.topic,
            launch_date=timezone.localdate(),
            expiration_date=timezone.localdate() + timedelta(days=7),
        )

        form = SurveyResponseForm(
            data={},
            survey=empty_survey,
        )

        with self.assertRaises(ValidationError):
            save_survey_submission(
                survey=empty_survey,
                form=form,
            )

        self.assertEqual(
            SurveySubmission.objects.count(),
            0,
        )

    def test_database_failure_rolls_back_submission(self):
        form = self.valid_form()

        with patch(
            "responses.services.Answer.objects.create",
            side_effect=RuntimeError("Simulated database failure"),
        ):
            with self.assertRaises(RuntimeError):
                save_survey_submission(
                    survey=self.survey,
                    form=form,
                )

        self.assertEqual(
            SurveySubmission.objects.count(),
            0,
        )

        self.assertEqual(
            Answer.objects.count(),
            0,
        )


class SurveyParticipationViewTests(TestCase):

    def setUp(self):
        self.topic = Topic.objects.create(
            title="Participation Test Topic",
        )

        self.survey = Survey.objects.create(
            title="Participation Test Survey",
            topic=self.topic,
            launch_date=timezone.localdate(),
            expiration_date=timezone.localdate() + timedelta(days=7),
        )

        self.text_question = Question.objects.create(
            survey=self.survey,
            text="What did you think about this survey?",
            question_type=Question.TEXT,
            is_required=True,
            order=1,
        )

        self.participation_url = reverse(
            "responses:survey-participate",
            kwargs={"survey_pk": self.survey.pk},
        )

    def test_participation_view_renders_correct_template(self):
        response = self.client.get(
            self.participation_url
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        self.assertTemplateUsed(
            response,
            "responses/survey_participate.html",
        )

    def test_valid_post_creates_submission_and_redirects(self):
        response = self.client.post(
            self.participation_url,
            data={
                f"question_{self.text_question.pk}": "Very useful.",
            },
        )

        self.assertRedirects(
            response,
            reverse(
                "responses:submission-success",
                kwargs={"survey_pk": self.survey.pk},
            ),
        )

        self.assertEqual(
            SurveySubmission.objects.count(),
            1,
        )

        submission = SurveySubmission.objects.get()

        self.assertEqual(
            submission.survey,
            self.survey,
        )

        self.assertIsNone(
            submission.respondent,
        )

        answer = Answer.objects.get(
            submission=submission,
            question=self.text_question,
        )

        self.assertEqual(
            answer.text_answer,
            "Very useful.",
        )

