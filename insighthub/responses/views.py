from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.views.generic import FormView, TemplateView

from surveys.models import Survey

from .forms import SurveyResponseForm
from .services import save_survey_submission


class SurveyParticipationView(FormView):
    """
    Display a Survey questionnaire and process participant responses.
    """

    template_name = "responses/survey_participate.html"
    form_class = SurveyResponseForm

    def dispatch(self, request, *args, **kwargs):
        self.survey = get_object_or_404(
            Survey,
            pk=kwargs["survey_pk"],
        )

        today = timezone.localdate()

        if not (
            self.survey.launch_date
            <= today
            <= self.survey.expiration_date
        ):
            raise Http404(
                "This survey is not currently available."
            )

        if not self.survey.questions.exists():
            raise Http404(
                "This survey does not contain any questions."
            )

        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["survey"] = self.survey
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["survey"] = self.survey
        return context

    def form_valid(self, form):
        respondent = (
            self.request.user
            if self.request.user.is_authenticated
            else None
        )

        try:
            self.submission = save_survey_submission(
                survey=self.survey,
                form=form,
                respondent=respondent,
            )

        except ValidationError as exc:
            for message in exc.messages:
                form.add_error(None, message)

            return self.form_invalid(form)

        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            "responses:submission-success",
            kwargs={"survey_pk": self.survey.pk},
        )


class SurveySubmissionSuccessView(TemplateView):
    """
    Display confirmation after a Survey submission.
    """

    template_name = "responses/submission_success.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context["survey"] = get_object_or_404(
            Survey,
            pk=self.kwargs["survey_pk"],
        )

        return context

