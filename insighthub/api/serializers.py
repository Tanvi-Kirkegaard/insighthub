from rest_framework import serializers

from surveys.models import Survey


class SurveySerializer(serializers.ModelSerializer):
    """
    Read-only serializer for Survey information.
    """

    class Meta:
        model = Survey

        fields = [
            "id",
            "title",
            "description",
            "topic",
            "launch_date",
            "expiration_date",
            "created_at",
        ]

        read_only_fields = fields