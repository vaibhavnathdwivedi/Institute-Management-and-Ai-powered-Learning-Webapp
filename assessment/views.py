from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import datetime, date
import json
from assessment.models import AssessmentStore, AssessmentSubmission
from assessment.utils import AssessmentGenerator, calculate_score
from schools.models import RegisteredSchool, AccountAffiliation, ClassAssessment
from notifications.utils import notify_teacher_submission, notify_students_new_assessment
# from schools.utils import send_assessment_score_email  # disabled, no student email after submission

from rest_framework.decorators import api_view
from rest_framework.throttling import UserRateThrottle
from rest_framework.decorators import throttle_classes
from rest_framework.response import Response
from rest_framework import status


def _prepare_assessment_questions(raw_payload):
    """
    Normalize, validate, and verify assessment questions before persisting.
    """
    if isinstance(raw_payload, str):
        try:
            payload = json.loads(raw_payload)
        except json.JSONDecodeError as exc:
            raise ValueError("Invalid assessment format. Expected JSON.") from exc
    else:
        payload = raw_payload

    if not isinstance(payload, list):
        raise ValueError("Invalid assessment: expected a list of questions.")

    cleaned_questions = []
    for idx, question in enumerate(payload):
        if not isinstance(question, dict):
            raise ValueError(f"Invalid question structure at index {idx}.")

        normalized_question = dict(question)
        if "question-type" not in normalized_question and "question_type" in normalized_question:
            normalized_question["question-type"] = normalized_question.pop("question_type")

        q_type = normalized_question.get("question-type")
        if q_type not in {"MCQ", "Written"}:
            raise ValueError(f"Unsupported or missing question-type at index {idx}.")

        if q_type == "MCQ":
            options = normalized_question.get("options") or normalized_question.get("choices")
            if not isinstance(options, list) or len(options) != 4:
                raise ValueError(f"MCQ at index {idx} must include exactly four options.")
            normalized_question["options"] = list(options)

            answer_value = normalized_question.get("answer")
            try:
                normalized_question["answer"] = int(answer_value)
            except (TypeError, ValueError):
                normalized_question["answer"] = answer_value

        if q_type == "Written":
            if not normalized_question.get("question") or normalized_question.get("answer") in [None, ""]:
                raise ValueError(
                    f"Written question at index {idx} must include both question and answer."
                )

        cleaned_questions.append(normalized_question)

    generator = AssessmentGenerator()
    try:
        cleaned_questions = generator._verify_mcq_answers(cleaned_questions)
    except Exception as verification_error:
        print(f"Warning: assessment verification failed: {verification_error}")

    return cleaned_questions


def take_assessment(request, assessment_id):
    if request.user.is_anonymous or request.user.role != "student":
        return render(request, "error.html", {"message": "Authentication required."})

    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return HttpResponse("School affiliation not found.", status=404)

    try:
        assessment = AssessmentStore.objects.get(id=assessment_id, school=school)
        assessment.assessment = json.dumps(assessment.assessment)
    except AssessmentStore.DoesNotExist:
        return HttpResponse("No such assessment found!", status=404)

    # Render the assessment taking page with the assessment details
    return render(
        request,
        "assessment/take_assessment.html",
        {"assessment": assessment, "student": request.user},
    )


@api_view(["POST"])
def generate_assessment(request):
    if request.user.is_anonymous or not request.user.role == "teacher":
        return Response(
            {"error": "Authentication required."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    data = request.data
    required_fields = [
        "assessment_name",
        "assessment_description",
        "question_types",
        "standard",
        "num_questions",
        "duration",
    ]
    missing = [field for field in required_fields if field not in data]
    if missing:
        return Response(
            {"error": f"Missing fields: {', '.join(missing)}"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    assessment_name = data.get("assessment_name")
    assessment_description = data.get("assessment_description")
    question_types = data.get("question_types")
    standard = data.get("standard")
    num_questions = data.get("num_questions", 5)
    duration = data.get("duration")

    details = {
        "assessment_name": assessment_name,
        "assessment_description": assessment_description,
        "question_types": question_types,
        "standard": standard,
        "num_questions": num_questions,
        "duration": duration,
    }

    try:
        generator = AssessmentGenerator()
        assessment = generator.generate_assessment(
            assessment_name,
            assessment_description,
            question_types,
            standard,
            num_questions,
        )
        return Response(
            {"assessment": assessment, "details": details}, status=status.HTTP_200_OK
        )
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["POST"])
def save_assessment(request):
    if request.user.is_anonymous or not request.user.role == "teacher":
        return Response(
            {"error": "Authentication required."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    data = request.data
    print(f"DEBUG: Save assessment request data: {data}")
    print(f"DEBUG: Request data keys: {list(data.keys())}")
    required_fields = [
        "assessment_name",
        "assessment_description",
        "standard",
        "section",
        "assessment",
        "due_date",
        "duration",
    ]
    print(f"DEBUG: Required fields: {required_fields}")
    missing = [field for field in required_fields if field not in data]
    if missing:
        print(f"DEBUG: Missing fields: {missing}")
        print(f"DEBUG: Data keys again: {list(data.keys())}")
        return Response(
            {"error": f"Missing fields: {', '.join(missing)}"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    assessment_name = data.get("assessment_name")
    assessment_description = data.get("assessment_description")
    standard = data.get("standard")
    section = data.get("section")
    assessment_payload = data.get("assessment")
    due_date_str = data.get("due_date")
    duration = data.get("duration")

    try:
        cleaned_questions = _prepare_assessment_questions(assessment_payload)
    except ValueError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response(
            {"error": "School affiliation not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    try:
        # Parse due_date (expecting format YYYY-MM-DD)
        due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date()
    except ValueError:
        return Response(
            {"error": "Invalid due_date format. Expected YYYY-MM-DD."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        duration_value = int(duration)
    except (TypeError, ValueError):
        return Response(
            {"error": "Duration must be provided as an integer number of minutes."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Resolve standard and section defaults using teacher assignments
    try:
        standard_value = int(standard)
    except (TypeError, ValueError):
        standard_value = None

    raw_section = (section or "").strip()
    resolved_section = raw_section.upper()[:1] if raw_section else ""

    teacher_assignments = ClassAssessment.objects.filter(
        teacher=request.user, school=school
    ).values("standard", "section")

    if teacher_assignments.exists():
        if standard_value is None:
            standard_value = teacher_assignments.first()["standard"]

        if (
            not resolved_section
            or resolved_section == str(standard_value)
            or not resolved_section.isalpha()
        ):
            matching_assignment = teacher_assignments.filter(
                standard=standard_value
            ).first() or teacher_assignments.first()
            resolved_section = matching_assignment["section"]

    if resolved_section == str(standard_value) or not resolved_section:
        resolved_section = "A"

    if standard_value is None:
        return Response(
            {"error": "Could not determine a valid standard for this assessment."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        assessment_record = AssessmentStore.objects.create(
            assessment_name=assessment_name,
            assessment_description=assessment_description,
            standard=standard_value,
            section=resolved_section,
            assessment=cleaned_questions,
            due_date=due_date,
            school=school,
            duration=duration_value,
            teacher=request.user,
            verified=False,
            created_by=request.user.email or "system@example.com",
            competition="SCHOOL",  # ✅ Force all normal assessments to SCHOOL
        )
        
        # 🔔 Notify all students in this class about new assessment
        notify_students_new_assessment(assessment_record)
        return Response(
            {
                "message": "Assessment saved successfully",
                "assessment_id": assessment_record.id,
            },
            status=status.HTTP_201_CREATED,
        )
    except Exception as e:
        print("Error saving assessment:", e)
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["POST"])
@throttle_classes([UserRateThrottle])
def delete_assessment(request):
    if request.user.is_anonymous or request.user.role != "teacher":
        return Response(
            {"error": "Authentication required."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    assessment_id = request.data.get("id")
    if not assessment_id:
        return Response(
            {"error": "Missing field: id"}, status=status.HTTP_400_BAD_REQUEST
        )

    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response(
            {"error": "School affiliation not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    try:
        # Check if assessment exists first (idempotent operation)
        assessment = AssessmentStore.objects.get(
            id=assessment_id, teacher=request.user, school=school
        )

        # Only delete if it exists - this prevents errors on duplicate requests
        assessment.delete()
        return Response(
            {"message": "Assessment deleted successfully"},
            status=status.HTTP_200_OK,
        )
    except AssessmentStore.DoesNotExist:
        # If assessment doesn't exist, return success (idempotent)
        # This means duplicate requests won't cause errors
        return Response(
            {"message": "Assessment already deleted or does not exist"},
            status=status.HTTP_200_OK,
        )
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["POST"])
def submit_assessment(request):
    if request.user.is_anonymous or request.user.role != "student":
        return Response(
            {"error": "Authentication required."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    data = request.data

    required_fields = ["assessment_id", "assessment"]
    missing = [field for field in required_fields if field not in data]
    if missing:
        return Response(
            {"error": f"Missing fields: {', '.join(missing)}"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    assessment_id = data.get("assessment_id")
    given_assessment = data.get("assessment")

    try:
        classAssessment = ClassAssessment.objects.get(account=request.user)
    except ClassAssessment.DoesNotExist:
        return Response(
            {"error": "Class assessment not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    school = classAssessment.school
    standard = classAssessment.standard
    section = classAssessment.section

    try:
        correct_assessment = AssessmentStore.objects.get(
            id=assessment_id, school=school
        )
    except AssessmentStore.DoesNotExist:
        return Response(
            {"error": "Assessment not found."}, status=status.HTTP_404_NOT_FOUND
        )

    max_score, obtained_score, remarks = calculate_score(
        correct_assessment.assessment, given_assessment
    )
    remark = "\n".join(remarks) if remarks else ""

    try:
        # Check if submission already exists
        submission, created = AssessmentSubmission.objects.get_or_create(
            assessment=correct_assessment,
            student=request.user,
            defaults={
                'standard': standard,
                'section': section,
                'max_score': max_score,
                'obtained_score': obtained_score,
                'remark': remark,
                'student_answers': given_assessment,
            }
        )
        
        # If submission already exists, update it
        if not created:
            submission.standard = standard
            submission.section = section
            submission.max_score = max_score
            submission.obtained_score = obtained_score
            submission.remark = remark
            submission.student_answers = given_assessment
            submission.save()
        
        # (Email to student disabled intentionally - product decision)
        # send_assessment_score_email(submission)

        # Still notify teacher in-app
        notify_teacher_submission(
            teacher=correct_assessment.teacher,
            student=request.user,
            assessment_obj=correct_assessment,
            obtained_score=obtained_score,
            max_score=max_score
        )

        return Response(
            {"message": "Assessment submitted successfully"},
            status=status.HTTP_201_CREATED,
        )
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["GET"])
def get_assessment_submissions(request):
    if request.user.is_anonymous or request.user.role != "teacher":
        return Response(
            {"error": "Authentication required."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response(
            {"error": "School affiliation not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    assessment_id = request.GET.get("assessment_id")
    if not assessment_id:
        return Response(
            {"error": "Missing field: assessment_id"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        assessment = AssessmentStore.objects.get(id=assessment_id, school=school)
    except AssessmentStore.DoesNotExist:
        return Response(
            {"error": "Assessment not found."}, status=status.HTTP_404_NOT_FOUND
        )

    # Get all students in the class (filter by standard only, not section)
    students = ClassAssessment.objects.filter(
        school=school,
        standard=assessment.standard,
        role="student",
    ).select_related("account")

    submissions = AssessmentSubmission.objects.filter(
        assessment=assessment
    ).select_related("student")

    results = []
    for student in students:
        submission = next(
            (s for s in submissions if s.student.email == student.account.email), None
        )

        results.append(
            {
                "student_email": student.account.email,
                "student_name": student.account.username,
                "status": "submitted" if submission else "not_submitted",
                "score": submission.obtained_score if submission else None,
                "max_score": submission.max_score if submission else None,
                "remark": submission.remark if submission else None,
            }
        )

    return Response(results, status=status.HTTP_200_OK)


@api_view(["GET"])
def get_assessment_list(request):
    # Only teachers should access this
    if request.user.is_anonymous or request.user.role != "teacher":
        return Response({"error": "Authentication required."}, status=status.HTTP_401_UNAUTHORIZED)

    # Get school affiliation
    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response({"error": "School affiliation not found."}, status=status.HTTP_404_NOT_FOUND)

    # Get and sort assessments by creation time (newest first)
    assessments = AssessmentStore.objects.filter(
        school=school
    ).order_by("-created_at")

    # Normalize field names for frontend compatibility
    response_payload = [
        {
            "id": a.id,
            "name": a.assessment_name,  # <-- the frontend expects this
            "due_date": a.due_date,
            "standard": a.standard,
            "section": a.section,
            "competition": a.competition,
        }
        for a in assessments
    ]

    return Response(response_payload, status=status.HTTP_200_OK)


@login_required
def preview_assessment(request, assessment_id):
    """
    Render a dedicated assessment preview page so teachers can review assessments
    in a distraction-free layout.
    """
    if request.user.role not in {"teacher", "student"}:
        return render(
            request,
            "error.html",
            {"message": "Assessment preview is not available for this role."},
        )

    try:
        affiliation = AccountAffiliation.objects.get(account=request.user)
    except AccountAffiliation.DoesNotExist:
        return render(
            request,
            "error.html",
            {"message": "School affiliation not found for your account."},
        )

    assessment = get_object_or_404(
        AssessmentStore, id=assessment_id, school=affiliation.school
    )

    raw_questions = assessment.assessment if isinstance(assessment.assessment, list) else []
    normalized_questions = []

    for index, question in enumerate(raw_questions, start=1):
        question_type = (
            question.get("question-type")
            or question.get("question_type")
            or question.get("type")
            or "Question"
        )
        options = question.get("options") or question.get("choices") or []
        answer_value = question.get("answer")
        try:
            answer_index = int(answer_value)
        except (TypeError, ValueError):
            answer_index = None

        option_payload = []
        for opt_index, option_text in enumerate(options, start=1):
            option_payload.append(
                {
                    "text": option_text,
                    "prefix": chr(64 + opt_index),
                    "is_correct": answer_index == opt_index,
                }
            )

        normalized_questions.append(
            {
                "index": index,
                "type": question_type,
                "text": question.get("question", "Untitled question"),
                "options": option_payload,
                "answer_text": question.get("answer"),
            }
        )

    context = {
        "assessment": assessment,
        "questions": normalized_questions,
    }
    return render(request, "assessment/preview_assessment.html", context)


@api_view(["GET"])
def get_assessment_with_answers(request):
    """
    Get assessment details with student's answers for review
    """
    if request.user.is_anonymous or request.user.role != "student":
        return Response(
            {"error": "Authentication required."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    assessment_id = request.GET.get("assessment_id")
    if not assessment_id:
        return Response(
            {"error": "Missing field: assessment_id"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response(
            {"error": "School affiliation not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    try:
        assessment = AssessmentStore.objects.get(id=assessment_id, school=school)
    except AssessmentStore.DoesNotExist:
        return Response(
            {"error": "Assessment not found."}, status=status.HTTP_404_NOT_FOUND
        )

    try:
        submission = AssessmentSubmission.objects.filter(
            assessment=assessment, student=request.user
        ).order_by('-submission_date').first()
        
        if not submission:
            # For missed assessments, return assessment without submission data
            response_data = {
                "assessment": assessment.assessment,
                "student_answers": None,
                "submission": None,
                "assessment_details": {
                    "id": assessment.id,
                    "name": assessment.assessment_name,
                    "description": assessment.assessment_description,
                    "standard": assessment.standard,
                    "section": assessment.section,
                    "duration": assessment.duration,
                    "due_date": assessment.due_date,
                }
            }
            return Response(response_data, status=status.HTTP_200_OK)
    except Exception as e:
        print(f"Error fetching submission: {e}")
        # For any error, return assessment without submission data
        response_data = {
            "assessment": assessment.assessment,
            "student_answers": None,
            "submission": None,
            "assessment_details": {
                "id": assessment.id,
                "name": assessment.assessment_name,
                "description": assessment.assessment_description,
                "standard": assessment.standard,
                "section": assessment.section,
                "duration": assessment.duration,
                "due_date": assessment.due_date,
            }
        }
        return Response(response_data, status=status.HTTP_200_OK)

    # Get the student's answers from the submission
    response_data = {
        "assessment": assessment.assessment,
        "student_answers": submission.student_answers,
        "submission": {
            "max_score": submission.max_score,
            "obtained_score": submission.obtained_score,
            "remark": submission.remark,
            "submission_date": submission.submission_date,
        },
        "assessment_details": {
            "id": assessment.id,
            "name": assessment.assessment_name,
            "description": assessment.assessment_description,
            "standard": assessment.standard,
            "section": assessment.section,
            "duration": assessment.duration,
            "due_date": assessment.due_date,
        }
    }

    return Response(response_data, status=status.HTTP_200_OK)


@api_view(["POST"])
def save_assessment_student(request):
    if request.user.is_anonymous or not request.user.role == "student":
        return Response(
            {"error": "Authentication required."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    data = request.data

    required_fields = [
        "assessment_name",
        "assessment_description",
        "assessment",
        "due_date",
        "duration",
    ]
    missing = [field for field in required_fields if field not in data]
    if missing:
        return Response(
            {"error": f"Missing fields: {', '.join(missing)}"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    assessment_name = data.get("assessment_name")
    assessment_description = data.get("assessment_description")
    assessment_payload = data.get("assessment")
    due_date_str = data.get("due_date")
    duration = data.get("duration")

    try:
        cleaned_questions = _prepare_assessment_questions(assessment_payload)
    except ValueError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response(
            {"error": "School affiliation not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    try:
        classAssessment = ClassAssessment.objects.get(
            account=request.user, school=school
        )
        standard = classAssessment.standard
        section = classAssessment.section
    except ClassAssessment.DoesNotExist:
        return Response(
            {"error": "Class assessment not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    try:
        # Parse due_date (expecting format YYYY-MM-DD)
        due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date()
    except ValueError:
        return Response(
            {"error": "Invalid due_date format. Expected YYYY-MM-DD."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        duration_value = int(duration)
    except (TypeError, ValueError):
        return Response(
            {"error": "Duration must be provided as an integer number of minutes."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        assessment_record = AssessmentStore.objects.create(
            assessment_name=assessment_name,
            assessment_description=assessment_description,
            standard=standard,
            section=section,
            assessment=cleaned_questions,
            due_date=due_date,
            school=school,
            duration=duration_value,
            teacher=request.user,
            verified=False,
            created_by=request.user.email or "system@example.com",
            competition="SCHOOL",  # ✅ Force all normal assessments to SCHOOL
        )
        return Response(
            {
                "message": "Assessment saved successfully",
                "assessment_id": assessment_record.id,
            },
            status=status.HTTP_201_CREATED,
        )
    except Exception as e:
        print("Error saving assessment:", e)
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(["POST"])
def generate_assessment_student(request):
    if request.user.is_anonymous or not request.user.role == "student":
        return Response(
            {"error": "Authentication required."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    data = request.data
    required_fields = [
        "assessment_name",
        "assessment_description",
        "question_types",
        "num_questions",
        "duration",
    ]
    missing = [field for field in required_fields if field not in data]
    if missing:
        return Response(
            {"error": f"Missing fields: {', '.join(missing)}"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    assessment_name = data.get("assessment_name")
    assessment_description = data.get("assessment_description")
    question_types = data.get("question_types")
    num_questions = data.get("num_questions", 5)
    duration = data.get("duration")

    try:
        classAssessment = ClassAssessment.objects.get(account=request.user)
        standard = classAssessment.standard
        section = classAssessment.section
    except ClassAssessment.DoesNotExist:
        return Response(
            {"error": "Class assessment not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    details = {
        "assessment_name": assessment_name,
        "assessment_description": assessment_description,
        "question_types": question_types,
        "standard": standard,
        "num_questions": num_questions,
        "duration": duration,
    }

    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response(
            {"error": "School affiliation not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    try:
        generator = AssessmentGenerator()
        assessment = generator.generate_assessment(
            assessment_name,
            assessment_description,
            question_types,
            standard,
            num_questions,
        )
        return Response(
            {"assessment": assessment, "details": details}, status=status.HTTP_200_OK
        )
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["POST"])
@throttle_classes([UserRateThrottle])
def delete_assessment_student(request):
    if request.user.is_anonymous or request.user.role != "student":
        return Response(
            {"error": "Authentication required."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    assessment_id = request.data.get("id")
    if not assessment_id:
        return Response(
            {"error": "Missing field: id"}, status=status.HTTP_400_BAD_REQUEST
        )

    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response(
            {"error": "School affiliation not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    try:
        # Check if assessment exists first (idempotent operation)
        assessment = AssessmentStore.objects.get(
            id=assessment_id, teacher=request.user, school=school
        )

        # Only delete if it exists - this prevents errors on duplicate requests
        assessment.delete()
        return Response(
            {"message": "Assessment deleted successfully"},
            status=status.HTTP_200_OK,
        )
    except AssessmentStore.DoesNotExist:
        # If assessment doesn't exist, return success (idempotent)
        # This means duplicate requests won't cause errors
        return Response(
            {"message": "Assessment already deleted or does not exist"},
            status=status.HTTP_200_OK,
        )
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["GET"])
def get_assessments(request):
    if request.user.is_anonymous:
        return Response(
            {"error": "Authentication required."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response(
            {"error": "School affiliation not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    # Initialize variables
    assessments = AssessmentStore.objects.none()
    submitted_assessments = AssessmentSubmission.objects.none()
    assessments_list = []

    if request.user.role == "teacher":
        assessments = (
            AssessmentStore.objects.filter(
                school=school,
                teacher=request.user,
            )
            .order_by("-created_at", "-id")  # Newest first, with ID as tiebreaker
        )
        
        # For teachers, we don't need to check submissions
        for assessment in assessments:
            assessments_list.append({
                "id": assessment.id,
                "name": assessment.assessment_name,
                "assessment": assessment.assessment,
                "description": assessment.assessment_description,
                "standard": assessment.standard,
                "section": assessment.section,
                "due_date": assessment.due_date,
                "duration": assessment.duration,
                "teacher": assessment.teacher.username,
                "status": "assigned",
                "max_score": None,
                "obtained_score": None,
                "remark": None,
                "competition": assessment.competition,
            })

    elif request.user.role == "student":
        data = request.GET
        
        # Identify student's standard and section
        standard = data.get("standard")
        section_filter = data.get("section")

        if not standard or not section_filter:
            try:
                class_assessment = ClassAssessment.objects.get(
                    school=school,
                    account=request.user,
                )
                standard = class_assessment.standard
                section_filter = class_assessment.section
            except ClassAssessment.DoesNotExist:
                return Response(
                    {"error": "Class assignment not found for student."},
                    status=status.HTTP_404_NOT_FOUND,
                )

        # --- ORDER newest first ---
        assessments = AssessmentStore.objects.filter(
            school=school,
            standard=standard,
            section=section_filter,
        ).order_by("-created_at", "-id")

        # --- Get all submissions for this student ---
        submissions = AssessmentSubmission.objects.filter(
            student=request.user,
            assessment__in=assessments,
        )
        submission_map = {sub.assessment_id: sub for sub in submissions}

        # --- Build final payload ---
        today = date.today()

        for assessment in assessments:
            submission = submission_map.get(assessment.id)

            if submission:
                status_val = "submitted"
                max_score = submission.max_score
                obtained_score = submission.obtained_score
                remark = submission.remark
                submitted_at = getattr(submission, "submitted_at", submission.submission_date)
            else:
                # if not submitted
                status_val = "missed" if assessment.due_date < today else "pending"
                max_score = None
                obtained_score = None
                remark = None
                submitted_at = None

            assessments_list.append({
                "id": assessment.id,
                "name": assessment.assessment_name,
                "assessment": assessment.assessment,
                "description": assessment.assessment_description,
                "standard": assessment.standard,
                "section": assessment.section,
                "due_date": assessment.due_date,
                "duration": assessment.duration,
                "teacher": assessment.teacher.username,
                "status": status_val,  # Always included
                "max_score": max_score,
                "obtained_score": obtained_score,
                "remark": remark,
                "submitted_at": submitted_at,
                "competition": assessment.competition,
                "created_at": assessment.created_at,
            })

    return Response(assessments_list, status=status.HTTP_200_OK)
