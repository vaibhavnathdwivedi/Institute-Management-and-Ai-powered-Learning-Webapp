from django.contrib import admin
from .models import CompetitionQuestion, CompetitionSession, CompetitionAttempt
from .forms import CompetitionQuestionForm  # ✅ import the custom form


@admin.register(CompetitionQuestion)
class CompetitionQuestionAdmin(admin.ModelAdmin):
    form = CompetitionQuestionForm  # ✅ tell admin to use your form

    list_display = (
        "id",
        "competition_name",
        "subject",
        "topic",
        "question_type",
        "difficulty",
        "created_by",
        "created_at",
    )
    list_filter = ("competition_name", "question_type", "difficulty")
    search_fields = ("text", "subject", "topic", "subtopic")

    class Media:
        js = ("competitionhub/js/fix_numeric_question.js",)  # ✅ load your script

@admin.register(CompetitionSession)
class CompetitionSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "student", "competition_name", "subject", "topic", "started_at", "completed_at", "total_questions", "correct_count")
    list_filter = ("competition_name",)

@admin.register(CompetitionAttempt)
class CompetitionAttemptAdmin(admin.ModelAdmin):
    list_display = ("id", "session", "question", "selected_option", "is_correct", "time_taken_sec", "created_at")
