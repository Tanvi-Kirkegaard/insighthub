from django.urls import path

from .views import (
    SurveyParticipationView,
    SurveySubmissionSuccessView,
)


app_name = "responses"

urlpatterns = [
    path(
        "surveys/<int:survey_pk>/participate/",
        SurveyParticipationView.as_view(),
        name="survey-participate",
    ),
    path(
        "surveys/<int:survey_pk>/success/",
        SurveySubmissionSuccessView.as_view(),
        name="submission-success",
    ),
]

