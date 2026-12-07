from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from translation.api import V1APIView
from translation.permissions import GuestBurstThrottle

from .serializers import SignTranslationRequestSerializer


class SignTranslationStatusView(V1APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response(
            {
                "feature": "text_to_usl_signing",
                "status": "under_development",
                "source_languages": [
                    {"code": "eng", "name": "English"},
                    {"code": "lug", "name": "Luganda"},
                ],
                "target_language": {
                    "code": "usl",
                    "name": "Uganda Sign Language",
                },
                "model_available": False,
            }
        )


class SignTranslationView(V1APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [GuestBurstThrottle]

    def post(self, request):
        serializer = SignTranslationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            {
                "error": {
                    "code": "sign_model_unavailable",
                    "message": (
                        "Text-to-USL signing is under development; "
                        "no signing model is configured."
                    ),
                    "details": {"status": "under_development"},
                }
            },
            status=503,
        )
