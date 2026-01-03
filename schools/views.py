import logging
from django.shortcuts import render, redirect
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from .models import FeeStatus
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods, require_POST
from django.http import JsonResponse
from django.db import transaction
from accounts.models import CustomUser
from schools.models import ClassAssessment, AccountAffiliation, Event, RegisteredSchool, Attendance
from forum.models import Answer
from schools.validation import validate_section, validate_standard
from schools.utils import create_default_password, send_event_email, is_mobile_request
from schools.tasks import send_attendance_email
from notifications.utils import notify_student_attendance, notify_school_event
from assessment.models import AssessmentStore, AssessmentSubmission
from practicehub.models import PracticeSession
from competitionhub.models import CompetitionSession
import pandas as pd
import json
import csv, io
from datetime import datetime, date
from django.db.models import F, Q

# Initialize logger
logger = logging.getLogger(__name__)
from django.utils import timezone


def _get_teacher_dashboard_context(request):
    user = request.user
    try:
        school = AccountAffiliation.objects.get(account=user).school
    except AccountAffiliation.DoesNotExist:
        school = None
    
    # Get all class assessments where the user is a teacher
    class_assessments = ClassAssessment.objects.filter(
        teachers=user
    ).select_related('account')
    
    # Get unique students from the class assessments
    students = list({ca.account for ca in class_assessments if ca.account.role == 'student'})
    
    # Get unique standards from the class assessments
    unique_standards = sorted({
        ca.standard for ca in class_assessments 
        if ca.standard is not None
    })

    context = {
        "unique_standards": unique_standards,
        "students": students,
        "user": user,
        "school": school,
        "hide_sidebar": True
    }
    return context


def _get_student_dashboard_context(request):
    """
    Builds all dashboard data for a student, including:
    - practice sessions completed
    - competition sessions completed
    - active (not yet submitted, not yet overdue) assessments
    - performance summaries

    This powers both the student dashboard and the Feature Hub hero.
    """
    student = None
    school = None

    try:
        # Get the student's class record (standard, section, school)
        student = ClassAssessment.objects.get(account=request.user)
        school = student.school

        # ---- Counters we care about for Feature Hub ----
        # we'll fill these and also return them in context
        practice_session_count = 0
        competition_session_count = 0
        assessments_active_count = 0

        # ---- Pull practice sessions ----
        practice_qs = PracticeSession.objects.filter(
            student=request.user,
            completed_at__isnull=False
        ).order_by("-completed_at")

        practice_session_count = practice_qs.count()

        # ---- Pull competition sessions ----
        comp_qs = CompetitionSession.objects.filter(
            student=request.user,
            completed_at__isnull=False
        ).order_by("-completed_at")

        competition_session_count = comp_qs.count()

        # ---- Figure out assessments that are still active for this student ----
        # Logic: An assessment is "active" if
        #   - it matches the student's school / standard / section
        #   - due_date is today or later
        #   - this student has NOT submitted it yet
        #
        # This mirrors assessment/views_student.py semantics of "pending".
        student_standard = student.standard
        student_section = student.section

        active_assessments_qs = AssessmentStore.objects.filter(
            school=school,
            standard=student_standard,
            section=student_section,
        )

        today_val = date.today()
        active_count = 0

        for assessment in active_assessments_qs:
            # Has this student already submitted?
            already_submitted = AssessmentSubmission.objects.filter(
                assessment=assessment,
                student=request.user,
            ).exists()

            # Is it still before/at deadline?
            if (not already_submitted) and (assessment.due_date >= today_val):
                active_count += 1

        assessments_active_count = active_count

        # ------------------------------------------------------------------
        # Everything below this point was already in your code:
        # analytics for charts, recent_sessions, breakdowns, etc.
        # I am preserving it but fixing a few missing locals.
        # ------------------------------------------------------------------

        total_sessions = 0
        total_correct = 0
        total_attempts = 0
        total_time_seconds = 0

        trend_data = []
        subject_totals = {}
        comp_totals = {}
        qtype_totals = {
            "MCQ": {"correct": 0, "attempts": 0},
            "MULTIPLE CORRECT MCQ": {"correct": 0, "attempts": 0},
            "NUMERICAL TYPE": {"correct": 0, "attempts": 0},
        }

        # combine practice + competition sessions (already queried above)
        def _sess_key(session):
            try:
                return session.completed_at or session.started_at or timezone.now()
            except Exception:
                return timezone.now()

        sessions_all = sorted(
            list(practice_qs) + list(comp_qs),
            key=_sess_key,
            reverse=True,
        )

        recent_cards = []

        for index, session in enumerate(sessions_all):
            # attempts count
            try:
                attempts_count = session.attempts.count()
            except Exception:
                attempts_count = 0

            corr = getattr(session, "correct_count", 0) or 0
            total_correct += corr
            total_attempts += attempts_count

            session_type = session.__class__.__name__.lower()
            hub = "Competition" if session_type.startswith("competitionsession") else "Practice"

            # time spent
            duration_seconds = 0
            try:
                if session.completed_at and session.started_at:
                    duration_seconds = (session.completed_at - session.started_at).total_seconds()
                    total_time_seconds += duration_seconds
            except Exception:
                duration_seconds = 0

            # timeline / trend data
            when = None
            try:
                when = session.completed_at or session.started_at
                date_label = when.strftime("%b %d") if when else "-"
                trend_data.append({"date": date_label, "score_percent": getattr(session, "score", 0) or 0})
            except Exception:
                trend_data.append({"date": "-", "score_percent": 0})

            # subject aggregation for practice
            if session_type.startswith("practicesession"):
                subject = (getattr(session, "subject", None) or "Unknown").title()
                bucket = subject_totals.setdefault(subject, {"correct": 0, "attempts": 0})
                bucket["correct"] += corr
                bucket["attempts"] += attempts_count

            # competition aggregation
            if session_type.startswith("competitionsession"):
                comp_name = getattr(session, "competition_name", "Unknown")
                bucket = comp_totals.setdefault(comp_name, {"correct": 0, "attempts": 0})
                bucket["correct"] += corr
                bucket["attempts"] += attempts_count

                # question type breakdown
                try:
                    for attempt in session.attempts.select_related("question").all():
                        qtype = getattr(attempt.question, "question_type", "MCQ")
                        if qtype not in qtype_totals:
                            qtype_totals[qtype] = {"correct": 0, "attempts": 0}
                        qtype_totals[qtype]["attempts"] += 1
                        if attempt.is_correct:
                            qtype_totals[qtype]["correct"] += 1
                except Exception:
                    pass

            # cards for recent sessions
            if index < 5:
                row_date = when.strftime("%Y-%m-%d %H:%M") if when else "-"
                recent_cards.append({
                    "date": row_date,
                    "hub": hub,
                    "subject": getattr(session, "subject", "") or "",
                    "competition_name": getattr(session, "competition_name", "") or "",
                    "topic": getattr(session, "topic", "") or "",
                    "score": getattr(session, "score", 0) or 0,
                    "time_sec": int(duration_seconds),
                    "id": session.id,
                })

        total_sessions = len(sessions_all)
        trend_last10 = list(reversed(trend_data[:10]))

        def _avg(values):
            return round(sum(values) / len(values), 1) if values else 0

        # latest score heuristic
        latest_score = 0
        if sessions_all and hasattr(sessions_all[0], "score"):
            latest_score = getattr(sessions_all[0], "score", 0) or 0
        elif sessions_all and hasattr(sessions_all[0], "correct_count"):
            latest_attempts = getattr(sessions_all[0], "attempts", [])
            if latest_attempts and hasattr(latest_attempts, "count"):
                latest_attempts_count = latest_attempts.count()
                if latest_attempts_count > 0:
                    latest_score = round(
                        (getattr(sessions_all[0], "correct_count", 0) / latest_attempts_count) * 100,
                        1,
                    )

        recent5_avg = _avg([d["score_percent"] for d in trend_data[:5]])
        prev5_avg = _avg([d["score_percent"] for d in trend_data[5:10]]) if len(trend_data) > 5 else recent5_avg
        improvement = round(recent5_avg - prev5_avg, 1) if prev5_avg > 0 else 0

        overall_accuracy = round((total_correct / total_attempts) * 100, 1) if total_attempts > 0 else 0
        avg_time_per_question = round(total_time_seconds / total_attempts, 1) if total_attempts > 0 else 0

        subject_breakdown = {
            k: (round(v["correct"] / v["attempts"] * 100, 1) if v["attempts"] else 0)
            for k, v in subject_totals.items()
        }
        competition_breakdown = {
            k: (round(v["correct"] / v["attempts"] * 100, 1) if v["attempts"] else 0)
            for k, v in comp_totals.items()
        }
        question_type_breakdown = {
            k: (round(v["correct"] / v["attempts"] * 100, 1) if v["attempts"] else 0)
            for k, v in qtype_totals.items()
            if v["attempts"] > 0
        }

        context = {
            "student": student,
            "user": request.user,
            "school": school,
            "student_standard": student.standard,
            "student_section": student.section,

            # session / performance
            "total_sessions": total_sessions,
            "overall_accuracy": overall_accuracy,
            "avg_time_per_question": avg_time_per_question,
            "latest_score": latest_score,
            "improvement": improvement,
            "trend_data": trend_last10,
            "subject_breakdown": subject_breakdown,
            "competition_breakdown": competition_breakdown,
            "question_type_breakdown": question_type_breakdown,
            "recent_sessions": recent_cards,

            # ✅ the 3 numbers Feature Hub needs
            "practice_sessions_count": practice_session_count,
            "competition_sessions_count": competition_session_count,
            "assessments_active_count": assessments_active_count,

            "hide_sidebar": True,
        }
        return context

    except ClassAssessment.DoesNotExist:
        # Student isn't mapped to a class yet
        return {
            "student": None,
            "user": request.user,
            "school": school,
            "student_standard": None,
            "student_section": None,
            "total_sessions": 0,
            "overall_accuracy": 0,
            "avg_time_per_question": 0,
            "improvement": 0,
            "trend_data": [],
            "subject_breakdown": {},
            "competition_breakdown": {},
            "question_type_breakdown": {},
            "recent_sessions": [],

            # fallback zeros
            "practice_sessions_count": 0,
            "competition_sessions_count": 0,
            "assessments_active_count": 0,

            "error": "Student not found",
            "hide_sidebar": True,
        }

    except Exception as exc:
        # Hard fail-safe so dashboard still renders
        import traceback
        print(f"DEBUG: Student dashboard error: {exc}")
        traceback.print_exc()

        return {
            "student": student,
            "user": request.user,
            "school": school,
            "student_standard": getattr(student, "standard", None) if student else None,
            "student_section": getattr(student, "section", None) if student else None,
            "total_sessions": 0,
            "overall_accuracy": 0,
            "avg_time_per_question": 0,
            "improvement": 0,
            "trend_data": [],
            "subject_breakdown": {},
            "competition_breakdown": {},
            "question_type_breakdown": {},
            "recent_sessions": [],

            # also fallback zeros here
            "practice_sessions_count": 0,
            "competition_sessions_count": 0,
            "assessments_active_count": 0,

            "error": f"Error loading dashboard: {str(exc)}",
        }

    return context


@api_view(["GET"]) 
def get_student_progress(request):
    if request.user.is_anonymous or request.user.role != "teacher":
        return Response({"error": "Authentication required."}, status=status.HTTP_401_UNAUTHORIZED)

    student_id = request.GET.get("student_id")
    if not student_id:
        return Response({"error": "Missing field: student_id"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        # Ensure teacher and student are in same school and relation exists
        school = AccountAffiliation.objects.get(account=request.user).school
        
        # Support multiple ways to identify the student:
        # 1. ClassAssessment.id (numeric)
        # 2. account_id (numeric)
        # 3. email (string)
        target = None
        
        # Try to get by ClassAssessment.id (numeric)
        if student_id.isdigit():
            try:
                target = ClassAssessment.objects.select_related("account", "school").get(
                    id=int(student_id), 
                    role="student", 
                    school=school
                )
            except (ClassAssessment.DoesNotExist, ValueError, TypeError):
                pass
        
        # If not found by ClassAssessment.id, try by account_id (numeric)
        if not target and student_id.isdigit():
            try:
                target = ClassAssessment.objects.select_related("account", "school").get(
                    account_id=int(student_id), 
                    role="student", 
                    school=school
                )
            except (ClassAssessment.DoesNotExist, ValueError, TypeError):
                pass
        
        # If still not found, try by email
        if not target and '@' in student_id:
            try:
                from accounts.models import CustomUser
                student_account = CustomUser.objects.get(
                    email=student_id,
                    role="student"
                )
                target = ClassAssessment.objects.select_related("account", "school").filter(
                    account=student_account,
                    role="student",
                    school=school
                ).first()
            except (CustomUser.DoesNotExist, ValueError, TypeError):
                pass
        
        if not target:
            return Response({"error": "Student not found or you don't have permission to view this student's progress."}, 
                          status=status.HTTP_404_NOT_FOUND)
    except AccountAffiliation.DoesNotExist:
        return Response({"error": "School affiliation not found."}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    # Permission: teacher must be assigned to this student (if assignment exists)
    if target.teacher_id and target.teacher_id != request.user.pk:
        return Response({"error": "Not authorized to view this student's progress."}, status=status.HTTP_403_FORBIDDEN)

    # Build the same analytics as _get_student_dashboard_context but for target.account
    try:
        total_sessions = 0
        total_correct = 0
        total_attempts = 0
        total_time_seconds = 0

        trend_data = []
        subject_totals = {}
        comp_totals = {}
        qtype_totals = {
            "MCQ": {"correct": 0, "attempts": 0},
            "MULTIPLE CORRECT MCQ": {"correct": 0, "attempts": 0},
            "NUMERICAL TYPE": {"correct": 0, "attempts": 0},
        }

        try:
            from practicehub.models import PracticeSession
            practice_qs = PracticeSession.objects.filter(
                student=target.account,
                completed_at__isnull=False
            ).order_by("-completed_at")
        except Exception:
            practice_qs = []

        try:
            from competitionhub.models import CompetitionSession
            comp_qs = CompetitionSession.objects.filter(
                student=target.account,
                completed_at__isnull=False
            ).order_by("-completed_at")
        except Exception:
            comp_qs = []

        def _sess_key(session):
            try:
                return session.completed_at or session.started_at or timezone.now()
            except Exception:
                return timezone.now()

        sessions_all = sorted(list(practice_qs) + list(comp_qs), key=_sess_key, reverse=True)

        recent_cards = []
        for index, session in enumerate(sessions_all):
            try:
                attempts_count = session.attempts.count()
            except Exception:
                attempts_count = 0
            corr = getattr(session, "correct_count", 0) or 0
            total_correct += corr
            total_attempts += attempts_count
            session_type = session.__class__.__name__.lower()
            hub = "Competition" if session_type.startswith("competitionsession") else "Practice"

            duration_seconds = 0
            try:
                if session.completed_at and session.started_at:
                    duration_seconds = (session.completed_at - session.started_at).total_seconds()
                    total_time_seconds += duration_seconds
            except Exception:
                duration_seconds = 0

            when = None
            try:
                when = session.completed_at or session.started_at
                date_label = when.strftime("%b %d") if when else "-"
                trend_data.append({"date": date_label, "score_percent": getattr(session, "score", 0) or 0})
            except Exception:
                trend_data.append({"date": "-", "score_percent": 0})

            if session_type.startswith("practicesession"):
                subject = (getattr(session, "subject", None) or "Unknown").title()
                bucket = subject_totals.setdefault(subject, {"correct": 0, "attempts": 0})
                bucket["correct"] += corr
                bucket["attempts"] += attempts_count

            if session_type.startswith("competitionsession"):
                comp_name = getattr(session, "competition_name", "Unknown")
                bucket = comp_totals.setdefault(comp_name, {"correct": 0, "attempts": 0})
                bucket["correct"] += corr
                bucket["attempts"] += attempts_count
                try:
                    for attempt in session.attempts.select_related("question").all():
                        qtype = getattr(attempt.question, "question_type", "MCQ")
                        if qtype not in qtype_totals:
                            qtype_totals[qtype] = {"correct": 0, "attempts": 0}
                        qtype_totals[qtype]["attempts"] += 1
                        if attempt.is_correct:
                            qtype_totals[qtype]["correct"] += 1
                except Exception:
                    pass

            if index < 5:
                row_date = when.strftime("%Y-%m-%d %H:%M") if when else "-"
                recent_cards.append({
                    "date": row_date,
                    "hub": hub,
                    "subject": getattr(session, "subject", "") or "",
                    "competition_name": getattr(session, "competition_name", "") or "",
                    "topic": getattr(session, "topic", "") or "",
                    "score": getattr(session, "score", 0) or 0,
                    "time_sec": int(duration_seconds),
                    "id": session.id,
                })

        total_sessions = len(sessions_all)
        trend_last10 = list(reversed(trend_data[:10]))

        def _avg(values):
            return round(sum(values) / len(values), 1) if values else 0

        latest_score = 0
        if sessions_all and hasattr(sessions_all[0], 'score'):
            latest_score = getattr(sessions_all[0], 'score', 0) or 0
        elif sessions_all and hasattr(sessions_all[0], 'correct_count'):
            latest_attempts = getattr(sessions_all[0], 'attempts', [])
            if latest_attempts and hasattr(latest_attempts, 'count'):
                latest_attempts_count = latest_attempts.count()
                if latest_attempts_count > 0:
                    latest_score = round((getattr(sessions_all[0], 'correct_count', 0) / latest_attempts_count) * 100, 1)

        recent5_avg = _avg([d["score_percent"] for d in trend_data[:5]])
        prev5_avg = _avg([d["score_percent"] for d in trend_data[5:10]]) if len(trend_data) > 5 else recent5_avg
        improvement = round(recent5_avg - prev5_avg, 1) if prev5_avg > 0 else 0

        overall_accuracy = round((total_correct / total_attempts) * 100, 1) if total_attempts > 0 else 0
        avg_time_per_question = round(total_time_seconds / total_attempts, 1) if total_attempts > 0 else 0

        subject_breakdown = {k: (round(v["correct"] / v["attempts"] * 100, 1) if v["attempts"] else 0) for k, v in subject_totals.items()}
        competition_breakdown = {k: (round(v["correct"] / v["attempts"] * 100, 1) if v["attempts"] else 0) for k, v in comp_totals.items()}
        question_type_breakdown = {k: (round(v["correct"] / v["attempts"] * 100, 1) if v["attempts"] else 0) for k, v in qtype_totals.items() if v["attempts"] > 0}

        payload = {
            "student": {
                "id": target.id,
                "name": target.account.username,
                "email": target.account.email,
                "standard": target.standard,
                "section": target.section,
            },
            "total_sessions": total_sessions,
            "overall_accuracy": overall_accuracy,
            "avg_time_per_question": avg_time_per_question,
            "latest_score": latest_score,
            "improvement": improvement,
            "trend_data": trend_last10,
            "subject_breakdown": subject_breakdown,
            "competition_breakdown": competition_breakdown,
            "question_type_breakdown": question_type_breakdown,
            "recent_sessions": recent_cards,
        }

        return Response(payload, status=status.HTTP_200_OK)
    except Exception as exc:
        return Response({"error": str(exc)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

def dashboard(request):
    if request.user.is_anonymous:
        return redirect("/")

    if request.user.role == "student":
        school = AccountAffiliation.objects.get(account=request.user).school

        if school.uniqueSchoolCode == "adminSchool":
            student = ClassAssessment.objects.get(account=request.user)
            context = {
                "student": student,
                "user": request.user,
                "school": school,
            }
            return render(request, "schools/dash-special-student.html", context=context)

    if request.user.role == "principal":
        context = {
            "user": request.user,
        }
        try:
            school = AccountAffiliation.objects.get(account=request.user).school
            context["school"] = school
        except AccountAffiliation.DoesNotExist:
            context["school"] = None
        return render(request, "schools/dash-principal.html", context)

    if request.user.role == "teacher":
        context = _get_teacher_dashboard_context(request)
        selected_section = (request.GET.get("section") or "").strip()
        context["mobile_selected_section"] = selected_section
        template_name = (
            "schools/dash-teacher-mobile.html"
            if is_mobile_request(request)
            else "schools/dash-teacher-v2.html"
        )
        return render(request, template_name, context)

    if request.user.role == "student":
        context = _get_student_dashboard_context(request)
        selected_section = (request.GET.get("section") or "").strip()
        context["mobile_selected_section"] = selected_section
        try:
            template_name = (
                "schools/dash-student-mobile.html"
                if is_mobile_request(request)
                else "schools/dash-student-v2.html"
            )
            return render(request, template_name, context)
        except Exception as e:
            print(f"DEBUG: Template rendering error: {e}")
            import traceback
            traceback.print_exc()
            from django.http import HttpResponse
            return HttpResponse(f"Error loading dashboard: {str(e)}", status=500)

    return redirect("/")

@api_view(["POST"])
def fetch_class_data(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)
    
    # For teachers, fetch their directly assigned students
    # For principals, optionally filter by standard
    if request.user.role == "teacher":
        try:
            school = AccountAffiliation.objects.get(account=request.user).school
            standard = request.data.get("standard")  # Get standard from request
            
            # Get class assessments where this teacher is assigned
            class_assessments = ClassAssessment.objects.filter(
                school=school,
                teachers=request.user,
                account__role="student"
            )
            
            # Filter by standard if provided
            if standard:
                class_assessments = class_assessments.filter(standard=int(standard))
            
            # Get unique student accounts
            student_accounts = {ca.account for ca in class_assessments}
            
            if not student_accounts:
                # Fallback: get all students in the school
                student_accounts = set(AccountAffiliation.objects.filter(
                    school=school,
                    account__role="student"
                ).values_list('account', flat=True))
                
                if standard:
                    student_accounts = set(ClassAssessment.objects.filter(
                        school=school,
                        role="student",
                        standard=int(standard)
                    ).values_list('account', flat=True))

            if student_accounts:
                # Get the student details
                from accounts.models import CustomUser
                student_ids = [getattr(s, 'pk', getattr(s, 'id', None)) for s in student_accounts]
                student_ids = [sid for sid in student_ids if sid is not None]
                
                students = list(CustomUser.objects.filter(
                    pk__in=student_ids
                ).values('pk', 'username', 'email'))
                
                # Format the output to match the expected structure
                data_out = [
                    {
                        'id': None,  # No ClassAssessment ID available
                        'username': s['username'],
                        'email': s['email'],
                        'account_id': s['pk'],  # Use 'pk' instead of 'id'
                    }
                    for s in students
                ]
            else:
                # Final fallback: all student accounts affiliated with this school
                aff_qs = AccountAffiliation.objects.filter(
                    school=school, 
                    account__role="student"
                ).select_related('account')
                data_out = [
                    {
                        'id': None,  # no ClassAssessment row
                        'username': a.account.username,
                        'email': a.account.email,
                        'account_id': a.account.id,
                    }
                    for a in aff_qs
                ]

            # Absolute fallback: if still empty, return every student account in DB (same school filter may be misconfigured)
            if not data_out:
                try:
                    from accounts.models import CustomUser
                    all_students = CustomUser.objects.filter(role="student")
                    # only include those affiliated to this school if affiliation exists; otherwise include all
                    aff_map = {
                        a.account_id: a.school_id for a in AccountAffiliation.objects.filter(account__in=all_students)
                    }
                    data_out = [
                        {
                            'id': None,
                            'username': s.username,
                            'email': s.email,
                            'account_id': s.id,
                        }
                        for s in all_students if (aff_map.get(s.id) == getattr(school, 'id', None)) or (s.id in aff_map)
                    ]
                except Exception:
                    data_out = []
        except AccountAffiliation.DoesNotExist:
            return Response({"status": 404, "message": "School not found"}, status=404)
        except (ValueError, TypeError):
            return Response({"status": 400, "message": "Invalid standard"}, status=400)
            
    elif request.user.role == "principal":
        # ... (principal logic remains the same)
        try:
            standard = request.data.get("standard")
            school = AccountAffiliation.objects.get(account=request.user).school
            students = ClassAssessment.objects.filter(school=school, role="student")
            if standard:
                students = students.filter(standard=int(standard))
            students = students.annotate(username=F("account__username"))
            students = students.annotate(email=F("account__email"))
            return Response({"status": 200, "data": list(students.values('id', 'username', 'email', 'account_id'))})
        except AccountAffiliation.DoesNotExist:
            return Response({"status": 404, "message": "School not found"}, status=404)
        except (ValueError, TypeError):
            return Response({"status": 400, "message": "Invalid standard"}, status=400)
    else:
        return Response({"status": 403, "message": "Not authorized"}, status=403)

    if request.user.role == "teacher":
        return Response({"status": 200, "data": data_out})
    return Response({"status": 200, "data": list(students.values('id', 'username', 'email', 'account_id'))})


@api_view(["POST"])
def add_student(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    if not request.user.role == "principal":
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    data = request.data
    
    # Debug logging
    print(f"DEBUG: Received data: {data}")
    print(f"DEBUG: teacher_email value: '{data.get('teacher_email')}'")
    print(f"DEBUG: teacher_email type: {type(data.get('teacher_email'))}")

    try:
        standard = int(data.get("standard"))
        # Support both teacher_email (legacy) and teacher_emails (new)
        teacher_emails = data.get("teacher_emails") or data.get("teacher_email")
        name = data.get("name")
        phoneno = int(data.get("phoneno"))
        gender = (data.get("gender") or "").strip().lower()
        email = data.get("email")
        dob = data.get("dob")
        
        # Validate gender (case-insensitive)
        if gender not in ["male", "female", "other"]:
            return Response(
                {"status": 400, "message": "Gender must be male, female, or other"},
                status=400
            )
    except Exception as e:
        return Response(
            {"status": 400, "message": f"Missing or invalid fields: {str(e)}"},
            status=400,
        )

    if not validate_standard(standard):
        return Response(
            {"status": 400, "message": "Invalid standard"}, status=400
        )

    # Handle teacher emails (support both string and list)
    if not teacher_emails:
        return Response(
            {"status": 400, "message": "At least one teacher email is required"}, status=400
        )

    # Normalize teacher emails to a list
    if isinstance(teacher_emails, str):
        teacher_emails = [e.strip() for e in teacher_emails.split(",") if e.strip()]
    elif not isinstance(teacher_emails, list):
        return Response(
            {"status": 400, "message": "teacher_emails must be a string or list"}, status=400
        )

    # Get the school
    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response(
            {"status": 400, "message": "Your account is not associated with a school"}, status=400
        )

    # Find all valid teachers
    teachers = list(CustomUser.objects.filter(
        email__in=teacher_emails, 
        role="teacher",
        accountaffiliation__school=school
    ).distinct())

    # Check if any teachers were not found
    missing_emails = set(teacher_emails) - {t.email for t in teachers}
    if not teachers:
        return Response(
            {"status": 404, "message": "No valid teachers found with the provided emails"}, status=404
        )

    # Check if the student already exists
    if CustomUser.objects.filter(email=email, role="student").exists():
        return Response(
            {"status": 400, "message": "Student with this email already exists"},
            status=400,
        )

    studentAccount = CustomUser(
        email=email,
        username=name,
        phoneno=phoneno,
        role="student",
        gender=gender,
        dob=dob,
    )

    # Create password from first four letters of name (capitalized) + year of birth
    password = create_default_password(name, dob)
    studentAccount.set_password(password)

    studentAccount.save()

    AccountAffiliation(school=school, account=studentAccount).save()

    # Create a ClassAssessment entry for the student
    # Check if the class assessment already exists
    if ClassAssessment.objects.filter(
        account=studentAccount,  # Use the studentAccount object
        school=school,
        standard=standard,
        role="student",
    ).exists():
        return Response(
            {"status": 400, "message": "Class assessment already exists"}, status=400
        )

    # Create class assessment with first teacher for backward compatibility
    class_assessment = ClassAssessment(
        school=school,
        standard=standard,
        role="student",
        account=studentAccount,
        teacher=teachers[0],  # Keep for backward compatibility
    )
    class_assessment.save()
    
    # Add all teachers to the M2M relationship
    class_assessment.teachers.add(*teachers)

    return Response({"status": 200, "message": "Student added successfully"})


@api_view(["POST"])
def add_teacher(request):
    try:
        if request.user.is_anonymous:
            return Response({"status": 401, "message": "User not authenticated"}, status=401)

        if request.user.role != "principal":
            return Response({"status": 403, "message": "Only principals can add teachers"}, status=403)

        data = request.data
        
        # Validate required fields
        required_fields = ["name", "phoneno", "gender", "email", "dob"]
        missing_fields = [field for field in required_fields if not data.get(field)]
        if missing_fields:
            return Response(
                {"status": 400, "message": f"Missing required fields: {', '.join(missing_fields)}"},
                status=400,
            )

        # Get field values with validation
        name = data["name"].strip()
        try:
            phoneno = int(data["phoneno"])
        except (ValueError, TypeError):
            return Response(
                {"status": 400, "message": "Phone number must be a number"},
                status=400,
            )
            
        gender = data["gender"].lower()
        if gender not in ["m", "f", "o"]:
            return Response(
                {"status": 400, "message": "Invalid gender. Must be 'm', 'f', or 'o'"},
                status=400,
            )
            
        email = data["email"].strip().lower()
        if CustomUser.objects.filter(email=email).exists():
            return Response(
                {"status": 400, "message": "Email already exists"},
                status=400,
            )
            
        try:
            dob = data["dob"]  # Will be validated by the model
        except ValueError as e:
            return Response(
                {"status": 400, "message": f"Invalid date format: {str(e)}"},
                status=400,
            )

        # Get school
        try:
            school_affiliation = AccountAffiliation.objects.get(account=request.user)
            school = school_affiliation.school
        except AccountAffiliation.DoesNotExist:
            return Response(
                {"status": 404, "message": "Principal is not associated with any school"},
                status=404,
            )

        # Create teacher account
        teacher = CustomUser(
            email=email,
            username=name,
            phoneno=phoneno,
            role="teacher",
            gender=gender,
            dob=dob,
        )
        
        # Generate and set password
        password = create_default_password(name, dob)
        teacher.set_password(password)
        
        # Save the teacher and create school affiliation
        teacher.save()
        AccountAffiliation.objects.create(school=school, account=teacher)
        
        return Response({
            "status": 201, 
            "message": "Teacher added successfully",
            "data": {
                "email": email,
                "temporary_password": password  # In production, send this via email instead
            }
        }, status=201)
        
    except Exception as e:
        return Response(
            {"status": 500, "message": f"An error occurred: {str(e)}"},
            status=500,
        )

    return Response({"status": 200, "message": "Teacher added successfully"})


@api_view(["DELETE"])
def delete_student(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    if not request.user.role == "principal":
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    data = request.data

    try:
        name = data.get("name")
        email = data.get("email")
    except:
        return Response(
            {"status": 400, "message": "Missing required fields in request body"},
            status=400,
        )

    studentAccount = CustomUser(email=email, username=name, role="student")
    studentAccount.delete()

    return Response({"status": 200, "message": "Student record deleted successfully"})


@api_view(["DELETE"])
def delete_teacher(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)
    if not request.user.role == "principal":
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    data = request.data
    try:
        name = data.get("name")
        email = data.get("email")
    except:
        return Response(
            {"status": 400, "message": "Missing required fields in response body"},
            status=400,
        )

    teacherAccount = CustomUser(email=email, username=name, role="teacher")
    teacherAccount.delete()

    return Response({"status": 200, "message": "Teacher record deleted successfully"})


@api_view(["PUT"])
def update_student(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)
    if not request.user.role == "principal":
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    data = request.data

    try:
        email = data.get("email")
        updates = data.get("updates")
    except:
        return Response(
            {"status": 400, "message": "Missing required fields in response body"},
            status=400,
        )

    try:
        studentAccount = CustomUser.objects.get(email=email, role="student")
        classAssessment = ClassAssessment.objects.get(
            account=studentAccount, role="student"
        )
        for key, value in updates.items():
            if key == "phoneno":
                value = int(value)
                setattr(studentAccount, key, value)
            if key == "standard":
                if not validate_standard(int(value)):
                    return Response(
                        {"status": 400, "message": "Enter valid standard value"},
                        status=400,
                    )
                value = int(value)
                setattr(classAssessment, key, value)
            if key in ["teacher_email", "teacher_emails"]:
                # Handle both teacher_email (legacy) and teacher_emails (new)
                teacher_emails = value
                
                # Normalize to list
                if isinstance(teacher_emails, str):
                    teacher_emails = [e.strip() for e in teacher_emails.split(",") if e.strip()]
                elif not isinstance(teacher_emails, list):
                    return Response(
                        {"status": 400, "message": "teacher_emails must be a string or list"},
                        status=400,
                    )
                
                # Get the school
                try:
                    school = AccountAffiliation.objects.get(account=request.user).school
                except AccountAffiliation.DoesNotExist:
                    return Response(
                        {"status": 400, "message": "Your account is not associated with a school"},
                        status=400,
                    )
                
                # Find all valid teachers
                teachers = list(CustomUser.objects.filter(
                    email__in=teacher_emails,
                    role="teacher",
                    accountaffiliation__school=school
                ).distinct())
                
                if not teachers:
                    return Response(
                        {"status": 404, "message": "No valid teachers found with the provided emails"},
                        status=404,
                    )
                
                # Update the legacy teacher field (first teacher for backward compatibility)
                classAssessment.teacher = teachers[0]
                
                # Update the M2M relationship
                classAssessment.teachers.set(teachers)
                
                # Skip further processing for this key
                continue
            if key == "dob":
                try:
                    value = datetime.strptime(value, "%Y-%m-%d").date()
                    setattr(studentAccount, key, value)
                except ValueError:
                    return Response(
                        {
                            "status": 400,
                            "message": "Invalid date format. Use YYYY-MM-DD.",
                        },
                        status=400,
                    )
            if key == "username":
                if not value:
                    return Response(
                        {"status": 400, "message": "Username cannot be empty"},
                        status=400,
                    )
                setattr(studentAccount, key, value)
            if key == "gender":
                if value not in ["m", "f", "p", "o"]:
                    return Response(
                        {
                            "status": 400,
                            "message": "Gender can only be 'm' or 'f' or 'p' or 'o'",
                        },
                        status=400,
                    )
                setattr(studentAccount, key, value)

        studentAccount.save()
        classAssessment.save()
    except CustomUser.DoesNotExist:
        return Response({"status": 404, "message": "Student not found"}, status=404)
    except ClassAssessment.DoesNotExist:
        return Response(
            {"status": 404, "message": "Class assessment not found"}, status=404
        )
    except Exception as e:
        return Response(
            {"status": 400, "message": f"Error updating student: {str(e)}"},
            status=400,
        )

    return Response({"status": 200, "message": "Student record updated successfully"})


@api_view(["PUT"])
def update_teacher(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)
    if not request.user.role == "principal":
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    data = request.data

    try:
        email = data.get("email")
        updates = data.get("updates")
    except:
        return Response(
            {"status": 400, "message": "Missing required fields in response body"},
            status=400,
        )

    try:
        teacherAccount = CustomUser.objects.get(email=email, role="teacher")
        for key, value in updates.items():
            if key == "phoneno":
                value = int(value)
            if key == "username":
                if not value:
                    return Response(
                        {"status": 400, "message": "Username cannot be empty"},
                        status=400,
                    )
            if key == "gender":
                if value not in ["m", "f", "p", "o"]:
                    return Response(
                        {
                            "status": 400,
                            "message": "Gender can only be 'm' or 'f' or 'p' or 'o'",
                        },
                        status=400,
                    )
            if key == "dob":
                try:
                    value = datetime.strptime(value, "%Y-%m-%d").date()
                except ValueError:
                    return Response(
                        {
                            "status": 400,
                            "message": "Invalid date format. Use YYYY-MM-DD.",
                        },
                        status=400,
                    )
            setattr(teacherAccount, key, value)
        teacherAccount.save()
    except CustomUser.DoesNotExist:
        return Response({"status": 404, "message": "Teacher not found"}, status=404)

    return Response({"status": 200, "message": "Teacher record updated successfully"})


@api_view(["POST"])
def bulk_add_student(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    if "file" not in request.FILES:
        return Response({"status": 400, "message": "No file uploaded"}, status=400)

    file = request.FILES["file"]

    try:
        if file.name.endswith(".csv"):
            df = pd.read_csv(file)
        elif file.name.endswith(".xlsx"):
            df = pd.read_excel(file)
        elif file.name.endswith(".json"):
            df = pd.read_json(file)
        else:
            return Response(
                {"status": 400, "message": "Unsupported file format"}, status=400
            )
    except Exception as e:
        return Response({"status": 400, "message": "Error reading file"}, status=400)

    required_columns = {
        "name",
        "phoneno",
        "gender",
        "email",
        "dob",
        "standard",
        "teacher_email",
    }
    if not required_columns.issubset(df.columns):
        return Response(
            {"status": 400, "message": "Missing required columns in file"}, status=400
        )

    data = df.to_dict(orient="records")

    school = AccountAffiliation.objects.get(account=request.user).school

    for student in data:
        try:
            # Check if the student already exists
            if CustomUser.objects.filter(
                email=student["email"], role="student"
            ).exists():
                return Response(
                    {
                        "status": 400,
                        "message": f"Student with email {student['email']} already exists",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Find the teacher
            try:
                teacher = CustomUser.objects.get(email=student["teacher_email"], role="teacher")
            except CustomUser.DoesNotExist:
                return Response(
                    {
                        "status": 404,
                        "message": f"Teacher with email {student['teacher_email']} not found",
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )

            studentAccount = CustomUser(
                email=student["email"],
                username=student["name"],
                phoneno=int(student["phoneno"]),
                role="student",
                gender=student["gender"],
                dob=student["dob"],
            )
            # Create password from first four letters of name (capitalized) + year of birth
            password = create_default_password(student["name"], student["dob"])
            studentAccount.set_password(password)
            studentAccount.save()

            AccountAffiliation(school=school, account=studentAccount).save()
            # Check if the class assessment already exists
            if ClassAssessment.objects.filter(
                school=school,
                standard=int(student["standard"]),
                account=studentAccount,
                role="student",
            ).exists():
                return Response(
                    {
                        "status": 400,
                        "message": f"Class assessment for {student['name']} already exists",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
            # Create a ClassAssessment entry for the student
            ClassAssessment(
                school=school,
                standard=int(student["standard"]),
                role="student",
                account=studentAccount,
                teacher=teacher,
            ).save()
        except Exception as e:
            return Response(
                {"status": 400, "message": f"Error adding student: {student['name']}"},
                status=400,
            )

    return Response({"status": 200, "data": data})

@api_view(["POST"])
def add_event(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    if not request.user.role == "principal" and not request.user.role == "teacher":
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    try:
        # Handle both JSON and FormData
        if request.content_type and 'multipart' in request.content_type:
            # Handle FormData (file upload)
            eventName = request.POST.get("eventName")
            description = request.POST.get("description")
            date = request.POST.get("date")
            image = request.FILES.get("image")
        else:
            # Handle JSON
            data = request.data
            eventName = data.get("eventName")
            description = data.get("description")
            date = data.get("date")
            image = request.FILES.get("image")  # Still check for files even in JSON case

        print(f"DEBUG: Add event request - eventName: {eventName}, has_image: {image is not None}")

    except Exception as e:
        print(f"DEBUG: Error parsing request: {e}")
        return Response({"status": 400, "message": "Invalid request format"}, status=400)

    # Validate required fields
    if not all([eventName, description, date]):
        return Response(
            {"status": 400, "message": "Missing required fields: eventName, description, date"},
            status=400
        )

    date = datetime.strptime(date, "%Y-%m-%d").date()

    school = AccountAffiliation.objects.get(account=request.user).school
    event = Event(
        school=school,
        eventName=eventName,
        description=description,
        date=date,
        image=image,  # Save the uploaded image
    )
    event.save()

    print(f"DEBUG: Event saved - ID: {event.id}, image: {event.image}")

    send_event_email(event)
    
    # 🔔 Notify all users in this school about the new event
    notify_school_event(event)

    return Response({"status": 200, "message": "Event added successfully"})


@api_view(["GET"])
def get_events(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response({"status": 404, "message": "School not found"}, status=404)

    events = Event.objects.filter(school=school).order_by("-date")

    data = []
    for e in events:
        data.append({
            "id": e.id,
            "eventName": e.eventName,
            "description": e.description,
            "date": e.date,
            # make image absolute URL
            "image": request.build_absolute_uri(e.image.url) if e.image else None,
        })

    return Response({"status": 200, "data": data})


@api_view(["DELETE"])
def delete_event(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    if not request.user.role == "principal" and not request.user.role == "teacher":
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    try:
        data = request.body
        data = json.loads(data)
        event_id = data.get("event_id")
    except json.JSONDecodeError:
        return Response({"status": 400, "message": "Invalid JSON format"}, status=400)
    except KeyError:
        return Response(
            {"status": 400, "message": "Missing required fields"}, status=400
        )

    try:
        event = Event.objects.get(id=event_id)
        event.delete()
    except Event.DoesNotExist:
        return Response({"status": 404, "message": "Event not found"}, status=404)

    return Response({"status": 200, "message": "Event deleted successfully"})


@api_view(["POST"])
def update_fee_status(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)
    if request.user.role not in ["teacher", "principal"]:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)
    data = request.data
    try:
        student_id = data.get("student_id")
        fee_amount = data.get("fee_amount")
        due_date = data.get("due_date")
        payment_date = data.get("payment_date")  # optional
        status_value = data.get("status")
        if not (student_id and fee_amount and due_date and status_value):
            return Response(
                {"status": 400, "message": "Missing required fields"}, status=400
            )
    except Exception as e:
        return Response({"status": 400, "message": "Invalid input"}, status=400)

    try:
        student = CustomUser.objects.get(id=student_id, role="student")
    except CustomUser.DoesNotExist:
        return Response({"status": 404, "message": "Student not found"}, status=404)

    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response({"status": 404, "message": "School not found"}, status=404)

    try:
        due_date_obj = datetime.strptime(due_date, "%Y-%m-%d").date()
    except ValueError:
        return Response(
            {"status": 400, "message": "Invalid due_date format. Use YYYY-MM-DD."},
            status=400,
        )

    # Check for an existing fee entry for same student, school, and same due_date month/year
    existing_fee = FeeStatus.objects.filter(
        student=student,
        school=school,
        due_date__year=due_date_obj.year,
        due_date__month=due_date_obj.month,
    ).first()

    if existing_fee:
        # Update record if it exists
        existing_fee.fee_amount = fee_amount
        existing_fee.due_date = due_date_obj
        if payment_date:
            try:
                payment_date_obj = datetime.strptime(payment_date, "%Y-%m-%d").date()
                existing_fee.payment_date = payment_date_obj
            except ValueError:
                return Response(
                    {
                        "status": 400,
                        "message": "Invalid payment_date format. Use YYYY-MM-DD.",
                    },
                    status=400,
                )
        else:
            existing_fee.payment_date = None
        existing_fee.status = status_value
        existing_fee.save()
        return Response(
            {"status": 200, "message": "FeeStatus updated successfully"}, status=200
        )
    else:
        # Create new fee record
        fee_data = {
            "school": school,
            "student": student,
            "fee_amount": fee_amount,
            "due_date": due_date_obj,
            "status": status_value,
        }
        if payment_date:
            try:
                payment_date_obj = datetime.strptime(payment_date, "%Y-%m-%d").date()
                fee_data["payment_date"] = payment_date_obj
            except ValueError:
                return Response(
                    {
                        "status": 400,
                        "message": "Invalid payment_date format. Use YYYY-MM-DD.",
                    },
                    status=400,
                )
        fee_status = FeeStatus(**fee_data)
        fee_status.save()

@api_view(["POST"])
def get_fee_status(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)
    if request.user.role in ["teacher", "principal"]:
        data = request.data
        standard = None
        if data.get("standard"):
            try:
                standard = int(data.get("standard"))
            except Exception:
                return Response(
                    {"status": 400, "message": "Invalid standard input"}, status=400
                )

        try:
            school = AccountAffiliation.objects.get(account=request.user).school
        except AccountAffiliation.DoesNotExist:
            return Response({"status": 404, "message": "School not found"}, status=404)

        # Get students based on user role
        if request.user.role == "teacher":
            # For teachers, get their directly assigned students
            students_qs = request.user.students.filter(school=school)
            if standard:
                students_qs = students_qs.filter(standard=standard)
        else:
            # For principals, get all students, optionally filtered by standard
            students_qs = ClassAssessment.objects.filter(school=school, role="student")
            if standard:
                students_qs = students_qs.filter(standard=standard)
        if not students_qs.exists():
            return Response(
                {"status": 404, "message": "No students found for the given class"},
                status=404,
            )

        result = []
        for assessment in students_qs:
            student = assessment.account
            last_fee = (
                FeeStatus.objects.filter(student=student, payment_date__isnull=False)
                .order_by("-payment_date")
                .first()
            )
            if last_fee:
                fee_data = {
                    "student": student.username,
                    "email": student.email,
                    "fee_amount": last_fee.fee_amount,
                    "due_date": last_fee.due_date,
                    "payment_date": last_fee.payment_date,
                    "status": last_fee.status,
                }
            else:
                fee_data = {
                    "student": student.username,
                    "email": student.email,
                    "message": "No fee payment found",
                }
            result.append(fee_data)
        return Response({"status": 200, "data": result}, status=200)

    elif request.user.role == "student":
        try:
            last_paid_fee = (
                FeeStatus.objects.filter(
                    student=request.user, payment_date__isnull=False
                )
                .order_by("-payment_date")
                .first()
            )
            if not last_paid_fee:
                return Response(
                    {"status": 404, "message": "No fee payment found"}, status=404
                )
            fee_data = {
                "fee_amount": last_paid_fee.fee_amount,
                "due_date": last_paid_fee.due_date,
                "payment_date": last_paid_fee.payment_date,
                "status": last_paid_fee.status,
            }
            return Response({"status": 200, "data": fee_data}, status=200)
        except Exception:
            return Response(
                {"status": 400, "message": "Error retrieving fee status"}, status=400
            )
    else:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)


@api_view(["POST"])
def add_attendance(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    if request.user.role not in ["teacher", "principal"]:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    try:
        attendance_records = request.data
        if not isinstance(attendance_records, dict):
            return Response(
                {
                    "status": 400,
                    "message": "Expected an object with attendance records",
                },
                status=400,
            )
    except Exception:
        return Response({"status": 400, "message": "Invalid input"}, status=400)

    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response({"status": 404, "message": "School not found"}, status=404)

    for student_email, status_value in attendance_records.items():
        if status_value not in ["P", "A"]:
            return Response(
                {
                    "status": 400,
                    "message": f"Invalid attendance status for {student_email}: {status_value}",
                },
                status=400,
            )
        
        try:
            student = CustomUser.objects.get(email=student_email)
            attendance = Attendance(school=school, student=student, status=status_value, marked_at=timezone.now())
            attendance.save()
            
            # Send notification to student
            status_display = "present" if status_value == "P" else "absent"
            notify_student_attendance(
                student=student,
                status_value=status_display,
                date_str=timezone.now().date().isoformat()
            )
        except CustomUser.DoesNotExist:
            return Response(
                {
                    "status": 404,
                    "message": f"Student with email {student_email} not found",
                },
                status=404,
            )

    return Response(
        {"status": 200, "message": "Attendance records added successfully"}, status=200
    )


@api_view(["POST"])
def change_password(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    try:
        data = request.data
        old_password = data.get("old_password")
        new_password = data.get("new_password")

        if not old_password or not new_password:
            return Response(
                {"status": 400, "message": "Missing password fields"}, status=400
            )

        user = request.user
        if not user.check_password(old_password):
            return Response(
                {"status": 400, "message": "Invalid old password"}, status=400
            )

        user.set_password(new_password)
        user.save()
        return Response({"status": 200, "message": "Password updated successfully"})

    except Exception as e:
        return Response({"status": 400, "message": str(e)}, status=400)


@api_view(["GET"])
def get_attendance(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    data = request.GET
    try:
        month = int(data.get("month"))
        if month < 1 or month > 12:
            return Response({"status": 400, "message": "Invalid month"}, status=400)
    except:
        return Response(
            {"status": 400, "message": "Month parameter required"}, status=400
        )

    if request.user.role in ["teacher", "principal"]:
        standard = None
        if data.get("standard"):
            try:
                standard = int(data.get("standard"))
            except:
                return Response(
                    {"status": 400, "message": "Invalid standard"}, status=400
                )

        try:
            school = AccountAffiliation.objects.get(account=request.user).school
            # Get students based on user role
            if request.user.role == "teacher":
                # Get class assessments where this teacher is assigned
                class_assessments = ClassAssessment.objects.filter(
                    school=school,
                    teachers=request.user,
                    role="student"
                )
                if standard:
                    class_assessments = class_assessments.filter(standard=standard)
                # Get unique student accounts
                students = list({ca.account for ca in class_assessments})
            else:
                # For principals, get all students, optionally filtered by standard
                students_qs = ClassAssessment.objects.filter(
                    school=school, 
                    role="student"
                )
                if standard:
                    students_qs = students_qs.filter(standard=standard)
                students = list({ca.account for ca in students_qs})

            result = []
            for student in students:
                # Get the student's standard from their class assessment
                student_standard = ClassAssessment.objects.filter(
                    school=school,
                    account=student,
                    role="student"
                ).first()
                standard = student_standard.standard if student_standard else None
                present_count = Attendance.objects.filter(
                    school=school, student=student, date__month=month, status="P"
                ).count()

                absent_count = Attendance.objects.filter(
                    school=school, student=student, date__month=month, status="A"
                ).count()

                # Get the latest attendance record for this student in this month
                latest_attendance = Attendance.objects.filter(
                    school=school, student=student, date__month=month
                ).order_by('-marked_at').first()

                print(f"DEBUG: Student {student.username} - Latest attendance query result: {latest_attendance}")
                if latest_attendance:
                    print(f"DEBUG: Latest attendance marked_at: {latest_attendance.marked_at}")

                last_marked_time = None
                if latest_attendance:
                    last_marked_time = latest_attendance.marked_at.strftime("%Y-%m-%d %H:%M:%S")

                print(f"DEBUG: Student {student.username} - last_marked_time: {last_marked_time}")

                result.append(
                    {
                        "student_name": student.username,
                        "email": student.email,
                        "standard": standard,
                        "present_days": present_count,
                        "absent_days": absent_count,
                        "last_marked_at": last_marked_time,
                    }
                )

            return Response({"status": 200, "data": result})

        except AccountAffiliation.DoesNotExist:
            return Response({"status": 404, "message": "School not found"}, status=404)

    elif request.user.role == "student":
        try:
            present_count = Attendance.objects.filter(
                student=request.user, date__month=month, status="P"
            ).count()

            absent_count = Attendance.objects.filter(
                student=request.user, date__month=month, status="A"
            ).count()

            # Get the latest attendance record for this student in this month
            latest_attendance = Attendance.objects.filter(
                student=request.user, date__month=month
            ).order_by('-marked_at').first()

            last_marked_time = None
            latest_status = None  # <-- Add this
            if latest_attendance:
                last_marked_time = latest_attendance.marked_at.strftime("%Y-%m-%d %H:%M:%S")
                latest_status = latest_attendance.get_status_display() # <-- And this to get "Present" or "Absent"

            return Response(
                {
                    "status": 200,
                    "data": {
                        "present_days": present_count,
                        "absent_days": absent_count,
                        "month": month,
                        "last_marked_at": last_marked_time,
                        "latest_status": latest_status, # <-- Add this to the response
                    },
                }
            )

        except Exception as e:
            return Response({"status": 400, "message": str(e)}, status=400)

    return Response({"status": 401, "message": "Unauthorized role"}, status=401)


@api_view(["GET"])
def get_all_students(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    if request.user.role != "principal":
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    try:
        school = AccountAffiliation.objects.get(account=request.user).school

        # Get filter params
        standard = request.GET.get("standard")
        search_query = request.GET.get("search", "").strip()

        # Build base query
        students = ClassAssessment.objects.filter(school=school, role="student")

        # Apply search filter
        if search_query:
            students = students.filter(
                Q(account__username__icontains=search_query) |
                Q(account__email__icontains=search_query)
            )

        # Apply standard filter
        if standard:
            try:
                standard = int(standard)
                students = students.filter(standard=standard)
            except ValueError:
                return Response(
                    {"status": 400, "message": "Invalid standard parameter"}, status=400
                )

        # Get all students with their details
        students_data = []
        for student in students.select_related('account', 'teacher').prefetch_related('teachers'):
            try:
                # Skip if account is not properly linked
                if not hasattr(student, 'account') or not student.account:
                    continue
                    
                # Get all teachers for this student
                teachers = student.teachers.all()
                teacher_emails = [t.email for t in teachers if hasattr(t, 'email') and t.email]
                
                # For backward compatibility, include the legacy teacher email if it exists
                legacy_teacher_email = ''
                if hasattr(student, 'teacher') and student.teacher and hasattr(student.teacher, 'email'):
                    legacy_teacher_email = student.teacher.email
                    if legacy_teacher_email and legacy_teacher_email not in teacher_emails:
                        teacher_emails.insert(0, legacy_teacher_email)
                
                student_data = {
                    "id": student.id,
                    "username": getattr(student.account, 'username', ''),
                    "email": getattr(student.account, 'email', ''),
                    "phoneno": getattr(student.account, 'phoneno', ''),
                    "gender": getattr(student.account, 'gender', ''),
                    "dob": str(getattr(student.account, 'dob', '')),
                    "standard": getattr(student, 'standard', ''),
                    "section": getattr(student, 'section', ''),
                    "teacher_emails": teacher_emails,
                    # For backward compatibility
                    "teacher_email": legacy_teacher_email,
                }
                students_data.append(student_data)
                
            except Exception as e:
                logger.error(f"Error processing student {getattr(student, 'id', 'unknown')}: {str(e)}")
            
        return Response({"status": 200, "data": students_data})

    except AccountAffiliation.DoesNotExist:
        return Response({"status": 404, "message": "School not found"}, status=404)
    except Exception as e:
        return Response({"status": 500, "message": str(e)}, status=500)


@api_view(["GET"])
def get_all_teachers(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    if request.user.role != "principal":
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    try:
        school = AccountAffiliation.objects.get(account=request.user).school
        teachers = AccountAffiliation.objects.filter(
            school=school, account__role="teacher"
        ).annotate(
            username=F("account__username"),
            email=F("account__email"),
            phoneno=F("account__phoneno"),
            gender=F("account__gender"),
            dob=F("account__dob"),
        )
        # Get student assignments for each teacher
        teacher_data = []
        for teacher in teachers:
            # Get students assigned to this teacher through ClassAssessment
            assigned_classes = ClassAssessment.objects.filter(
                school=school,
                teachers=teacher.account
            ).select_related('account')
            
            # Get unique student accounts
            assigned_students = set(ca.account for ca in assigned_classes if ca.account.role == 'student')
            student_count = len(assigned_students)
            
            # Get unique standards from the assigned classes
            standards = list(set(ca.standard for ca in assigned_classes))

            teacher_dict = {
                "username": teacher.username,
                "email": teacher.email,
                "phoneno": teacher.phoneno,
                "gender": teacher.gender,
                "dob": teacher.dob,
                "assigned_students_count": student_count,
                "assigned_standards": sorted(standards),
            }

            teacher_data.append(teacher_dict)

        print(f"DEBUG get_all_teachers: Found {len(teacher_data)} teachers")
        print(f"DEBUG get_all_teachers: Sample data: {teacher_data[:1] if teacher_data else 'No data'}")

        return Response({"status": 200, "data": teacher_data})

    except AccountAffiliation.DoesNotExist:
        return Response({"status": 404, "message": "School not found"}, status=404)


@api_view(["POST"])
def send_montly_attendance_mail(request):
    if request.user.is_anonymous:
        return Response({"status": 401, "message": "Unauthorized"}, status=401)

    if request.user.role != "principal":
        return Response({"status": 401, "message": "Unauthorized"}, status=401)
    try:
        send_attendance_email()
    except Exception as e:
        return Response(
            {"status": 500, "message": f"Error sending email: {str(e)}"}, status=500
        )
    return Response(
        {"status": 200, "message": "Monthly attendance email sent successfully"}
    )

def teacher_dashboard_v2(request):
    if request.user.is_anonymous:
        return redirect("/")

    if getattr(request.user, "role", None) != "teacher":
        return redirect("dashboard")

    context = _get_teacher_dashboard_context(request)
    selected_section = (request.GET.get("section") or "").strip()
    context["mobile_selected_section"] = selected_section
    template_name = (
        "schools/dash-teacher-mobile.html"
        if is_mobile_request(request)
        else "schools/dash-teacher-v2.html"
    )
    return render(request, template_name, context)





def teacher_dashboard_legacy(request):
    if request.user.is_anonymous:
        return redirect("/")

    if getattr(request.user, "role", None) != "teacher":
        return redirect("dashboard")

    context = _get_teacher_dashboard_context(request)
    return render(request, "schools/dash-teacher.html", context)







def student_dashboard_legacy(request):
    if request.user.is_anonymous:
        return redirect("/")

    if getattr(request.user, "role", None) != "student":
        return redirect("dashboard")

    context = _get_student_dashboard_context(request)
    return render(request, "schools/dash-student.html", context)


@require_POST
@login_required
def student_add_teacher(request):
    """
    Student links an EXISTING teacher (same school) to themselves.
    No account creation, only relationship linking.
    """
    student_user = request.user

    # Role guard: only students may call this
    if getattr(student_user, "role", None) != "student":
        return JsonResponse(
            {"status": 403, "message": "Only students can perform this action"},
            status=403
        )

    # Parse JSON body
    try:
        body = json.loads(request.body.decode('utf-8'))
    except Exception:
        return JsonResponse({"status": 400, "message": "Invalid request"}, status=400)

    # Get and validate teacher email
    teacher_email = body.get('teacher_email', '').strip().lower()
    if not teacher_email:
        return JsonResponse({"status": 400, "message": "Teacher email is required"}, status=400)

    # Find the teacher user
    try:
        teacher_user = CustomUser.objects.get(
            email__iexact=teacher_email,
            role='teacher',
            is_active=True
        )
    except CustomUser.DoesNotExist:
        return JsonResponse(
            {"status": 404, "message": "Teacher not found with this email"},
            status=404
        )

    # Verify school affiliation for both users
    try:
        student_affiliation = AccountAffiliation.objects.get(account=student_user)
        teacher_affiliation = AccountAffiliation.objects.get(account=teacher_user)
        
        if student_affiliation.school != teacher_affiliation.school:
            return JsonResponse(
                {"status": 403, "message": "Teacher is not from your school"},
                status=403
            )
            
    except AccountAffiliation.DoesNotExist:
        return JsonResponse(
            {"status": 400, "message": "School affiliation error"},
            status=400
        )

    # Get or create the student's ClassAssessment record
    try:
        class_assessment = ClassAssessment.objects.get(account=student_user)
    except ClassAssessment.DoesNotExist:
        return JsonResponse(
            {"status": 404, "message": "Student record not found"},
            status=404
        )

    # Check if teacher is already linked
    if class_assessment.teachers.filter(pk=teacher_user.pk).exists():
        return JsonResponse(
            {"status": 409, "message": "This teacher is already linked to you"},
            status=409
        )

    # Add the teacher
    try:
        class_assessment.teachers.add(teacher_user)
        class_assessment.save()
        return JsonResponse({
            "status": 200,
            "message": f"Successfully linked {teacher_user.get_full_name() or teacher_email}"
        })
    except Exception as e:
        logger.error(f"Error linking teacher: {str(e)}")
        return JsonResponse(
            {"status": 500, "message": "Failed to link teacher"},
            status=500
        )

    # 3. Get the student's ClassAssessment row for this school
    class_assessment = ClassAssessment.objects.filter(
        school=student_school,
        account=user,
        role="student"
    ).first()

    if not class_assessment:
        return JsonResponse(
            {
                "error": (
                    "Your class profile is not set up yet. "
                    "Please contact your teacher or school admin."
                )
            },
            status=400
        )

    # 4. Check if already linked
    if class_assessment.teachers.filter(id=teacher_user.id).exists():
        return JsonResponse(
            {"message": "This teacher is already linked to you."},
            status=200
        )

    # 5. Link!
    class_assessment.teachers.add(teacher_user)

    return JsonResponse(
        {
            "message": "Teacher linked successfully.",
            "teacher_name": teacher_user.full_name if hasattr(teacher_user, "full_name") else teacher_user.email,
            "teacher_email": teacher_user.email,
        },
        status=200
    )


@require_POST
@login_required
@transaction.atomic
def teacher_add_student(request):
    """
    Links a student to the current teacher.
    If the student's ClassAssessment doesn't exist yet, create it.
    """
    user = request.user

    # 1️⃣ Ensure the current user is a teacher
    if getattr(user, "role", None) != "teacher":
        return JsonResponse(
            {"message": "Only teachers can link students."},
            status=403
        )

    try:
        data = json.loads(request.body)
        student_email = data.get("student_email", "").strip().lower()
        standard = data.get("standard")  # optional
        section = data.get("section")    # optional
    except Exception:
        return JsonResponse({"message": "Invalid request body."}, status=400)

    if not student_email:
        return JsonResponse({"message": "Student email is required."}, status=400)

    # 2️⃣ Find the teacher's affiliation (their school)
    try:
        teacher_aff = AccountAffiliation.objects.get(account=user)
    except AccountAffiliation.DoesNotExist:
        return JsonResponse({"message": "Teacher affiliation not found."}, status=404)

    # 3️⃣ Find the student account
    try:
        student = CustomUser.objects.get(
            email__iexact=student_email,
            role="student",
            is_active=True
        )
    except CustomUser.DoesNotExist:
        return JsonResponse({"message": "No active student found with this email."}, status=404)

    # 4️⃣ Make sure both belong to the same school
    try:
        student_aff = AccountAffiliation.objects.get(account=student)
    except AccountAffiliation.DoesNotExist:
        return JsonResponse({"message": "Student has no school affiliation."}, status=404)

    if teacher_aff.school != student_aff.school:
        return JsonResponse({"message": "This student is not from your school."}, status=403)

    # 5️⃣ Get or create a ClassAssessment record for that student
    class_assessment, created = ClassAssessment.objects.get_or_create(
        school=teacher_aff.school,
        account=student,
        role="student",
        defaults={
            "standard": standard or getattr(teacher_aff, "standard", "Unknown"),
            "section": section or getattr(teacher_aff, "section", "A"),
        }
    )

    # 6️⃣ Add teacher to that record's M2M if not already linked
    if class_assessment.teachers.filter(pk=user.pk).exists():
        return JsonResponse({"message": "You are already linked with this student."}, status=409)

    class_assessment.teachers.add(user)
    class_assessment.save()

    # Log the successful linking
    logger.info(f"Teacher {user.email} linked student {student.email} in school {teacher_aff.school}")

    return JsonResponse({
        "message": (
            "Student linked successfully!"
            if not created else
            "Student linked and new class record created successfully!"
        ),
        "student_email": student_email,
        "student_name": getattr(student, 'full_name', student_email),
        "class_created": created
    }, status=200)


@login_required
def featurehub(request):
    role = getattr(request.user, "role", None)

    if role == "teacher":
        features = [
            {"name": "Forum", "desc": "Collaborate with your students", "section": "forum", "icon": "fa-regular fa-comments"},
            {"name": "Generate Assessment", "desc": "Auto-generate tests", "section": "make-assessment", "icon": "fa-solid fa-wand-magic-sparkles"},
            {"name": "Competition Assessment", "desc": "Set up competitions", "section": "make-competition-assessment", "icon": "fa-solid fa-trophy"},
            {"name": "Create Assessment", "desc": "Build your own questions", "section": "create-assessment", "icon": "fa-solid fa-square-plus"},
            {"name": "Assessment Results", "desc": "Review student scores", "section": "see-assessment-results", "icon": "fa-solid fa-chart-line"},
            {"name": "See Assessments", "desc": "View all created assessments and competitions", "section": "see-assessment", "icon": "fa-solid fa-list-check"},
            {"name": "Fee Status Update", "desc": "Track and update student fees", "section": "fee-status-update", "icon": "fa-solid fa-credit-card"},
            {"name": "Progress Tracking", "desc": "Monitor student progress", "section": "progress-tracking", "icon": "fa-solid fa-person-running"},
            {"name": "Events", "desc": "View and manage school events", "section": "events", "icon": "fa-regular fa-calendar-days"},
            {"name": "Add Attendance", "desc": "Mark daily attendance", "section": "add-attendance", "icon": "fa-solid fa-user-check"},
            {"name": "Attendance Summary", "desc": "View class attendance summary", "section": "attendance-summary", "icon": "fa-solid fa-clipboard-user"},
            {"name": "Link a Student", "desc": "Add an enrolled student to your roster", "section": "link-student", "icon": "fa-solid fa-user-plus"},
        ]
    elif role == "student":
        features = [
            {"name": "Forum", "desc": "Ask questions & discuss", "section": "forum", "icon": "fa-regular fa-comments"},
            {"name": "Generate Assessment", "desc": "Create your own practice tests", "section": "make-assessment", "icon": "fa-solid fa-wand-magic-sparkles"},
            {"name": "Generate Competition Assessment", "desc": "Try competition-style challenges", "section": "make-competition-assessment", "icon": "fa-solid fa-trophy"},
            {"name": "Practice Hub", "desc": "Sharpen your skills", "section": "practice-hub", "icon": "fa-solid fa-dumbbell"},
            {"name": "Competition Hub", "desc": "Compete with peers", "section": "competition-hub", "icon": "fa-solid fa-medal"},
            {"name": "Assessments", "desc": "Take assigned tests and competitions", "section": "assessment", "icon": "fa-solid fa-clipboard-check"},
            {"name": "Results", "desc": "View your performance", "section": "results", "icon": "fa-solid fa-chart-line"},
            {"name": "Attendance", "desc": "Check your attendance", "section": "attendance", "icon": "fa-solid fa-user-check"},
            {"name": "Events", "desc": "Upcoming school events", "section": "events", "icon": "fa-regular fa-calendar-days"},
            {"name": "Link a Teacher", "desc": "Add your teacher to view your progress", "section": "link-teacher", "icon": "fa-solid fa-user-plus"},
        ]
    else:
        # fallback for principal/special student
        return redirect("dashboard")

    hero_data = None
    if role == "teacher":
        teacher_ctx = _get_teacher_dashboard_context(request)
        students_list = teacher_ctx.get("students", [])
        students_count = len(students_list)
        forum_answers = Answer.objects.filter(created_by=request.user).count()
        hero_data = {
            "role": "teacher",
            "classes_assigned": len(teacher_ctx.get("unique_standards", []) or []),
            "students_in_roster": students_count,
            "forum_answers": forum_answers,
        }
    elif role == "student":
        student_ctx = _get_student_dashboard_context(request)
        hero_data = {
            "role": "student",
            "assessments_active": student_ctx.get("assessments_active_count", 0),
            "practice_sessions": student_ctx.get("practice_sessions_count", student_ctx.get("total_sessions", 0)),
            "competition_sets": student_ctx.get("competition_sessions_count", 0),
        }

    template_name = (
        "schools/featurehub-mobile.html"
        if is_mobile_request(request)
        else "schools/featurehub.html"
    )

    return render(request, template_name, {
        "features": features, 
        "user": request.user,
        "hide_sidebar": True,
        "feature_hero": hero_data,
    })



# ----------------------------
# Bulk Upload Teachers
# ----------------------------
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def bulk_upload_teachers(request):
    """
    Bulk upload teachers for the current school.
    CSV columns required: name,email,phone,gender,date_of_birth,password(optional)
    """
    if 'file' not in request.FILES:
        return Response({"error": "No file uploaded."}, status=400)

    file = request.FILES['file']
    if not file.name.endswith('.csv'):
        return Response({"error": "Please upload a CSV file."}, status=400)

    data = file.read().decode('utf-8')
    io_string = io.StringIO(data)
    reader = csv.DictReader(io_string)

    # Verify column headers
    required_headers = ['name', 'email', 'phone', 'gender', 'date_of_birth']
    for header in required_headers:
        if header not in reader.fieldnames:
            return Response({
                "error": f"Missing required column: {header}"
            }, status=400)

    affiliation = AccountAffiliation.objects.filter(account=request.user).first()
    if not affiliation:
        return Response({"error": "Principal not linked to a school."}, status=403)
    school = affiliation.school

    created, errors = [], []

    for i, row in enumerate(reader, start=2):  # start=2 because header is row 1
        try:
            name = row.get('name', '').strip()
            email = row.get('email', '').strip().lower()
            phone = row.get('phone', '').strip()
            gender = row.get('gender', '').strip().capitalize()
            dob_str = row.get('date_of_birth', '').strip()
            password = row.get('password', 'teacher123').strip() or 'teacher123'

            if not all([name, email, phone, gender, dob_str]):
                errors.append(f"Row {i}: Missing one of the required fields")
                continue

            # Validate date format
            try:
                dob = datetime.strptime(dob_str, "%Y-%m-%d").date()
            except ValueError:
                errors.append(f"Row {i}: Invalid date format (use YYYY-MM-DD)")
                continue

            # Validate gender
            if gender not in ['Male', 'Female', 'Other']:
                errors.append(f"Row {i}: Invalid gender '{gender}'. Must be Male/Female/Other.")
                continue

            # Check duplicate email
            if CustomUser.objects.filter(email=email).exists():
                errors.append(f"Row {i}: Email {email} already exists")
                continue

            # Create teacher account
            acc = CustomUser.objects.create_user(
                username=name,
                email=email,
                password=password,
                phoneno=phone,
                role='teacher',
                gender=gender[0].lower(), # Assuming gender is 'Male', 'Female', 'Other'
                dob=dob
            )

            # Link teacher to this school
            AccountAffiliation.objects.create(account=acc, school=school)

            created.append(email)

        except Exception as e:
            errors.append(f"Row {i}: {str(e)}")

    return Response({
        "status": "success",
        "created_count": len(created),
        "errors": errors,
        "created": created,
    })
