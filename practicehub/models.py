from django.conf import settings
from django.db import models
from django.utils import timezone

class Question(models.Model):
    STANDARD_CHOICES = [(str(i), f"Standard {i}") for i in range(1, 13)]

    standard = models.CharField(max_length=2, choices=STANDARD_CHOICES)
    subject = models.CharField(max_length=100)
    topic = models.CharField(max_length=150)
    subtopic = models.CharField(max_length=150, blank=True, null=True)

    DIFFICULTY_CHOICES = [
        ("EASY", "Easy"),
        ("MEDIUM", "Medium"),
        ("HARD", "Hard"),
    ]
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default="EASY")

    text = models.TextField()
    image = models.ImageField(upload_to="practicehub/questions/", blank=True, null=True)

    option_a = models.CharField(max_length=500)
    option_b = models.CharField(max_length=500)
    option_c = models.CharField(max_length=500)
    option_d = models.CharField(max_length=500)

    CORRECT_CHOICES = [
        ("A", "Option 1"),
        ("B", "Option 2"),
        ("C", "Option 3"),
        ("D", "Option 4"),
    ]
    correct_option = models.CharField(max_length=1, choices=CORRECT_CHOICES)
    explanation = models.TextField(blank=True)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_questions')
    created_at = models.DateTimeField(auto_now_add=True)
    is_global = models.BooleanField(default=False, help_text="If true, this question is visible to all schools")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.get_difficulty_display()}] {self.text[:50]}..."

class PracticeSession(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='practice_sessions')
    standard = models.CharField(max_length=2, choices=Question.STANDARD_CHOICES)
    subject = models.CharField(max_length=100)
    topic = models.CharField(max_length=150)
    subtopic = models.CharField(max_length=150, blank=True, null=True)

    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(blank=True, null=True)

    total_questions = models.PositiveIntegerField(default=0)
    correct_count = models.PositiveIntegerField(default=0)
    current_index = models.PositiveIntegerField(default=0)
    question_order = models.JSONField(default=list)

    def mark_completed(self):
        self.completed_at = timezone.now()
        self.save(update_fields=["completed_at"])

    @property
    def score(self):
        if self.total_questions == 0:
            return 0
        return round((self.correct_count / self.total_questions) * 100)

class PracticeAttempt(models.Model):
    session = models.ForeignKey(PracticeSession, on_delete=models.CASCADE, related_name='attempts')
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    selected_option = models.CharField(max_length=1, choices=[("A", "Option 1"), ("B", "Option 2"), ("C", "Option 3"), ("D", "Option 4")])
    is_correct = models.BooleanField(default=False)
    time_taken_sec = models.PositiveIntegerField(default=0)  # optional, captured client-side

    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ('session', 'question')
