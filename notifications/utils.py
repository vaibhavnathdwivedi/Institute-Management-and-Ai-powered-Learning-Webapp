from django.utils import timezone
from notifications.models import Notification
from schools.models import ClassAssessment


def create_notification(recipient, message, url="", type="info"):
    """Create a single notification."""
    if recipient:
        Notification.objects.create(
            recipient=recipient,
            message=message,
            url=url or "",
            type=type,
            created_at=timezone.now(),
        )


def notify_students_new_assessment(assessment_obj):
    """
    Notify all students in the same school/class when a teacher assigns an assessment.
    Example message:
    "Mr. Sharma has assigned 'Algebra Quiz'. Complete it before 2025-10-30."
    """
    teacher = assessment_obj.teacher
    teacher_name = getattr(teacher, "username", "Your teacher")
    due_str = (
        assessment_obj.due_date.strftime("%Y-%m-%d")
        if getattr(assessment_obj, "due_date", None)
        else "the deadline"
    )

    students = ClassAssessment.objects.filter(
        school=assessment_obj.school,
        standard=assessment_obj.standard,
        section=assessment_obj.section,
        role="student",
    ).select_related("account")

    for entry in students:
        create_notification(
            recipient=entry.account,
            message=f"{teacher_name} has assigned '{assessment_obj.assessment_name}'. Complete it before {due_str}.",
            url=f"/assessment/{assessment_obj.id}/take/",
            type="assessment_assigned",
        )


def notify_teacher_submission(teacher, student, assessment_obj, obtained_score=None, max_score=None):
    """
    Notify teacher when a student completes an assessment.
    Example message:
    "Aarav has completed 'Science Test' and scored 18/20."
    """
    score_text = ""
    if obtained_score is not None and max_score is not None:
        score_text = f" and scored {obtained_score}/{max_score}"

    create_notification(
        recipient=teacher,
        message=f"{student.username} has completed '{assessment_obj.assessment_name}'{score_text}.",
        url=f"/assessment/{assessment_obj.id}/submissions/",
        type="assessment_submitted",
    )


def notify_school_event(event_obj):
    """
    Notify students and teachers that a new event was added.
    Example message:
    "New event added: Annual Sports Day"
    """
    from schools.models import AccountAffiliation  # local import to prevent circulars

    affiliated_users = AccountAffiliation.objects.filter(
        school=event_obj.school
    ).select_related("account")

    for aff in affiliated_users:
        user = aff.account
        if user.role in ["student", "teacher"]:
            create_notification(
                recipient=user,
                message=f"New event added: {event_obj.eventName}",
                url="/schools/events",
                type="school_event",
            )


def notify_student_attendance(student, date=None, status=None, status_value=None, date_str=None):
    """
    Notify a student about their attendance record.
    Example: "Your attendance for 2025-10-28 is marked Present."
    
    Args:
        student: The student user object
        date: Date object (optional, can use date_str instead)
        status: Status string (optional, can use status_value instead)
        status_value: Alternative parameter name for status
        date_str: Alternative parameter name for date (in ISO format)
    """
    # Handle both parameter naming conventions
    status = status or status_value or "Unknown"
    
    # Parse date from string if date_str is provided, otherwise use date parameter
    if date_str:
        from datetime import datetime
        date = datetime.strptime(date_str, "%Y-%m-%d").date()
    elif date is None:
        from django.utils import timezone
        date = timezone.now().date()
    
    message = f"Your attendance for {date.strftime('%Y-%m-%d')} is marked {status}."
    create_notification(
        recipient=student,
        message=message,
        url="/attendance/",
        type="attendance",
    )
