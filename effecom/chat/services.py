from django.conf import settings

from account.models import Activity
from effecom.sunbird import SunbirdError, post_chat_completion

from .models import ChatMessage


CHAT_HISTORY_LIMIT = 20


def send_chat_message(conversation, user, content):
    user_message = ChatMessage.objects.create(
        conversation=conversation,
        role=ChatMessage.Role.USER,
        content=content,
        status=ChatMessage.Status.COMPLETED,
    )

    history = list(
        conversation.messages.exclude(status=ChatMessage.Status.FAILED)
        .exclude(role=ChatMessage.Role.SYSTEM)
        .order_by("-created_at")[:CHAT_HISTORY_LIMIT]
    )
    history.reverse()
    payload = {
        "model": getattr(settings, "SUNBIRD_CHAT_MODEL", "sunflower-9b"),
        "messages": [
            {"role": message.role, "content": message.content}
            for message in history
        ],
        "temperature": getattr(settings, "SUNBIRD_CHAT_TEMPERATURE", 0.1),
    }

    try:
        result = post_chat_completion(
            payload,
            timeout=(
                settings.SUNBIRD_CONNECT_TIMEOUT_SECONDS,
                getattr(settings, "SUNBIRD_CHAT_TIMEOUT_SECONDS", 120),
            ),
        )
        choices = result.get("choices")
        if not isinstance(choices, list) or not choices:
            raise SunbirdError(
                "Sunbird returned an invalid chat response.",
                code="upstream_invalid_response",
            )
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        if not isinstance(message, dict) or not isinstance(message.get("content"), str):
            raise SunbirdError(
                "Sunbird returned an invalid chat response.",
                code="upstream_invalid_response",
            )

        assistant_content = message["content"].strip()
        if not assistant_content:
            raise SunbirdError(
                "Sunbird returned an empty chat response.",
                code="upstream_invalid_response",
            )
        assistant_message = ChatMessage.objects.create(
            conversation=conversation,
            role=ChatMessage.Role.ASSISTANT,
            content=assistant_content,
            status=ChatMessage.Status.COMPLETED,
            provider_metadata={
                "model": result.get("model"),
                "usage": result.get("usage"),
            },
        )
    except SunbirdError:
        assistant_message = ChatMessage.objects.create(
            conversation=conversation,
            role=ChatMessage.Role.ASSISTANT,
            content="The assistant could not complete this response.",
            status=ChatMessage.Status.FAILED,
        )
        conversation.save(update_fields=("updated_at",))
        raise

    if conversation.title == "New chat":
        proposed_title = " ".join(content.split())
        conversation.title = (
            proposed_title[:117] + "..."
            if len(proposed_title) > 120
            else proposed_title
        )
        conversation.save(update_fields=("title", "updated_at"))
    else:
        conversation.save(update_fields=("updated_at",))

    Activity.objects.create(
        user=user,
        tool=Activity.Tool.CHAT,
        text=content,
        language="",
        voice="",
        source_language="",
        target_language="",
        result={"assistant": assistant_content},
    )
    return user_message, assistant_message
