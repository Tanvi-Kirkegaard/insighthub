from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied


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