from django.conf import settings
from django.db import transaction
from django.utils import timezone

from translation.api import QuotaExceeded
from translation.models import GuestSession


def estimate_speech_seconds(text):
    return max(1, (len(text) + 13) // 14)


def reserve_guest_speech(guest_session, speech_seconds):
    with transaction.atomic():
        guest = GuestSession.objects.select_for_update().get(pk=guest_session.pk)
        if guest.expires_at <= timezone.now():
            raise QuotaExceeded(
                api_code="guest_session_expired",
                detail="Guest session expired. Start a new trial session.",
            )
        if (
            guest.audio_seconds_used + speech_seconds
            > settings.GUEST_LIMITS["audio_seconds"]
        ):
            raise QuotaExceeded(
                api_code="audio_quota_exceeded",
                detail="Guest audio duration limit reached.",
            )
        guest.audio_seconds_used += speech_seconds
        guest.save(update_fields=("audio_seconds_used",))
        return guest.pk


def release_guest_speech(guest_id, speech_seconds):
    with transaction.atomic():
        guest = GuestSession.objects.select_for_update().get(pk=guest_id)
        guest.audio_seconds_used = max(0, guest.audio_seconds_used - speech_seconds)
        guest.save(update_fields=("audio_seconds_used",))
