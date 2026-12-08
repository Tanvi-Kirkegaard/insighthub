from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import Survey


class SurveyOwnerOrManagerMixin(LoginRequiredMixin):

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        survey = self.get_object()

        is_owner = survey.owner_id == request.user.pk

        is_manager = request.user.groups.filter(
            name="Survey Managers"
        ).exists()

        if not (
            is_owner
            or is_manager
            or request.user.is_superuser
        ):
            raise PermissionDenied

        return super().dispatch(request, *args, **kwargs)


class QuestionOwnerOrManagerMixin(LoginRequiredMixin):

    def get_parent_survey(self):
        if "survey_pk" in self.kwargs:
            return get_object_or_404(
                Survey,
                pk=self.kwargs["survey_pk"],
            )

        question = self.get_object()
        return question.survey

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        survey = self.get_parent_survey()

        is_owner = survey.owner_id == request.user.pk

        is_manager = request.user.groups.filter(
            name="Survey Managers"
        ).exists()

        is_collaborator = survey.collaborators.filter(
            pk=request.user.pk
        ).exists()

        if not (
            is_owner
            or is_manager
            or is_collaborator
            or request.user.is_superuser
        ):
            raise PermissionDenied

        if survey.launch_date <= timezone.localdate():
            raise PermissionDenied(
                "Questions cannot be modified after the survey has launched."
            )

        return super().dispatch(request, *args, **kwargs)