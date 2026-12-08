from django.contrib import admin

from .models import Survey, Choice


@admin.register(Survey)
class SurveyAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "topic",
        "owner",
        "launch_date",
        "expiration_date",
    )

    list_filter = (
        "topic",
        "launch_date",
        "expiration_date",
    )

    search_fields = (
        "title",
        "description",
    )


@admin.register(Choice)
class ChoiceAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "text",
    )

    search_fields = (
        "text",
    )