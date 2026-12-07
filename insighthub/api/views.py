from django.utils import timezone

from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from surveys.models import Survey

from .serializers import SurveySerializer


class SurveyViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only API for surveys currently open
    for participation.
    """

    serializer_class = SurveySerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        today = timezone.localdate()

        return Survey.objects.filter(
            launch_date__lte=today,
            expiration_date__gte=today,
            questions__isnull=False,
        ).distinct().order_by("id")

