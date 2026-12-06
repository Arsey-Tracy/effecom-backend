from rest_framework import exceptions
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from effecom.sunbird import SunbirdError

from .models import ChatConversation
from .serializers import (
    ChatConversationCreateSerializer,
    ChatConversationSerializer,
    ChatConversationUpdateSerializer,
    ChatMessageSerializer,
    ChatSendMessageSerializer,
)
from .services import send_chat_message


class ChatV1APIView(APIView):
    permission_classes = [IsAuthenticated]

    def handle_exception(self, exc):
        if isinstance(exc, SunbirdError):
            response = Response(status=exc.status_code)
        else:
            response = super().handle_exception(exc)

        if isinstance(exc, exceptions.NotAuthenticated):
            code = "not_authenticated"
            message = str(exc.detail)
            details = {}
        elif isinstance(exc, exceptions.ValidationError):
            code = "validation_error"
            message = "Request validation failed."
            details = response.data
        elif isinstance(exc, exceptions.PermissionDenied):
            code = "permission_denied"
            message = str(exc.detail)
            details = {}
        elif isinstance(exc, SunbirdError):
            code = exc.code or "upstream_unavailable"
            message = str(exc)
            details = {}
        else:
            code = getattr(exc, "default_code", "request_failed")
            message = "The request could not be completed."
            details = response.data if response.status_code < 500 else {}

        response.data = {
            "error": {
                "code": code,
                "message": message,
                "details": details,
            }
        }
        if isinstance(exc, SunbirdError) and exc.retry_after:
            response["Retry-After"] = exc.retry_after
        return response


class ChatConversationPagination(PageNumberPagination):
    page_size = 30


class ChatConversationListCreateView(ChatV1APIView):
    def get(self, request):
        conversations = ChatConversation.objects.filter(
            user=request.user,
            is_archived=False,
        )
        paginator = ChatConversationPagination()
        page = paginator.paginate_queryset(conversations, request, view=self)
        return paginator.get_paginated_response(
            ChatConversationSerializer(page, many=True).data
        )

    def post(self, request):
        serializer = ChatConversationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        conversation = ChatConversation.objects.create(
            user=request.user,
            title=serializer.validated_data["title"],
        )
        return Response(ChatConversationSerializer(conversation).data, status=201)


class ChatConversationDetailView(ChatV1APIView):
    def get_object(self, request, pk):
        try:
            return ChatConversation.objects.get(pk=pk, user=request.user)
        except ChatConversation.DoesNotExist:
            raise exceptions.NotFound("Conversation not found.")

    def get(self, request, pk):
        conversation = self.get_object(request, pk)
        return Response(
            {
                "conversation": ChatConversationSerializer(conversation).data,
                "messages": ChatMessageSerializer(
                    conversation.messages.all(),
                    many=True,
                ).data,
            }
        )

    def patch(self, request, pk):
        conversation = self.get_object(request, pk)
        serializer = ChatConversationUpdateSerializer(
            conversation,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(ChatConversationSerializer(conversation).data)

    def delete(self, request, pk):
        conversation = self.get_object(request, pk)
        conversation.delete()
        return Response(status=204)


class ChatMessageListCreateView(ChatV1APIView):
    def get_conversation(self, request, pk):
        try:
            return ChatConversation.objects.get(pk=pk, user=request.user)
        except ChatConversation.DoesNotExist:
            raise exceptions.NotFound("Conversation not found.")

    def get(self, request, pk):
        conversation = self.get_conversation(request, pk)
        return Response(
            ChatMessageSerializer(conversation.messages.all(), many=True).data
        )

    def post(self, request, pk):
        conversation = self.get_conversation(request, pk)
        serializer = ChatSendMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user_message, assistant_message = send_chat_message(
            conversation,
            request.user,
            serializer.validated_data["content"],
        )
        return Response(
            {
                "user_message": ChatMessageSerializer(user_message).data,
                "assistant_message": ChatMessageSerializer(assistant_message).data,
            },
            status=201,
        )
