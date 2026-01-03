import csv
import io
from django.db import IntegrityError
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.db import transaction
from django.views.decorators.http import require_GET

from .forms import QuestionForm, BulkUploadForm, AssessmentSelectionForm
from .models import Question, PracticeSession, PracticeAttempt
from schools.models import AccountAffiliation

# ---------- Principal: Manage Questions ----------

@login_required
def manage_questions(request):
    qs = Question.objects.all()
    search = request.GET.get("q", "").strip()
    if search:
        qs = qs.filter(text__icontains=search)
    paginator = Paginator(qs, 20)
    page = request.GET.get("page")
    page_obj = paginator.get_page(page)
    return render(request, "practicehub/manage_questions.html", {"page_obj": page_obj, "search": search})

@login_required
def add_question(request):
    if request.method == "POST":
        form = QuestionForm(request.POST, request.FILES)
        if form.is_valid():
            q = form.save(commit=False)
            q.created_by = request.user
            try:
                q.save()
                messages.success(request, "Question created successfully.")
                return redirect("practicehub:manage_questions")
            except Exception as e:
                messages.error(request, f"Error saving question: {e}")
                return render(request, "practicehub/add_question.html", {"form": form})
        else:
            messages.error(request, f"Form is invalid: {form.errors}")
            return render(request, "practicehub/add_question.html", {"form": form})
    else:
        form = QuestionForm()
    return render(request, "practicehub/add_question.html", {"form": form})

@login_required
def edit_question(request, pk):
    q = get_object_or_404(Question, pk=pk)
    if request.method == "POST":
        form = QuestionForm(request.POST, request.FILES, instance=q)
        if form.is_valid():
            form.save()
            messages.success(request, "Question updated.")
            return redirect("practicehub:manage_questions")
    else:
        form = QuestionForm(instance=q)
    return render(request, "practicehub/edit_question.html", {"form": form, "question": q})

@login_required
def delete_question(request, pk):
    q = get_object_or_404(Question, pk=pk)
    if request.method == "POST":
        q.delete()
        messages.success(request, "Question deleted.")
        return redirect("practicehub:manage_questions")
    return render(request, "practicehub/delete_question_confirm.html", {"question": q})

@login_required
def question_detail(request, pk):
    q = get_object_or_404(Question, pk=pk)
    return render(request, "practicehub/question_detail.html", {"q": q})

# ---------- Principal: Bulk Upload ----------

@login_required
def bulk_template(request):
    # Serve a simple CSV template for download
    content = (
        "standard,subject,topic,subtopic,difficulty,text,option_a,option_b,option_c,option_d,correct_option,explanation\n"
        "10,Physics,Light,Reflection,EASY,Sample question?,A,B,C,D,A,Optional explanation\n"
    )
    resp = HttpResponse(content, content_type="text/csv")
    resp['Content-Disposition'] = 'attachment; filename="practicehub_template.csv"'
    return resp

@login_required
def bulk_upload_simple(request):
    """Simplified bulk upload without extensive debugging"""
    report = None
    if request.method == "POST":
        form = BulkUploadForm(request.POST, request.FILES)
        if form.is_valid():
            file = form.cleaned_data["file"]
            try:
                data = file.read().decode("utf-8")
                data = data.replace('\r\n', '\n').replace('\r', '\n')
            except UnicodeDecodeError:
                try:
                    data = file.read().decode("utf-8-sig")
                    data = data.replace('\r\n', '\n').replace('\r', '\n')
                except UnicodeDecodeError:
                    messages.error(request, "Please upload a UTF-8 encoded CSV file.")
                    return redirect("practicehub:bulk_upload")

            reader = csv.DictReader(io.StringIO(data))

            if not reader.fieldnames:
                messages.error(request, "CSV file appears to be empty or has no headers.")
                return redirect("practicehub:bulk_upload")

            # Check for required headers
            required_headers = ["standard", "subject", "topic", "text", "option_a", "option_b", "option_c", "option_d", "correct_option"]
            found_headers = [h.lower() for h in reader.fieldnames]
            missing_headers = [h for h in required_headers if h not in found_headers]

            if missing_headers:
                messages.error(request, f"CSV file is missing required headers: {', '.join(missing_headers)}")
                return redirect("practicehub:bulk_upload")

            created, skipped, errors = 0, 0, []

            try:
                with transaction.atomic():
                    for i, row in enumerate(reader, start=2):
                        print(f"DEBUG: Processing row {i}")
                        print(f"DEBUG: Row data: {dict(row)}")

                        # Simple field access
                        std_name = row.get("standard", "").strip()
                        subj_name = row.get("subject", "").strip()
                        topic_name = row.get("topic", "").strip()
                        subtopic_name = row.get("subtopic", "").strip() or None
                        difficulty = row.get("difficulty", "EASY").upper()
                        text = row.get("text", "").strip()
                        A = row.get("option_a", "").strip()
                        B = row.get("option_b", "").strip()
                        C = row.get("option_c", "").strip()
                        D = row.get("option_d", "").strip()
                        correct = row.get("correct_option", "A").upper()
                        explanation = row.get("explanation", "").strip()

                        print(f"DEBUG: Parsed values: std='{std_name}', subj='{subj_name}', topic='{topic_name}', text='{text[:30]}...', A='{A[:20]}...', correct='{correct}'")

                        # Validate required fields
                        if not all([std_name, subj_name, topic_name, text, A, B, C, D]):
                            skipped += 1
                            missing_fields = []
                            if not std_name: missing_fields.append("standard")
                            if not subj_name: missing_fields.append("subject")
                            if not topic_name: missing_fields.append("topic")
                            if not text: missing_fields.append("text")
                            if not A: missing_fields.append("option_a")
                            if not B: missing_fields.append("option_b")
                            if not C: missing_fields.append("option_c")
                            if not D: missing_fields.append("option_d")
                            errors.append(f"Line {i}: Missing required fields: {', '.join(missing_fields)}")
                            print(f"DEBUG: Skipping row {i} - missing fields: {missing_fields}")
                            continue

                        # Validate difficulty and correct option
                        if difficulty not in ["EASY", "MEDIUM", "HARD"]:
                            difficulty = "EASY"
                            print(f"DEBUG: Row {i} - invalid difficulty '{row.get('difficulty')}', setting to EASY")
                        if correct not in ["A", "B", "C", "D"]:
                            correct = "A"
                            print(f"DEBUG: Row {i} - invalid correct option '{row.get('correct_option')}', setting to A")

                        # Validate standard
                        try:
                            std_num = int(std_name)
                            if std_num < 1 or std_num > 12:
                                raise ValueError
                            std_name = str(std_num)
                            print(f"DEBUG: Row {i} - valid standard: {std_name}")
                        except ValueError:
                            skipped += 1
                            errors.append(f"Line {i}: Standard must be a number between 1 and 12 (got '{std_name}')")
                            print(f"DEBUG: Skipping row {i} - invalid standard: '{std_name}'")
                            continue

                        # Create question
                        try:
                            Question.objects.create(
                                standard=std_name, subject=subj_name, topic=topic_name, subtopic=subtopic_name,
                                difficulty=difficulty, text=text,
                                option_a=A, option_b=B, option_c=C, option_d=D,
                                correct_option=correct, explanation=explanation,
                                created_by=request.user
                            )
                            created += 1
                            print(f"DEBUG: Row {i} - question created successfully")
                        except Exception as db_error:
                            skipped += 1
                            errors.append(f"Line {i}: Database error - {str(db_error)}")
                            print(f"DEBUG: Row {i} - database error: {db_error}")
            except Exception as csv_error:
                messages.error(request, f"Error processing CSV file: {str(csv_error)}")
                print(f"DEBUG: CSV processing error: {csv_error}")
                return redirect("practicehub:bulk_upload")

            # Show summary of what was found
            print(f"DEBUG: Final report - Created: {created}, Skipped: {skipped}, Errors: {len(errors)}")
            if errors:
                print(f"DEBUG: First 5 errors:")
                for error in errors[:5]:
                    print(f"  {error}")

            report = {
                "created": created,
                "skipped": skipped,
                "errors": errors[:50],  # cap shown errors
            }

            if created:
                messages.success(request, f"Successfully uploaded {created} questions. Skipped {skipped}.")
            else:
                messages.warning(request, "No questions created. Please review the errors.")
    else:
        form = BulkUploadForm()
    return render(request, "practicehub/bulk_upload.html", {"form": form, "report": report})

# ---------- Student: Selection, Player, Summary ----------

def _user_school(request):
    return AccountAffiliation.objects.filter(account=request.user).values_list("school", flat=True).first()


def _normalize_values(values):
    """Strip, casefold-dedupe, return Title-cased sorted list."""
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
def get_subjects(request):
    standard = (request.GET.get("standard") or "").strip()
    try:
        if not standard:
            raise ValueError
        std_int = int(standard)
        if std_int < 1 or std_int > 12:
            raise ValueError
        standard = str(std_int)
    except ValueError:
        return JsonResponse({"results": []}, status=400)

    qs = (
        Question.objects
        .filter(standard=standard)
        .exclude(subject__isnull=True)
        .exclude(subject__exact="")
        .values_list("subject", flat=True)
        .distinct()
    )
    items = _normalize_values(qs)
    data = [{"id": s, "name": s} for s in items]
    resp = JsonResponse({"results": data})
    resp["Cache-Control"] = "max-age=60"
    return resp


@require_GET
@login_required
def get_topics(request):
    standard = (request.GET.get("standard") or "").strip()
    subject = (request.GET.get("subject") or "").strip()
    try:
        if not standard or not subject:
            raise ValueError
        std_int = int(standard)
        if std_int < 1 or std_int > 12:
            raise ValueError
        standard = str(std_int)
    except ValueError:
        return JsonResponse({"results": []}, status=400)

    qs = (
        Question.objects
        .filter(standard=standard, subject__iexact=subject)
        .exclude(topic__isnull=True)
        .exclude(topic__exact="")
        .values_list("topic", flat=True)
        .distinct()
    )
    items = _normalize_values(qs)
    data = [{"id": s, "name": s} for s in items]
    resp = JsonResponse({"results": data})
    resp["Cache-Control"] = "max-age=60"
    return resp


@require_GET
@login_required
def get_subtopics(request):
    standard = (request.GET.get("standard") or "").strip()
    subject = (request.GET.get("subject") or "").strip()
    topic = (request.GET.get("topic") or "").strip()
    try:
        if not standard or not subject or not topic:
            raise ValueError
        std_int = int(standard)
        if std_int < 1 or std_int > 12:
            raise ValueError
        standard = str(std_int)
    except ValueError:
        return JsonResponse({"results": []}, status=400)

    qs = (
        Question.objects
        .filter(standard=standard, subject__iexact=subject, topic__iexact=topic)
        .exclude(subtopic__isnull=True)
        .exclude(subtopic__exact="")
        .values_list("subtopic", flat=True)
        .distinct()
    )
    items = _normalize_values(qs)
    data = [{"id": s, "name": s} for s in items]
    resp = JsonResponse({"results": data})
    resp["Cache-Control"] = "max-age=60"
    return resp


@login_required
def assessment_selection(request):
    form = AssessmentSelectionForm()
    return render(request, "practicehub/assessment_selection.html", {"form": form, "hide_sidebar": True})


@login_required
def start_assessment(request):
    if request.method != "POST":
        raise Http404
    # Read and normalize inputs
    raw_standard = (request.POST.get("standard") or "").strip()
    raw_subject = (request.POST.get("subject") or "").strip()
    raw_topic = (request.POST.get("topic") or "").strip()
    raw_subtopic = (request.POST.get("subtopic") or "").strip()

    print(f"DEBUG: Start Assessment - Standard: {raw_standard}, Subject: {raw_subject}, Topic: {raw_topic}")

    # Validate standard
    try:
        std_int = int(raw_standard)
        if std_int < 1 or std_int > 12:
            raise ValueError
        standard = str(std_int)
    except ValueError:
        messages.error(request, "Invalid standard selected.")
        return redirect("practicehub:assessment_selection")

    subject = raw_subject
    topic = raw_topic
    subtopic = raw_subtopic or None

    # Validate school affiliation
    school = _user_school(request)
    if not school:
        messages.error(request, "No school affiliation found for your account.")
        return redirect("practicehub:assessment_selection")

    # Server-side validation against available options scoped by school
    subj_exists = Question.objects.filter(
        standard=standard,
        created_by__accountaffiliation__school=school,
        subject__iexact=subject,
    ).exclude(subject__isnull=True).exclude(subject__exact="").exists()

    if not subj_exists:
        messages.error(request, "Selected subject is not available for your school and standard.")
        return redirect("practicehub:assessment_selection")

    topic_exists = Question.objects.filter(
        standard=standard,
        created_by__accountaffiliation__school=school,
        subject__iexact=subject,
        topic__iexact=topic,
    ).exclude(topic__isnull=True).exclude(topic__exact="").exists()

    if not topic_exists:
        messages.error(request, "Selected topic is not available for the chosen subject and standard.")
        return redirect("practicehub:assessment_selection")

    if subtopic:
        subtopic_exists = Question.objects.filter(
            standard=standard,
            created_by__accountaffiliation__school=school,
            subject__iexact=subject,
            topic__iexact=topic,
            subtopic__iexact=subtopic,
        ).exclude(subtopic__isnull=True).exclude(subtopic__exact="").exists()
        if not subtopic_exists:
            messages.error(request, "Selected subtopic is not available for the chosen topic.")
            return redirect("practicehub:assessment_selection")

    # fetch question IDs for this selection, scoped by school
    qs = Question.objects.filter(
        standard=standard,
        created_by__accountaffiliation__school=school,
        subject__iexact=subject,
        topic__iexact=topic,
    )
    if subtopic:
        qs = qs.filter(subtopic__iexact=subtopic)
    question_ids = list(qs.order_by("id").values_list("id", flat=True))
    total = len(question_ids)

    print(f"DEBUG: Found {total} questions for the selection")

    if total == 0:
        print("DEBUG: No questions found - redirecting to selection")
        messages.warning(request, "No questions found for the selected filters.")
        return redirect("practicehub:assessment_selection")

    try:
        session = PracticeSession.objects.create(
            student=request.user,
            standard=standard, subject=subject, topic=topic, subtopic=subtopic,
            total_questions=total,
            question_order=question_ids,
        )
        print(f"DEBUG: Created session {session.id} with {total} questions")

        # Store ordered list in session (django session or server-side). Here we use request.session
        request.session[f"ph_session_{session.id}_qids"] = question_ids
        request.session[f"ph_session_{session.id}_idx"] = 0

        print(f"DEBUG: Session data stored - QIDs: {question_ids}, Index: 0")

        return redirect("practicehub:assessment_player", session_id=session.id)
    except Exception as e:
        print(f"DEBUG: Error creating session: {e}")
        messages.error(request, "Error starting assessment. Please try again.")
        return redirect("practicehub:assessment_selection")

@login_required
def assessment_player(request, session_id):
    session = get_object_or_404(PracticeSession, pk=session_id, student=request.user)
    qids = request.session.get(f"ph_session_{session.id}_qids")
    idx = request.session.get(f"ph_session_{session.id}_idx", 0)

    print(f"DEBUG: Assessment Player - Session ID: {session_id}")
    print(f"DEBUG: Question IDs: {qids}")
    print(f"DEBUG: Current Index: {idx}")

    if not qids or idx is None or idx >= len(qids):
        print("DEBUG: No more questions or session ended")
        return redirect("practicehub:practice_summary", session_id=session.id)

    try:
        q = get_object_or_404(Question, pk=qids[idx])
        print(f"DEBUG: Current Question: {q.text[:50]}...")
        print(f"DEBUG: Question Options - A: {q.option_a[:20]}, B: {q.option_b[:20]}")
    except Exception as e:
        print(f"DEBUG: Error getting question: {e}")
        messages.error(request, "Error loading question. Please try again.")
        return redirect("practicehub:assessment_selection")

    progress = {"current": idx + 1, "total": len(qids)}
    print(f"DEBUG: Progress: {progress}")

    try:
        return render(request, "practicehub/assessment_player_standalone.html", {
            "session": session,
            "q": q,
            "progress": progress
        })
    except Exception as template_error:
        print(f"DEBUG: Error rendering standalone template: {template_error}")
        # Final fallback to basic template
        return render(request, "practicehub/assessment_player_fallback.html", {
            "session": session,
            "q": q,
            "progress": progress
        })

@login_required
def submit_answer(request, session_id):
    if request.method != "POST":
        raise Http404

    print(f"DEBUG: Submit Answer - Session ID: {session_id}")
    print(f"DEBUG: POST data: {dict(request.POST)}")

    try:
        session = get_object_or_404(PracticeSession, pk=session_id, student=request.user)
        print(f"DEBUG: Found session: {session.id}, Student: {session.student}")

        qids = request.session.get(f"ph_session_{session.id}_qids")
        idx = request.session.get(f"ph_session_{session.id}_idx", 0)

        print(f"DEBUG: Session data - QIDs: {qids}, Index: {idx}")

        if not qids:
            print("DEBUG: No question IDs found in session")
            return JsonResponse({"error": "Session expired or invalid. Please start a new session."})

        if idx >= len(qids):
            print("DEBUG: Index out of range")
            return JsonResponse({"done": True})

        q = get_object_or_404(Question, pk=qids[idx])
        print(f"DEBUG: Current question ID: {q.id}, Text: {q.text[:50]}...")

        # Check if this is a skip request
        if request.POST.get('skip') == 'true':
            print("DEBUG: Processing skip request")
            try:
                # Record skipped question
                PracticeAttempt.objects.create(
                    session=session, question=q, selected_option='',
                    is_correct=False, time_taken_sec=0
                )
                session.total_questions -= 1  # Don't count skipped questions
                session.save(update_fields=["total_questions"])
                print(f"DEBUG: Skip recorded successfully, new total: {session.total_questions}")

                return JsonResponse({
                    "correct": False,
                    "correct_option": q.correct_option,
                    "explanation": q.explanation or "Question was skipped.",
                    "skipped": True
                })
            except IntegrityError:
                print("DEBUG: IntegrityError on skip - PracticeAttempt already exists")
                # Attempt already exists, just return success
                return JsonResponse({
                    "correct": False,
                    "correct_option": q.correct_option,
                    "explanation": q.explanation or "Question was skipped.",
                    "skipped": True
                })
            except Exception as e:
                print(f"DEBUG: Error recording skip: {e}")
                return JsonResponse({"error": f"Error recording skip: {str(e)}"})

        selected = request.POST.get("selected_option")
        t_sec = int(request.POST.get("time_taken_sec", 0) or 0)

        print(f"DEBUG: Selected option: {selected}, Time: {t_sec}")

        if not selected:
            print("DEBUG: No option selected")
            return JsonResponse({"error": "No option selected"})

        is_correct = (selected == q.correct_option)
        print(f"DEBUG: Is correct: {is_correct}")

        try:
            # Create attempt record
            PracticeAttempt.objects.create(
                session=session, question=q, selected_option=selected, is_correct=is_correct, time_taken_sec=t_sec
            )
            print("DEBUG: PracticeAttempt created successfully")

            if is_correct:
                session.correct_count += 1
                session.save(update_fields=["correct_count"])
                print(f"DEBUG: Correct count updated to: {session.correct_count}")

            # respond with feedback + explanation
            return JsonResponse({
                "correct": is_correct,
                "correct_option": q.correct_option,
                "explanation": q.explanation or "",
            })

        except IntegrityError:
            print("DEBUG: IntegrityError - PracticeAttempt already exists for this session/question")
            # Attempt already exists, try to update it instead
            try:
                attempt = PracticeAttempt.objects.get(session=session, question=q)
                attempt.selected_option = selected
                attempt.is_correct = is_correct
                attempt.time_taken_sec = t_sec
                attempt.save()

                if is_correct and not attempt.is_correct:
                    session.correct_count += 1
                    session.save(update_fields=["correct_count"])

                print("DEBUG: PracticeAttempt updated successfully")
                return JsonResponse({
                    "correct": is_correct,
                    "correct_option": q.correct_option,
                    "explanation": q.explanation or "",
                })
            except PracticeAttempt.DoesNotExist:
                print("DEBUG: Could not find existing PracticeAttempt to update")
                return JsonResponse({"error": "Attempt could not be recorded"})
            except Exception as update_error:
                print(f"DEBUG: Error updating PracticeAttempt: {update_error}")
                return JsonResponse({"error": f"Error updating attempt: {str(update_error)}"})

        except Exception as e:
            print(f"DEBUG: Error creating PracticeAttempt: {e}")
            return JsonResponse({"error": f"Database error: {str(e)}"})

    except PracticeSession.DoesNotExist:
        print("DEBUG: PracticeSession not found")
        return JsonResponse({"error": "Session not found. Please start a new session."})
    except Question.DoesNotExist:
        print("DEBUG: Question not found")
        return JsonResponse({"error": "Question not found. Please try again."})
    except Exception as e:
        print(f"DEBUG: Unexpected error: {e}")
        return JsonResponse({"error": f"Unexpected error: {str(e)}"})

@login_required
def finish_session(request, session_id):
    if request.method != "POST":
        raise Http404

    print(f"DEBUG: Finish Session - Session ID: {session_id}")

    try:
        session = get_object_or_404(PracticeSession, pk=session_id, student=request.user)
        print(f"DEBUG: Found session: {session.id}")

        qids = request.session.get(f"ph_session_{session.id}_qids")
        idx = request.session.get(f"ph_session_{session.id}_idx", 0)

        print(f"DEBUG: Session data - QIDs: {qids}, Index: {idx}")

        if not qids:
            print("DEBUG: No question IDs found")
            return JsonResponse({"done": True, "redirect": True})

        # Check if this is an end session request or just advancing
        end_session = request.POST.get('end_session') == 'true'

        if end_session:
            print("DEBUG: End session requested")
            try:
                # Mark session as completed immediately
                session.mark_completed()
                print(f"DEBUG: Session marked as completed, completed_at: {session.completed_at}")

                # Force save to database
                session.save()
                print("DEBUG: Session saved to database")

                # Verify the session still exists
                try:
                    PracticeSession.objects.get(pk=session.id)
                    print("DEBUG: Session exists after save")
                except PracticeSession.DoesNotExist:
                    print("DEBUG: Session was deleted after save!")
                    return JsonResponse({"error": "Session was deleted"})

                # cleanup
                request.session.pop(f"ph_session_{session.id}_qids", None)
                request.session.pop(f"ph_session_{session.id}_idx", None)

                print("DEBUG: Session data cleaned up")
                return JsonResponse({"done": True, "redirect": True, "end_session": True})

            except Exception as e:
                print(f"DEBUG: Error during end session: {e}")
                import traceback
                traceback.print_exc()
                return JsonResponse({"error": f"Error ending session: {str(e)}"})
        else:
            # Normal next question advancement
            print("DEBUG: Next question requested")
            # move to next question
            idx += 1
            request.session[f"ph_session_{session.id}_idx"] = idx

            print(f"DEBUG: Updated index to: {idx}")

            if idx >= len(qids):
                print("DEBUG: Session completed, marking as completed")
                session.mark_completed()
                # cleanup
                request.session.pop(f"ph_session_{session.id}_qids", None)
                request.session.pop(f"ph_session_{session.id}_idx", None)
                return JsonResponse({"done": True, "redirect": True})
            else:
                print("DEBUG: Moving to next question")
                return JsonResponse({"done": False})

    except PracticeSession.DoesNotExist:
        print("DEBUG: PracticeSession not found in finish_session")
        return JsonResponse({"error": "Session not found"})
    except Exception as e:
        print(f"DEBUG: Error in finish_session: {e}")
        return JsonResponse({"error": f"Error moving to next question: {str(e)}"})

@login_required
def practice_summary(request, session_id):
    print(f"DEBUG: practice_summary called with session_id: {session_id}")
    print(f"DEBUG: User: {request.user}")

    try:
        session = get_object_or_404(PracticeSession, pk=session_id, student=request.user)
        print(f"DEBUG: Found session: {session.id}")
        print(f"DEBUG: Session student: {session.student}")
        print(f"DEBUG: Session completed_at: {session.completed_at}")

        attempts = session.attempts.select_related("question").all()
        print(f"DEBUG: Attempts count: {attempts.count()}")

        # Calculate statistics
        total_attempts = attempts.count()
        correct_attempts = 0
        total_time_attempted = 0
        attempted_count = 0

        for attempt in attempts:
            if hasattr(attempt, 'is_correct') and attempt.is_correct:
                correct_attempts += 1
            if hasattr(attempt, 'time_taken_sec') and attempt.time_taken_sec > 0:
                total_time_attempted += attempt.time_taken_sec
                attempted_count += 1

        # Calculate accuracy
        accuracy = 0
        if total_attempts > 0:
            accuracy = round((correct_attempts / total_attempts) * 100, 1)

        # Calculate average time per question
        avg_time_per_question = 0
        if attempted_count > 0:
            avg_time_per_question = round(total_time_attempted / attempted_count, 1)

        # Calculate session duration (if completed)
        session_duration = None
        if hasattr(session, 'completed_at') and hasattr(session, 'started_at') and session.completed_at and session.started_at:
            duration_seconds = (session.completed_at - session.started_at).total_seconds()
            session_duration = round(duration_seconds, 1)
        else:
            # If session is not completed, calculate from start to now
            from django.utils import timezone
            if hasattr(session, 'started_at') and session.started_at:
                duration_seconds = (timezone.now() - session.started_at).total_seconds()
                session_duration = round(duration_seconds, 1)

        print(f"DEBUG: About to render template with session: {session.id}, attempts: {attempts.count()}")

        # Try to render the template directly
        from django.template.loader import render_to_string
        try:
            # Add stats to session object for template access
            session.correct_answers_count = correct_attempts
            session.incorrect_answers_count = total_attempts - correct_attempts
            session.accuracy = accuracy
            
            html_content = render_to_string("practicehub/practice_summary.html", {
                "session": session,
                "attempts": attempts,
                "avg_time_per_question": avg_time_per_question,
                "session_duration": session_duration,
                "total_questions": total_attempts,
                "correct_answers": correct_attempts,
                "incorrect_answers": total_attempts - correct_attempts,
                "accuracy": accuracy,
            })
            print(f"DEBUG: Template rendered successfully, length: {len(html_content)}")
            from django.http import HttpResponse
            return HttpResponse(html_content)
        except Exception as template_error:
            print(f"DEBUG: Template rendering failed: {template_error}")
            import traceback
            traceback.print_exc()
            from django.shortcuts import redirect
            from django.contrib import messages
            messages.error(request, f"Template error: {str(template_error)}")
            return redirect("practicehub:assessment_selection")
    except PracticeSession.DoesNotExist:
        print(f"DEBUG: PracticeSession {session_id} not found")
        from django.shortcuts import redirect
        from django.contrib import messages
        messages.error(request, "Session not found. Please start a new session.")
        return redirect("practicehub:assessment_selection")
    except Exception as e:
        print(f"DEBUG: Exception in practice_summary: {e}")
        import traceback
        traceback.print_exc()
        from django.shortcuts import redirect
        from django.contrib import messages
        messages.error(request, f"Error loading session summary: {str(e)}")
        return redirect("practicehub:assessment_selection")
