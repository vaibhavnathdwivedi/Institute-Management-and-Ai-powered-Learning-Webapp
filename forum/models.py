from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator

class Question(models.Model):
    title = models.CharField(max_length=255)
    details = models.TextField(blank=True)
    image = models.ImageField(upload_to="forum/questions/", blank=True, null=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    standard = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(12)],
        null=True,
        blank=True,
        help_text="Student class"
    )
    subject = models.CharField(max_length=100, blank=True, help_text="Subject area (e.g., Math, Physics)")

    def __str__(self):
        return self.title


class Answer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="answers")
    content = models.TextField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Answer to {self.question.title} by {self.created_by.username}"


class Upvote(models.Model):
    answer = models.ForeignKey(Answer, on_delete=models.CASCADE, related_name="upvotes")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('answer', 'student')  # Prevent multiple votes
