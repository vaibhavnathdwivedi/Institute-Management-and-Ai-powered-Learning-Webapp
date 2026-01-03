from django.db import models
from django.core.validators import MaxValueValidator, MinValueValidator


class AssessmentStore(models.Model):
    """
    Model representing an assessment.
    """

    COMPETITION_CHOICES = [
        ("SCHOOL", "School"),
        ("CUET", "CUET"),
        ("JEE_MAINS", "JEE Mains"),
        ("JEE_ADVANCE", "JEE Advance"),
        ("NEET", "NEET"),
        ("NDA", "NDA"),
        ("CLAT", "CLAT"),
        ("OLYMPIAD", "Olympiad"),
        ("CSEET", "Company Secretary Executive Entrance Test"),
        ("CA", "Chartered Accountant"),
    ]

    assessment_name = models.CharField(max_length=255)
    assessment_description = models.TextField()
    standard = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(12)],
    )
    section = models.CharField(max_length=1)
    teacher = models.ForeignKey(
        "accounts.CustomUser",
        on_delete=models.CASCADE,
        db_column="teacher_id",
        to_field="email",
    )
    competition = models.CharField(
        max_length=255,
        choices=COMPETITION_CHOICES,
        default="SCHOOL",
    )
    assessment = models.JSONField()
    due_date = models.DateField()
    duration = models.IntegerField(
        validators=[MinValueValidator(0)],
        help_text="Duration in minutes",
    )
    school = models.ForeignKey(
        "schools.RegisteredSchool",
        on_delete=models.CASCADE,
    )
    verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.CharField(
        max_length=254,
        default="system@example.com",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "assessment_assessmentstore"

    def save(self, *args, **kwargs):
        if not self.competition:
            self.competition = "SCHOOL"
        super().save(*args, **kwargs)


class AssessmentSubmission(models.Model):
    """
    Model representing a submission for an assessment.
    """

    assessment = models.ForeignKey(
        AssessmentStore,
        on_delete=models.CASCADE,
    )
    student = models.ForeignKey(
        "accounts.CustomUser",
        on_delete=models.CASCADE,
        db_column="student_id",
        to_field="email",
    )
    standard = models.IntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(12)],
    )
    section = models.CharField(max_length=1)
    submission_date = models.DateTimeField(auto_now_add=True)
    max_score = models.IntegerField(null=True, blank=True)
    obtained_score = models.IntegerField(null=True, blank=True)
    remark = models.TextField(null=True, blank=True)
    detailed_result = models.JSONField(null=True, blank=True)
    student_answers = models.JSONField(
        null=True,
        blank=True,
        help_text="Student's answers to the assessment questions",
    )
    answers = models.JSONField(null=True, blank=True)
    submission_data = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "assessment_assessmentsubmission"
        unique_together = ("assessment", "student")

    def __str__(self):
        return f"{self.student.username} - {self.assessment.assessment_name}"
