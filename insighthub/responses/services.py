from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from surveys.models import Question

from .models import SurveySubmission, Answer


@transaction.atomic
def save_survey_submission(*, survey, form, respondent=None):
    """
    Validate and save a Survey submission with all its answers.

    All database changes are committed together or rolled back.
    """

    today = timezone.localdate()

    if not (
        survey.launch_date <= today <= survey.expiration_date
    ):
        raise ValidationError(
            "This survey is not currently available."
        )

    if not form.questions:
        raise ValidationError(
            "This survey does not contain any questions."
        )

    if form.survey.pk != survey.pk:
        raise ValidationError(
            "The response form belongs to a different survey."
        )

    if not form.is_valid():
        raise ValidationError(
            "Please correct the invalid survey responses."
        )

    submission = SurveySubmission.objects.create(
        survey=survey,
        respondent=respondent,
    )

    for question in form.questions:
        field_name = f"question_{question.pk}"

        value = form.cleaned_data.get(field_name)

        if question.question_type == Question.TEXT:
            if not value:
                continue

            Answer.objects.create(
                submission=submission,
                question=question,
                text_answer=value,
            )

        elif question.question_type == Question.SINGLE_CHOICE:
            if value is None:
                continue

            answer = Answer.objects.create(
                submission=submission,
                question=question,
            )

            answer.selected_choices.add(value)

        elif question.question_type == Question.MULTIPLE_CHOICE:
            if not value:
                continue

            answer = Answer.objects.create(
                submission=submission,
                question=question,
            )

            answer.selected_choices.set(value)

    return submission
