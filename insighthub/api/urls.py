from django.urls import include, path

from rest_framework.routers import DefaultRouter

from .views import SurveyViewSet


app_name = "api"

router = DefaultRouter()

router.register(
    "surveys",
    SurveyViewSet,
    basename="survey",
)

urlpatterns = [
    path("", include(router.urls)),
]

