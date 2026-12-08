from django.contrib import admin

from .models import (
    Domain,
    FeedbackAnswer,
    FeedbackQuestion,
    Resident,
    Session,
    Suggestion,
    Technology,
)


# ---- Content the team edits --------------------------------------------

@admin.register(Domain)
class DomainAdmin(admin.ModelAdmin):
    list_display = ["order", "icon", "name", "key"]
    list_display_links = ["name"]
    prepopulated_fields = {"key": ["name"]}


@admin.register(Technology)
class TechnologyAdmin(admin.ModelAdmin):
    list_display = ["name", "domain", "rating", "is_active"]
    list_filter = ["domain", "is_active"]
    search_fields = ["name", "description"]


@admin.register(FeedbackQuestion)
class FeedbackQuestionAdmin(admin.ModelAdmin):
    list_display = ["text", "audience", "kind", "technology", "order", "is_active"]
    list_filter = ["audience", "kind", "technology", "is_active"]


@admin.register(Resident)
class ResidentAdmin(admin.ModelAdmin):
    list_display = ["display_name", "created_at"]
    search_fields = ["display_name"]


# ---- Collected data: viewable, not hand-edited ---------------------------

class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class FeedbackAnswerInline(admin.TabularInline):
    model = FeedbackAnswer
    extra = 0
    can_delete = False
    readonly_fields = ["audience", "question_text", "value_int", "value_text", "answered_at"]
    exclude = ["question", "session"]

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Session)
class SessionAdmin(ReadOnlyAdmin):
    list_display = ["resident", "caregiver", "started_at", "ended_at", "route", "domain"]
    list_filter = ["route", "domain", "resident"]


@admin.register(Suggestion)
class SuggestionAdmin(ReadOnlyAdmin):
    list_display = ["resident", "technology", "status", "created_at", "closed_at"]
    list_filter = ["status", "technology__domain"]
    inlines = [FeedbackAnswerInline]