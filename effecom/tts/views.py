from rest_framework import exceptions
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from account.models import Activity
from effecom.sunbird import SunbirdError, post_task
from translation.api import AccountWorkspaceRequired, QuotaExceeded
from translation.audience import resolve_tool_owner
from translation.models import GuestSession

from .serializers import TextToSpeechRequestSerializer
from .services import (
    estimate_speech_seconds,
    release_guest_speech,
    reserve_guest_speech,
)


class TextToSpeechView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = TextToSpeechRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            owner = resolve_tool_owner(request)
        except AccountWorkspaceRequired as exc:
            return Response(
                {
                    "error": {
                        "code": exc.default_code,
                        "message": str(exc.detail),
                    }
                },
                status=exc.status_code,
            )
        except exceptions.NotAuthenticated as exc:
            return Response(
                {
                    "error": {
                        "code": "not_authenticated",
                        "message": str(exc.detail),
                    }
                },
                status=401,
            )

        if owner is None:
            return Response(
                {
                    "error": {
                        "code": "not_authenticated",
                        "message": "Start a guest session before using this tool.",
                    }
                },
                status=401,
            )

        guest_id = None
        speech_seconds = 0
        if isinstance(owner, GuestSession):
            speech_seconds = estimate_speech_seconds(
                serializer.validated_data["text"]
            )
            try:
                guest_id = reserve_guest_speech(owner, speech_seconds)
            except QuotaExceeded as exc:
                return Response(
                    {
                        "error": {
                            "code": exc.api_code,
                            "message": str(exc.detail),
                        }
                    },
                    status=exc.status_code,
                )

        payload = {
            **serializer.validated_data,
            "response_mode": "url",
        }
        try:
            result = post_task("/tasks/audio/speech", payload)
        except SunbirdError as exc:
            if guest_id is not None:
                release_guest_speech(guest_id, speech_seconds)
            response = Response({"error": str(exc)}, status=exc.status_code)
            if exc.retry_after:
                response["Retry-After"] = exc.retry_after
            return response

        if getattr(owner, "is_authenticated", False):
            Activity.objects.create(
                user=owner,
                tool=Activity.Tool.TTS,
                text=serializer.validated_data["text"],
                language=serializer.validated_data["language"],
                voice=serializer.validated_data["voice"],
                result=result,
            )

        return Response(result)
