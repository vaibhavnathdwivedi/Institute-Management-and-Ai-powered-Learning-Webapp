from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from accounts.models import CustomUser
from schools.models import Attendance, ClassAssessment
from datetime import datetime
import re


def create_default_password(name: str, dob: str) -> str:
    """
    Generates a default password for new users.
    The password is set to 'password' by default.

    If name is Lochan and dob is 2000-01-01, the password will be 'LOCH2000'.
    If name is Luv and dob is 2004-01-01, the password will be 'LUV2004'.
    """
    name = name.replace(" ", "")
    name_part = name[0 : min(4, len(name))].upper()
    year_part = dob.split("-")[0]
    default_password = f"{name_part}{year_part}"
    print(default_password)
    return default_password


def send_otp_email(email, otp, name):
    """
    Sends an OTP email with the provided OTP and name using the email template.

    Args:
        email (str): The recipient's email address.
        otp (int): The one-time password to send.
        name (str): The recipient's name.

    Returns: None
    """

    html_content = render_to_string(
        "mailTemplates/otpMail.html", {"otp": otp, "name": name}
    )
    text_content = strip_tags(html_content)

    subject = "Your OTP Code to change password!"
    from_email = settings.EMAIL_HOST_USER
    recipient_list = [email]

    email = EmailMultiAlternatives(subject, text_content, from_email, recipient_list)
    email.attach_alternative(html_content, "text/html")
    email.send()


def send_assessment_score_email(assessmentSubmission):
    # Extract required information from assessmentSubmission
    try:
        student_name = assessmentSubmission.student.username
        assessment_instance = assessmentSubmission.assessment
        assessment_name = assessment_instance.assessment_name
        assessment_description = assessment_instance.assessment_description
        teacher_name = assessmentSubmission.assessment.teacher.username
        submission_date = assessmentSubmission.submission_date
        marks_obtained = assessmentSubmission.obtained_score
        total_marks = assessmentSubmission.max_score
        remarks = (
            assessmentSubmission.remark
            if assessmentSubmission.remark != ""
            else "No Remarks"
        )

        recipient_email = assessmentSubmission.student.email

    except Exception as e:
        print(f"Error extracting information from assessmentSubmission: {e}")

    if recipient_email is None:
        raise ValueError("Recipient email is None")

    context = {
        "studentName": student_name,
        "assessmentName": assessment_name,
        "assessmentDescription": assessment_description,
        "teacher": teacher_name,
        "submissionDate": submission_date,
        "marksObtained": marks_obtained,
        "totalMarks": total_marks,
        "remarks": remarks,
    }

    print(context)

    html_content = render_to_string("mailTemplates/assessmentScore.html", context)
    text_content = strip_tags(html_content)

    subject = "Your Assessment Score"
    from_email = settings.EMAIL_HOST_USER
    recipient_list = [recipient_email]

    email = EmailMultiAlternatives(subject, text_content, from_email, recipient_list)
    email.attach_alternative(html_content, "text/html")
    email.send()


def send_event_email(event):
    # Extract required information from the event

    eventName = event.eventName
    description = event.description
    date = event.date
    school = event.school

    # Get all students' emails
    student_emails = [
        i.account.email
        for i in ClassAssessment.objects.filter(role="student", school=school)
    ]

    for email in student_emails:
        context = {
            "eventName": eventName,
            "description": description,
            "date": date,
        }

        html_content = render_to_string("mailTemplates/eventNotification.html", context)
        text_content = strip_tags(html_content)

        subject = "New Event Notification"
        from_email = settings.EMAIL_HOST_USER
        recipient_list = [email]

        email = EmailMultiAlternatives(
            subject, text_content, from_email, recipient_list
        )
        email.attach_alternative(html_content, "text/html")
        email.send()


MOBILE_USER_AGENT_RE = re.compile(
    r"(android|iphone|ipad|ipod|blackberry|bb10|mini|mobile|windows phone)",
    re.IGNORECASE,
)


def is_mobile_request(request):
    """
    Determine whether the dashboard request should be rendered with the mobile UI.

    Supports explicit QA overrides via ?view=mobile or ?view=desktop and
    performs lightweight user-agent sniffing as a fallback.
    """
    if request is None:
        return False

    override = request.GET.get("view") if hasattr(request, "GET") else None
    if not override:
        override = request.headers.get("X-Force-View") if hasattr(request, "headers") else None

    if override:
        override = override.strip().lower()
        if override == "mobile":
            return True
        if override == "desktop":
            return False

    user_agent = ""
    if hasattr(request, "META"):
        user_agent = request.META.get("HTTP_USER_AGENT", "") or ""

    if not user_agent:
        return False

    return bool(MOBILE_USER_AGENT_RE.search(user_agent))
