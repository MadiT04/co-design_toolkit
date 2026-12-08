from django import forms
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_POST

from .models import Resident, Session
from .modes import (
    caregiver_required,
    clear_active_session,
    enter_resident_mode,
    get_active_session,
    leave_resident_mode,
    resident_required,
)


# --------------------------------------------------------------------------
# Caregiver screens
# --------------------------------------------------------------------------

@caregiver_required
def account(request):
    return render(request, "toolkit/account.html", {"residents": Resident.objects.all()})


@caregiver_required
@require_POST
def start_session(request):
    resident = get_object_or_404(Resident, pk=request.POST.get("resident"))

    # A session left unfinished (browser closed, etc.) is ended, not resumed.
    old = get_active_session(request)
    if old:
        old.end()

    session = Session.objects.create(resident=resident, caregiver=request.user)
    enter_resident_mode(request, session)
    return redirect("handover")


# --------------------------------------------------------------------------
# Resident screens (shared screen, resident is holding it)
# --------------------------------------------------------------------------

@resident_required
def handover(request, session):
    return render(request, "toolkit/resident/handover.html", {"session": session})


@resident_required
def resident_home(request, session):
    """'What would you like to do today?'  This is the resident-chosen routing."""
    open_suggestion = session.resident.open_suggestion()
    if open_suggestion is None:
        # Nothing to give feedback on, so there is no choice to make.
        return redirect("resident_domains")
    return render(
        request,
        "toolkit/resident/home.html",
        {"session": session, "open_suggestion": open_suggestion},
    )


@resident_required
def resident_domains(request, session):
    return render(request, "toolkit/resident/coming_next.html", {"what": _("Choose a domain")})


@resident_required
def resident_feedback(request, session):
    return render(request, "toolkit/resident/coming_next.html", {"what": _("Your feedback")})


# --------------------------------------------------------------------------
# Back to the caregiver
# --------------------------------------------------------------------------

class PasswordForm(forms.Form):
    password = forms.CharField(label=_("Password"), widget=forms.PasswordInput)

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not self.user.check_password(password):
            raise forms.ValidationError(_("That password is not correct."))
        return password


@resident_required
def resident_exit(request, session):
    form = PasswordForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        leave_resident_mode(request)
        # TODO (next step): go to the caregiver feedback form when the resident
        # gave feedback in this session, and end the session after that.
        session.end()
        clear_active_session(request)
        return redirect("account")
    return render(request, "toolkit/resident/exit.html", {"form": form, "session": session})