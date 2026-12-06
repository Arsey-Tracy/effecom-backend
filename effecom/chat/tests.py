from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from effecom.sunbird import SunbirdError

from .models import ChatConversation, ChatMessage


class ChatApiTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="chat@example.com",
            email="chat@example.com",
            password="secure-chat-password-239!",
        )
        self.other_user = get_user_model().objects.create_user(
            username="other-chat@example.com",
            email="other-chat@example.com",
            password="secure-chat-password-239!",
        )
        self.client.force_authenticate(self.user)

    def test_guest_cannot_access_chat(self):
        self.client.force_authenticate(user=None)
        response = self.client.get("/api/v1/chat/conversations/")
        self.assertIn(response.status_code, (401, 403))

    def test_create_list_and_delete_conversation(self):
        created = self.client.post(
            "/api/v1/chat/conversations/",
            {"title": "Luganda help"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        conversation_id = created.data["id"]

        listed = self.client.get("/api/v1/chat/conversations/")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.data["results"]), 1)
        self.assertEqual(listed.data["results"][0]["title"], "Luganda help")

        deleted = self.client.delete(
            f"/api/v1/chat/conversations/{conversation_id}/"
        )
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(
            ChatConversation.objects.filter(pk=conversation_id).exists()
        )

    def test_conversations_are_scoped_to_owner(self):
        own = ChatConversation.objects.create(
            user=self.user,
            title="Private",
        )
        other = ChatConversation.objects.create(
            user=self.other_user,
            title="Other",
        )

        own_response = self.client.get(
            f"/api/v1/chat/conversations/{own.pk}/"
        )
        other_response = self.client.get(
            f"/api/v1/chat/conversations/{other.pk}/"
        )

        self.assertEqual(own_response.status_code, 200)
        self.assertEqual(other_response.status_code, 404)

    @patch("chat.services.post_chat_completion")
    def test_send_message_calls_unified_chat_endpoint_and_saves_reply(
        self,
        post_chat_completion,
    ):
        post_chat_completion.return_value = {
            "model": "sunflower-9b",
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Oli otya!",
                    }
                }
            ],
            "usage": {"total_tokens": 12},
        }
        conversation = ChatConversation.objects.create(
            user=self.user,
            title="New chat",
        )

        response = self.client.post(
            f"/api/v1/chat/conversations/{conversation.pk}/messages/",
            {"content": "Hello, how are you?"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["assistant_message"]["content"], "Oli otya!")
        payload = post_chat_completion.call_args.args[0]
        self.assertEqual(payload["model"], "sunflower-9b")
        self.assertEqual(payload["messages"][-1]["content"], "Hello, how are you?")
        self.assertEqual(
            ChatMessage.objects.filter(conversation=conversation).count(),
            2,
        )

        conversation.refresh_from_db()
        self.assertEqual(conversation.title, "Hello, how are you?")

    @patch("chat.services.post_chat_completion")
    def test_provider_failure_is_returned_and_saved(
        self,
        post_chat_completion,
    ):
        post_chat_completion.side_effect = SunbirdError(
            "Sunbird request timed out.",
            status_code=504,
            code="upstream_timeout",
        )
        conversation = ChatConversation.objects.create(
            user=self.user,
            title="Failure test",
        )

        response = self.client.post(
            f"/api/v1/chat/conversations/{conversation.pk}/messages/",
            {"content": "Please respond"},
            format="json",
        )

        self.assertEqual(response.status_code, 504)
        self.assertEqual(
            response.data["error"]["code"],
            "upstream_timeout",
        )
        failed = ChatMessage.objects.get(
            conversation=conversation,
            role=ChatMessage.Role.ASSISTANT,
        )
        self.assertEqual(failed.status, ChatMessage.Status.FAILED)
