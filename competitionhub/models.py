from django.conf import settings
from django.db import models
from django.utils import timezone


class CompetitionQuestion(models.Model):
    COMPETITION_CHOICES = [
        ("JEE MAINS", "JEE Mains"),
        ("JEE ADVANCE", "JEE Advance"),
        ("NDA", "NDA"),
        ("NEET", "NEET"),
        ("CLAT", "CLAT"),
        ("NTSE", "NTSE"),
        ("CUET", "CUET"),
    ]

    QUESTION_TYPE_CHOICES = [
        ("MCQ", "MCQ"),
        ("MULTIPLE CORRECT MCQ", "Multiple Correct MCQ"),
        ("NUMERICAL TYPE", "Numerical Type"),
    ]

    DIFFICULTY_CHOICES = [
        ("EASY", "Easy"),
        ("MEDIUM", "Medium"),
        ("HARD", "Hard"),
    ]

    competition_name = models.CharField(max_length=20, choices=COMPETITION_CHOICES)
    subject = models.CharField(max_length=100)
    topic = models.CharField(max_length=150)
    subtopic = models.CharField(max_length=150, blank=True, null=True)

    question_type = models.CharField(max_length=25, choices=QUESTION_TYPE_CHOICES, default="MCQ")
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default="EASY")

    text = models.TextField()
    image = models.ImageField(upload_to="questions/", blank=True, null=True)

    option_a = models.CharField(max_length=500, blank=True, null=True, default="")
    option_b = models.CharField(max_length=500, blank=True, null=True, default="")
    option_c = models.CharField(max_length=500, blank=True, null=True, default="")
    option_d = models.CharField(max_length=500, blank=True, null=True, default="")

    correct_option = models.CharField(max_length=100, blank=True, null=True)
    explanation = models.TextField(blank=True)

    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_competition_questions')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"[{self.competition_name}] {self.text[:50]}..."

    def get_options(self):
        """Return non-empty options with keys for rendering MCQs."""
        opts = []
        for key, field in (("A", self.option_a), ("B", self.option_b), ("C", self.option_c), ("D", self.option_d)):
            if field not in (None, ""):
                opts.append({"key": key, "text": field})
        return opts


class CompetitionSession(models.Model):
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='competition_sessions')

    competition_name = models.CharField(max_length=20, choices=CompetitionQuestion.COMPETITION_CHOICES)
    subject = models.CharField(max_length=100)
    topic = models.CharField(max_length=150)
    subtopic = models.CharField(max_length=150, blank=True, null=True)

    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(blank=True, null=True)

    total_questions = models.PositiveIntegerField(default=0)
    correct_count = models.PositiveIntegerField(default=0)
    last_index = models.PositiveIntegerField(default=0)
    question_order = models.JSONField(default=list)

    def mark_completed(self):
        self.completed_at = timezone.now()
        self.save(update_fields=["completed_at"])

    @property
    def completed(self):
        return self.completed_at is not None

    @property
    def score(self):
        # Attempted-based score globally
        attempted = self.attempts.count()
        if attempted == 0:
            return 0
        correct = self.attempts.filter(is_correct=True).count()
        return round((correct / attempted) * 100)


class CompetitionAttempt(models.Model):
    session = models.ForeignKey(CompetitionSession, on_delete=models.CASCADE, related_name='attempts')
    question = models.ForeignKey(CompetitionQuestion, on_delete=models.PROTECT)
    selected_option = models.CharField(max_length=50)  # supports multiple-correct / numeric answers as plain text
    is_correct = models.BooleanField(default=False)
    time_taken_sec = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        unique_together = ('session', 'question')
