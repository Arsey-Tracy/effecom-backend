from rest_framework import exceptions

from .api import AccountWorkspaceRequired
from .models import GuestSession

ACCOUNT_AUDIENCE = "account"
GUEST_AUDIENCE = "guest"


def requested_audience(request):
    audience = request.headers.get("X-Effecom-Audience", "").strip().lower()
    if audience not in {"", GUEST_AUDIENCE, ACCOUNT_AUDIENCE}:
        raise exceptions.ValidationError(
            {"audience": "Choose 'guest' or 'account'."}
        )
    return audience


def authenticated_user(request):
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        return user
    return None


def current_guest_session(request):
    auth = getattr(request, "auth", None)
    if isinstance(auth, GuestSession):
        return auth
    return None


def resolve_tool_owner(request):
    """Return the user or guest that owns a tool request.

    An account audience never falls back to a guest session. A guest audience
    never writes a record for a signed-in user. Calls without an audience keep
    the previous owner lookup so existing clients keep working.
    """
    audience = requested_audience(request)
    user = authenticated_user(request)
    guest = current_guest_session(request)

    if audience == ACCOUNT_AUDIENCE:
        if user is None:
            raise exceptions.NotAuthenticated(
                "Sign in to use the account workspace."
            )
        return user

    if audience == GUEST_AUDIENCE:
        if user is not None:
            raise AccountWorkspaceRequired()
        if guest is None:
            raise exceptions.NotAuthenticated(
                "Start a guest session before using this tool."
            )
        return guest

    if user is not None:
        return user
    return guest
