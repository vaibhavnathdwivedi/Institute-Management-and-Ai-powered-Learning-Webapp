from django.contrib import admin
from .models import Question, PracticeSession, PracticeAttempt

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ["short_text", "standard", "subject", "topic", "subtopic", "difficulty", "created_by", "created_at"]
    list_filter = ["standard", "subject", "topic", "subtopic", "difficulty", "created_by"]
    search_fields = ["text", "option_a", "option_b", "option_c", "option_d", "explanation"]

    def short_text(self, obj):
        return (obj.text[:80] + '...') if len(obj.text) > 80 else obj.text

@admin.register(PracticeSession)
class PracticeSessionAdmin(admin.ModelAdmin):
    list_display = ["student", "standard", "subject", "topic", "subtopic", "started_at", "completed_at", "correct_count", "total_questions"]
    list_filter = ["standard", "subject", "topic", "subtopic", "started_at", "completed_at"]

@admin.register(PracticeAttempt)
class PracticeAttemptAdmin(admin.ModelAdmin):
    list_display = ["session", "question", "selected_option", "is_correct", "time_taken_sec", "created_at"]
    list_filter = ["is_correct", "created_at", "session__standard", "session__subject"]
