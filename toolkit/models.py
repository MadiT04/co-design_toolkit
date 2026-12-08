from django.conf import settings
from django.db import models, transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


# --------------------------------------------------------------------------
# Content the team manages in the admin panel
# --------------------------------------------------------------------------

class Domain(models.Model):
    """One of the six life domains (financial, daily structure, ...)."""

    key = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255, blank=True)
    icon = models.CharField(max_length=8, blank=True, help_text="An emoji for now.")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.name


class Technology(models.Model):
    """A social technology the team has reviewed and rated."""

    domain = models.ForeignKey(Domain, on_delete=models.PROTECT, related_name="technologies")
    name = models.CharField(max_length=100)
    description = models.TextField()
    rating = models.DecimalField(
        max_digits=2, decimal_places=1, help_text="Team rating, 0.0 to 5.0."
    )
    link = models.URLField(blank=True)
    is_active = models.BooleanField(default=True, help_text="Untick to hide it without deleting.")

    class Meta:
        ordering = ["domain", "-rating", "name"]
        verbose_name_plural = "technologies"

    def __str__(self):
        return f"{self.name} ({self.domain})"


class FeedbackQuestion(models.Model):
    """A question on the resident or caregiver feedback form.

    technology empty  -> general question, asked for every technology.
    technology filled -> only asked for that technology.
    """

    class Audience(models.TextChoices):
        RESIDENT = "resident", _("Resident")
        CAREGIVER = "caregiver", _("Caregiver")

    class Kind(models.TextChoices):
        SMILEY = "smiley", _("Smiley scale (1-5)")
        TEXT = "text", _("Free text")
        YES_NO = "yes_no", _("Yes / no")

    audience = models.CharField(max_length=10, choices=Audience.choices)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    text = models.CharField(max_length=255)
    technology = models.ForeignKey(
        Technology, null=True, blank=True, on_delete=models.CASCADE, related_name="questions"
    )
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["audience", "order"]

    def __str__(self):
        scope = self.technology.name if self.technology else "general"
        return f"[{self.audience} / {scope}] {self.text}"


# --------------------------------------------------------------------------
# People
# --------------------------------------------------------------------------

class Resident(models.Model):
    # Prototype: first name / nickname only, no personal data beyond that.
    display_name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["display_name"]

    def __str__(self):
        return self.display_name

    def open_suggestion(self):
        """The technology waiting for feedback, or None."""
        return self.suggestions.filter(status=Suggestion.Status.OPEN).first()


# --------------------------------------------------------------------------
# What happens during use (the collected data)
# --------------------------------------------------------------------------

class Session(models.Model):
    """One sitting: caregiver starts it, resident takes over, caregiver ends it."""

    class Route(models.TextChoices):
        FEEDBACK = "feedback", _("Gave feedback")
        NEW = "new", _("Explored something new")

    resident = models.ForeignKey(Resident, on_delete=models.CASCADE, related_name="sessions")
    caregiver = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sessions"
    )
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    route = models.CharField(max_length=10, choices=Route.choices, blank=True)
    domain = models.ForeignKey(Domain, null=True, blank=True, on_delete=models.PROTECT)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.resident} - {self.started_at:%Y-%m-%d %H:%M}"

    def end(self):
        if self.ended_at is None:
            self.ended_at = timezone.now()
            self.save(update_fields=["ended_at"])


class Suggestion(models.Model):
    """A technology a resident chose to try.

    Replaces the old true/false flag: the resident has an open suggestion
    exactly when a row with status OPEN exists. At most one can be open.
    """

    class Status(models.TextChoices):
        OPEN = "open", _("Waiting for feedback")
        DONE = "done", _("Feedback given")
        SKIPPED = "skipped", _("Replaced by a new choice before feedback")

    resident = models.ForeignKey(Resident, on_delete=models.CASCADE, related_name="suggestions")
    technology = models.ForeignKey(Technology, on_delete=models.PROTECT)
    chosen_in = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="suggestions")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["resident"],
                condition=Q(status="open"),
                name="one_open_suggestion_per_resident",
            )
        ]

    def __str__(self):
        return f"{self.resident}: {self.technology.name} ({self.status})"

    @classmethod
    @transaction.atomic
    def choose(cls, session, technology):
        """Record a new choice; an older open one is closed as SKIPPED."""
        now = timezone.now()
        cls.objects.filter(resident=session.resident, status=cls.Status.OPEN).update(
            status=cls.Status.SKIPPED, closed_at=now
        )
        return cls.objects.create(
            resident=session.resident, technology=technology, chosen_in=session
        )

    def close(self):
        self.status = self.Status.DONE
        self.closed_at = timezone.now()
        self.save(update_fields=["status", "closed_at"])


class FeedbackAnswer(models.Model):
    suggestion = models.ForeignKey(Suggestion, on_delete=models.CASCADE, related_name="answers")
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(FeedbackQuestion, on_delete=models.PROTECT)
    # Copied from the question so the answer stays readable if the question is edited later.
    question_text = models.CharField(max_length=255)
    audience = models.CharField(max_length=10, choices=FeedbackQuestion.Audience.choices)
    value_int = models.SmallIntegerField(null=True, blank=True)  # smiley 1-5, yes=1 / no=0
    value_text = models.TextField(blank=True)
    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["answered_at"]