from django.urls import path

from .views import (
    ChatConversationDetailView,
    ChatConversationListCreateView,
    ChatMessageListCreateView,
)

urlpatterns = [
    path(
        "conversations/",
        ChatConversationListCreateView.as_view(),
        name="chat-conversation-list",
    ),
    path(
        "conversations/<uuid:pk>/",
        ChatConversationDetailView.as_view(),
        name="chat-conversation-detail",
    ),
    path(
        "conversations/<uuid:pk>/messages/",
        ChatMessageListCreateView.as_view(),
        name="chat-message-list",
    ),
]
