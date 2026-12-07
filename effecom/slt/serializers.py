from django.conf import settings
from rest_framework import serializers


class SignTranslationRequestSerializer(serializers.Serializer):
    text = serializers.CharField(
        trim_whitespace=True,
        max_length=settings.SUNBIRD_MAX_TEXT_LENGTH,
    )
    source_language = serializers.ChoiceField(choices=("eng", "lug"))
    target_language = serializers.ChoiceField(
        choices=("usl",),
        default="usl",
    )
