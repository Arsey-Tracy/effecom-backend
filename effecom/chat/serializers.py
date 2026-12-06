from django.conf import settings
from rest_framework import serializers

from .models import ChatConversation, ChatMessage


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = ("id", "role", "content", "status", "created_at")
        read_only_fields = fields


class ChatConversationSerializer(serializers.ModelSerializer):
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = ChatConversation
        fields = (
            "id",
            "title",
            "is_archived",
            "last_message",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "last_message", "created_at", "updated_at")

    def get_last_message(self, conversation):
        message = conversation.messages.last()
        if message is None:
            return None
        return ChatMessageSerializer(message).data


class ChatConversationCreateSerializer(serializers.Serializer):
    title = serializers.CharField(
        required=False,
        default="New chat",
        trim_whitespace=True,
        max_length=120,
    )


class ChatConversationUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatConversation
        fields = ("title", "is_archived")

    def validate_title(self, value):
        title = value.strip()
        if not title:
            raise serializers.ValidationError("Enter a conversation title.")
        return title


class ChatSendMessageSerializer(serializers.Serializer):
    content = serializers.CharField(
        trim_whitespace=True,
        max_length=getattr(settings, "SUNBIRD_CHAT_MAX_MESSAGE_LENGTH", 4000),
    )
