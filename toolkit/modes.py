"""Caregiver mode vs. resident mode on the shared screen.

The mode lives in the browser session (Django's request.session), so it
survives page reloads. Resident mode is only left by re-entering the
caregiver's password (see views.resident_exit).
"""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect

from .models import Session

RESIDENT_MODE_KEY = "resident_mode"
ACTIVE_SESSION_KEY = "active_session_id"


def enter_resident_mode(request, session):
    request.session[ACTIVE_SESSION_KEY] = session.pk
    request.session[RESIDENT_MODE_KEY] = True


def leave_resident_mode(request):
    request.session[RESIDENT_MODE_KEY] = False


def clear_active_session(request):
    request.session.pop(ACTIVE_SESSION_KEY, None)
    request.session.pop(RESIDENT_MODE_KEY, None)


def in_resident_mode(request):
    return bool(request.session.get(RESIDENT_MODE_KEY))


def get_active_session(request):
    pk = request.session.get(ACTIVE_SESSION_KEY)
    if pk is None:
        return None
    return (
        Session.objects.select_related("resident")
        .filter(pk=pk, caregiver=request.user, ended_at__isnull=True)
        .first()
    )


def caregiver_required(view):
    """Logged in, and NOT in resident mode. Residents get sent back to their screens."""

    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if in_resident_mode(request):
            return redirect("resident_home")
        return view(request, *args, **kwargs)

    return wrapper


def resident_required(view):
    """Logged in, in resident mode, with a running session. Passes the session in."""

    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        session = get_active_session(request)
        if not in_resident_mode(request) or session is None:
            clear_active_session(request)
            return redirect("account")
        return view(request, session, *args, **kwargs)

    return wrapper