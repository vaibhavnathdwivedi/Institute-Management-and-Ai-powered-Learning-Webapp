from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.db import transaction
from django.views.decorators.http import require_GET

import csv
import io

from .forms import CompetitionQuestionForm, CompetitionAssessmentSelectionForm
from .models import CompetitionQuestion, CompetitionSession, CompetitionAttempt
from schools.models import AccountAffiliation


def principal_required(view):
    return user_passes_test(lambda u: u.is_authenticated and getattr(u, 'role', '') == 'principal')(view)


def student_required(view):
    return user_passes_test(lambda u: u.is_authenticated and getattr(u, 'role', '') == 'student')(view)


# ---------- Principal: Manage Questions ----------

@login_required
@principal_required
def manage_questions(request):
    qs = CompetitionQuestion.objects.all()
    search = request.GET.get("q", "").strip()
    if search:
        qs = qs.filter(text__icontains=search)
    paginator = Paginator(qs, 20)
    page = request.GET.get("page")
    page_obj = paginator.get_page(page)
    return render(request, "competitionhub/manage_questions.html", {"page_obj": page_obj, "search": search})


@login_required
@principal_required
def add_question(request):
    if request.method == "POST":
        form = CompetitionQuestionForm(request.POST, request.FILES)
        if form.is_valid():
            q = form.save(commit=False)
            q.created_by = request.user
            q.save()
            messages.success(request, "Competition question created successfully.")
            return redirect("competitionhub:manage_questions")
    else:
        form = CompetitionQuestionForm()
    return render(request, "competitionhub/add_question.html", {"form": form})


@login_required
@principal_required
def edit_question(request, pk):
    q = get_object_or_404(CompetitionQuestion, pk=pk)
    if request.method == "POST":
        form = CompetitionQuestionForm(request.POST, request.FILES, instance=q)
        if form.is_valid():
            form.save()
            messages.success(request, "Competition question updated.")
            return redirect("competitionhub:manage_questions")
    else:
        form = CompetitionQuestionForm(instance=q)
    return render(request, "competitionhub/edit_question.html", {"form": form, "question": q})


@login_required
@principal_required
def delete_question(request, pk):
    q = get_object_or_404(CompetitionQuestion, pk=pk)
    if request.method == "POST":
        q.delete()
        messages.success(request, "Competition question deleted.")
        return redirect("competitionhub:manage_questions")
    return render(request, "competitionhub/delete_question_confirm.html", {"question": q})


@login_required
@principal_required
def question_detail(request, pk):
    q = get_object_or_404(CompetitionQuestion, pk=pk)
    return render(request, "competitionhub/question_detail.html", {"q": q})


@login_required
@principal_required
def bulk_template(request):
    content = (
        "competition_name,subject,topic,subtopic,question_type,difficulty,text,option_a,option_b,option_c,option_d,correct_option,explanation\n"
        "NEET,Physics,Light,Reflection,MCQ,EASY,Sample competition question?,A,B,C,D,A,Optional explanation\n"
    )
    resp = HttpResponse(content, content_type="text/csv")
    resp['Content-Disposition'] = 'attachment; filename="competitionhub_template.csv"'
    return resp


@login_required
@principal_required
def bulk_upload_simple(request):
    report = None
    if request.method == "POST":
        # Expecting CSV per template
        try:
            file = request.FILES["file"]
        except Exception:
            messages.error(request, "Please upload a CSV file.")
            return redirect("competitionhub:bulk_upload")

        try:
            data = file.read().decode("utf-8")
            data = data.replace('\r\n', '\n').replace('\r', '\n')
        except UnicodeDecodeError:
            try:
                data = file.read().decode("utf-8-sig")
                data = data.replace('\r\n', '\n').replace('\r', '\n')
            except UnicodeDecodeError:
                messages.error(request, "Please upload a UTF-8 encoded CSV file.")
                return redirect("competitionhub:bulk_upload")

        reader = csv.DictReader(io.StringIO(data))

        if not reader.fieldnames:
            messages.error(request, "CSV file appears to be empty or has no headers.")
            return redirect("competitionhub:bulk_upload")

        required_headers = [
            "competition_name", "subject", "topic", "question_type", "text",
            "option_a", "option_b", "option_c", "option_d", "correct_option"
        ]
        found_headers = [h.lower() for h in reader.fieldnames]
        missing = [h for h in required_headers if h not in found_headers]
        if missing:
            messages.error(request, f"CSV missing required headers: {', '.join(missing)}")
            return redirect("competitionhub:bulk_upload")

        created, skipped, errors = 0, 0, []
        try:
            with transaction.atomic():
                for i, row in enumerate(reader, start=2):
                    comp = (row.get("competition_name", "").strip().upper())
                    subject = row.get("subject", "").strip()
                    topic = row.get("topic", "").strip()
                    subtopic = row.get("subtopic", "").strip() or None
                    qtype = (row.get("question_type", "MCQ").strip().upper())
                    difficulty = (row.get("difficulty", "EASY").strip().upper())
                    text = row.get("text", "").strip()
                    A = row.get("option_a", "").strip()
                    B = row.get("option_b", "").strip()
                    C = row.get("option_c", "").strip()
                    D = row.get("option_d", "").strip()
                    correct = row.get("correct_option", "").strip()
                    explanation = row.get("explanation", "").strip()

                    # Validate basics
                    if not all([comp, subject, topic, qtype, text]):
                        skipped += 1
                        errors.append(f"Line {i}: Missing required fields")
                        continue
                    if comp not in dict(CompetitionQuestion.COMPETITION_CHOICES):
                        skipped += 1
                        errors.append(f"Line {i}: Invalid competition_name '{comp}'")
                        continue
                    if qtype not in dict(CompetitionQuestion.QUESTION_TYPE_CHOICES):
                        qtype = "MCQ"
                    if difficulty not in dict(CompetitionQuestion.DIFFICULTY_CHOICES):
                        difficulty = "EASY"
                    if qtype == "MCQ" and (not A or not B or not C or not D or not correct):
                        skipped += 1
                        errors.append(f"Line {i}: MCQ requires options A-D and correct_option")
                        continue

                    CompetitionQuestion.objects.create(
                        competition_name=comp,
                        subject=subject,
                        topic=topic,
                        subtopic=subtopic,
                        question_type=qtype,
                        difficulty=difficulty,
                        text=text,
                        option_a=A,
                        option_b=B,
                        option_c=C,
                        option_d=D,
                        correct_option=correct,
                        explanation=explanation,
                        created_by=request.user,
                    )
                    created += 1
        except Exception as e:
            messages.error(request, f"Error processing CSV: {e}")
            return redirect("competitionhub:bulk_upload")

        report = {"created": created, "skipped": skipped, "errors": errors[:50]}
        if created:
            messages.success(request, f"Uploaded {created} questions. Skipped {skipped}.")
        else:
            messages.warning(request, "No questions created. Please review the errors.")

    form = CompetitionQuestionForm()
    return render(request, "competitionhub/bulk_upload.html", {"form": form, "report": report})


# ---------- Student: Selection, Player, Summary ----------

def _user_school(request):
    return AccountAffiliation.objects.filter(account=request.user).values_list("school", flat=True).first()


def _is_numeric_correct(student_str: str, correct_str: str, tol=Decimal("0.001")) -> bool:
    try:
        student = Decimal(student_str)
        correct = Decimal(correct_str)
        return abs(student - correct) <= tol
    except InvalidOperation:
        return False


def _normalize_values(values):
    seen = set()
    out = []
    for v in values:
        if v is None:
            continue
        s = str(v).strip()
        if not s:
            continue
        key = s.casefold()
        if key in seen:
            continue
        seen.add(key)
        out.append(s.title())
    out.sort(key=lambda x: x.casefold())
    return out


@require_GET
@login_required
@student_required
def get_subjects(request):
    comp = (request.GET.get("competition") or "").strip().upper()
    if not comp or comp not in dict(CompetitionQuestion.COMPETITION_CHOICES):
        return JsonResponse({"results": []}, status=400)

    qs = (
        CompetitionQuestion.objects
        .filter(competition_name=comp)
        .exclude(subject__isnull=True)
        .exclude(subject__exact="")
        .values_list("subject", flat=True)
        .distinct()
    )
    items = _normalize_values(qs)
    return JsonResponse({"results": [{"id": s, "name": s} for s in items]})


@require_GET
@login_required
@student_required
def get_topics(request):
    comp = (request.GET.get("competition") or "").strip().upper()
    subject = (request.GET.get("subject") or "").strip()
    if not comp or comp not in dict(CompetitionQuestion.COMPETITION_CHOICES) or not subject:
        return JsonResponse({"results": []}, status=400)

    qs = (
        CompetitionQuestion.objects
        .filter(competition_name=comp, subject__iexact=subject)
        .exclude(topic__isnull=True)
        .exclude(topic__exact="")
        .values_list("topic", flat=True)
        .distinct()
    )
    items = _normalize_values(qs)
    return JsonResponse({"results": [{"id": s, "name": s} for s in items]})


@require_GET
@login_required
@student_required
def get_subtopics(request):
    comp = (request.GET.get("competition") or "").strip().upper()
    subject = (request.GET.get("subject") or "").strip()
    topic = (request.GET.get("topic") or "").strip()
    if not comp or comp not in dict(CompetitionQuestion.COMPETITION_CHOICES) or not subject or not topic:
        return JsonResponse({"results": []}, status=400)

    qs = (
        CompetitionQuestion.objects
        .filter(competition_name=comp, subject__iexact=subject, topic__iexact=topic)
        .exclude(subtopic__isnull=True)
        .exclude(subtopic__exact="")
        .values_list("subtopic", flat=True)
        .distinct()
    )
    items = _normalize_values(qs)
    return JsonResponse({"results": [{"id": s, "name": s} for s in items]})


@login_required
@student_required
def assessment_selection(request):
    form = CompetitionAssessmentSelectionForm()
    return render(request, "competitionhub/assessment_selection.html", {"form": form, "hide_sidebar": True})


@login_required
@student_required
def start_assessment(request):
    if request.method != "POST":
        raise Http404
    comp = (request.POST.get("competition_name") or "").strip().upper()
    subject = (request.POST.get("subject") or "").strip()
    topic = (request.POST.get("topic") or "").strip()
    subtopic = (request.POST.get("subtopic") or "").strip() or None

    if comp not in dict(CompetitionQuestion.COMPETITION_CHOICES):
        messages.error(request, "Invalid competition selected.")
        return redirect("competitionhub:assessment_selection")

    school = _user_school(request)
    if not school:
        messages.error(request, "No school affiliation found for your account.")
        return redirect("competitionhub:assessment_selection")

    subj_exists = CompetitionQuestion.objects.filter(
        competition_name=comp,
        created_by__accountaffiliation__school=school,
        subject__iexact=subject,
    ).exclude(subject__isnull=True).exclude(subject__exact="").exists()
    if not subj_exists:
        messages.error(request, "Selected subject is not available for your school and competition.")
        return redirect("competitionhub:assessment_selection")

    topic_exists = CompetitionQuestion.objects.filter(
        competition_name=comp,
        created_by__accountaffiliation__school=school,
        subject__iexact=subject,
        topic__iexact=topic,
    ).exclude(topic__isnull=True).exclude(topic__exact="").exists()
    if not topic_exists:
        messages.error(request, "Selected topic is not available for the chosen subject.")
        return redirect("competitionhub:assessment_selection")

    if subtopic:
        sub_exists = CompetitionQuestion.objects.filter(
            competition_name=comp,
            created_by__accountaffiliation__school=school,
            subject__iexact=subject,
            topic__iexact=topic,
            subtopic__iexact=subtopic,
        ).exclude(subtopic__isnull=True).exclude(subtopic__exact="").exists()
        if not sub_exists:
            messages.error(request, "Selected subtopic is not available for the chosen topic.")
            return redirect("competitionhub:assessment_selection")

    qs = CompetitionQuestion.objects.filter(
        competition_name=comp,
        created_by__accountaffiliation__school=school,
        subject__iexact=subject,
        topic__iexact=topic,
    )
    if subtopic:
        qs = qs.filter(subtopic__iexact=subtopic)

    question_ids = list(qs.values_list("id", flat=True))
    total = len(question_ids)
    if total == 0:
        messages.warning(request, "No questions found for the selected filters.")
        return redirect("competitionhub:assessment_selection")

    session = CompetitionSession.objects.create(
        student=request.user,
        competition_name=comp,
        subject=subject,
        topic=topic,
        subtopic=subtopic,
        total_questions=total,
        last_index=0,
        question_order=question_ids,  # Provide the list of question IDs
    )
    request.session[f"ch_session_{session.id}_qids"] = question_ids
    request.session[f"ch_session_{session.id}_idx"] = 0
    return redirect("competitionhub:assessment_player", session_id=session.id)


@login_required
@student_required
def assessment_player(request, session_id):
    session = get_object_or_404(CompetitionSession, pk=session_id, student=request.user)
    qids = request.session.get(f"ch_session_{session.id}_qids")
    idx = request.session.get(f"ch_session_{session.id}_idx", 0)

    if not qids or idx is None or idx >= len(qids):
        return redirect("competitionhub:practice_summary", session_id=session.id)

    q = get_object_or_404(CompetitionQuestion, pk=qids[idx])
    progress = {
        "current": idx + 1,
        "total": len(qids),
        # keep percent available since the template references progress.percent
        "percent": round(((idx + 1) / len(qids)) * 100, 2),
    }

    context = {
        "session": session,
        "q": q,
        "progress": progress,
        "hide_sidebar": True,  # ensure embedded layout hides the sidebar
    }

    try:
        return render(request, "competitionhub/assessment_player_standalone.html", context)
    except Exception:
        return render(request, "competitionhub/assessment_player_fallback.html", context)


@login_required
@student_required
def submit_answer(request, session_id):
    if request.method != "POST":
        raise Http404

    session = get_object_or_404(CompetitionSession, pk=session_id, student=request.user)
    qids = request.session.get(f"ch_session_{session.id}_qids")
    idx = request.session.get(f"ch_session_{session.id}_idx", 0)
    if not qids or idx is None or idx >= len(qids):
        return JsonResponse({"done": True})

    q = get_object_or_404(CompetitionQuestion, pk=qids[idx])

    # Skip
    if request.POST.get("skip") == "true":
        CompetitionAttempt.objects.create(
            session=session, question=q, selected_option="", is_correct=False, time_taken_sec=0
        )
        session.total_questions = max(0, session.total_questions - 1)
        session.save(update_fields=["total_questions"])
        return JsonResponse({
            "correct": False,
            "correct_option": q.correct_option,
            "explanation": q.explanation or "Question was skipped.",
            "skipped": True
        })

    # Check for both MCQ/SCQ answer and numeric answer
    selected = request.POST.get("selected_option")
    numeric_answer = request.POST.get("answer")
    
    if not selected and not numeric_answer:
        return JsonResponse({"error": "No answer provided"})
    
    t_sec = int(request.POST.get("time_taken_sec", 0) or 0)

    # Determine correctness based on question type
    if q.question_type == "NUMERICAL TYPE":
        # For numeric questions
        is_correct = _is_numeric_correct(numeric_answer, q.correct_option)
        answer_to_store = numeric_answer
    else:
        # For MCQ/SCQ questions
        is_correct = (selected.strip().upper() == (q.correct_option or "").strip().upper())
        answer_to_store = selected

    CompetitionAttempt.objects.create(
        session=session, question=q, selected_option=answer_to_store, is_correct=is_correct, time_taken_sec=t_sec
    )
    if is_correct:
        session.correct_count += 1
        session.save(update_fields=["correct_count"])

    return JsonResponse({
        "correct": is_correct,
        "correct_option": q.correct_option,
        "explanation": q.explanation or "",
    })


@login_required
@student_required
def finish_session(request, session_id):
    if request.method != "POST":
        raise Http404

    session = get_object_or_404(CompetitionSession, pk=session_id, student=request.user)
    qids = request.session.get(f"ch_session_{session.id}_qids")
    idx = request.session.get(f"ch_session_{session.id}_idx", 0)

    end_session = request.POST.get('end_session') == 'true'
    if end_session:
        session.mark_completed()
        request.session.pop(f"ch_session_{session.id}_qids", None)
        request.session.pop(f"ch_session_{session.id}_idx", None)
        return JsonResponse({"done": True, "redirect": True, "end_session": True})

    # Next
    idx += 1
    request.session[f"ch_session_{session.id}_idx"] = idx
    if not qids or idx >= len(qids):
        session.mark_completed()
        request.session.pop(f"ch_session_{session.id}_qids", None)
        request.session.pop(f"ch_session_{session.id}_idx", None)
        return JsonResponse({"done": True, "redirect": True})
    return JsonResponse({"done": False})


@login_required
@student_required
def skip_question(request, session_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=405)
    
    session = get_object_or_404(CompetitionSession, id=session_id, student=request.user)
    if session.completed:
        return JsonResponse({'error': 'Session already completed'}, status=400)
    
    question_id = request.POST.get('question_id')
    if not question_id:
        return JsonResponse({'error': 'No question ID provided'}, status=400)
    
    try:
        question = CompetitionQuestion.objects.get(id=question_id)
    except CompetitionQuestion.DoesNotExist:
        return JsonResponse({'error': 'Invalid question ID'}, status=400)
    
    # Create or update attempt
    attempt, created = CompetitionAttempt.objects.get_or_create(
        session=session,
        question=question,
        defaults={
            'selected_option': '',
            'is_correct': False,
            'is_skipped': True,
            'time_taken': 0  # You might want to calculate this
        }
    )
    
    if not created:
        attempt.is_skipped = True
        attempt.save()
    
    return JsonResponse({
        'success': True,
        'message': 'Question skipped',
        'explanation': question.explanation if hasattr(question, 'explanation') else ''
    })


@login_required
@student_required
def practice_summary(request, session_id):
    session = get_object_or_404(CompetitionSession, id=session_id, student=request.user)
    if not session.completed:
        return redirect("competitionhub:assessment_player", session_id=session_id)

    attempts = CompetitionAttempt.objects.filter(session=session).select_related('question')

    # Compute counts based on what was actually attempted
    attempted_count = attempts.count()
    correct_attempts = attempts.filter(is_correct=True).count()  # this should match session.correct_count
    incorrect_count = attempted_count - correct_attempts
    unattempted_count = max(session.total_questions - attempted_count, 0)

    return render(request, "competitionhub/practice_summary.html", {
        'session': session,
        'attempts': attempts,
        'attempted_count': attempted_count,
        'correct_attempts': correct_attempts,
        'incorrect_count': incorrect_count,    # << use this in template
        'unattempted_count': unattempted_count, # optionally show if you like
    })
