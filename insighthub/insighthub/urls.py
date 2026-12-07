"""
URL configuration for the InsightHub project.
"""

from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("", include("core.urls")),
    path("admin/", admin.site.urls),
    path("catalogue/", include("catalogue.urls")),
    path("surveys/", include("surveys.urls")),
    path("accounts/", include("accounts.urls")),
    path("responses/", include("responses.urls")),
    path("api/v1/", include("api.urls")),
]

