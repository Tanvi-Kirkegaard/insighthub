from django.conf import settings
from django.db import models

from surveys.models import Survey, Question, Choice


class SurveySubmission(models.Model):
    survey = models.ForeignKey(
        Survey,
        on_delete=models.CASCADE,
        related_name="submissions",
    )

    respondent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="survey_submissions",
    )

    submitted_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"Submission {self.pk} for {self.survey.title}"


class Answer(models.Model):
    submission = models.ForeignKey(
        SurveySubmission,
        on_delete=models.CASCADE,
        related_name="answers",
    )

    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="answers",
    )

    text_answer = models.TextField(
        blank=True
    )

    selected_choices = models.ManyToManyField(
        Choice,
        blank=True,
        related_name="answers",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["submission", "question"],
                name="unique_answer_per_submission_question",
            ),
        ]

    def __str__(self):
        return f"Answer to {self.question.text}"