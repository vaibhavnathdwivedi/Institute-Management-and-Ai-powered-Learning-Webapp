from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden, JsonResponse
from django.db.models import Count, Max, Q
from django.db.models.functions import Coalesce
from django.db import transaction
from django.contrib import messages
from django.utils.timezone import now
from schools.models import ClassAssessment
from schools.utils import is_mobile_request
from .models import Question, Answer, Upvote
from .forms import QuestionForm, AnswerForm

@login_required
def forum_home(request):
    # 1. Read filters from query params
    selected_class = request.GET.get('class')      # e.g. "10"
    selected_subject = request.GET.get('subject')  # e.g. "Maths"

    # 2. Base queryset
    questions = Question.objects.all()

    # 3. Apply filters if provided
    if selected_class:
        questions = questions.filter(standard=selected_class)

    if selected_subject:
        questions = questions.filter(subject__iexact=selected_subject)

    # 4. Annotate metadata (answer count, latest activity)
    questions = (
        questions
        .annotate(
            answer_count=Count('answers'),
            latest_activity=Coalesce(Max('answers__created_at'), 'created_at'),
        )
        .order_by('-latest_activity')
    )

    # 5. Stats for hero cards (use unfiltered counts for these)
    total_questions = Question.objects.count()
    total_answers = Answer.objects.count()
    unanswered_count = Question.objects.annotate(
        answer_count=Count('answers')
    ).filter(answer_count=0).count()

    # 6. Build distinct filter option lists for dropdowns
    class_options = (
        Question.objects
        .exclude(standard__isnull=True)
        .values_list('standard', flat=True)
        .distinct()
        .order_by('standard')
    )

    subject_options = (
        Question.objects
        .exclude(subject__isnull=True)
        .exclude(subject__exact="")
        .values_list('subject', flat=True)
        .distinct()
        .order_by('subject')
    )

    mobile_view = is_mobile_request(request)

    return render(request, 'forum/forum_home.html', {
        'questions': questions,
        'total_questions': total_questions,
        'total_answers': total_answers,
        'unanswered_count': unanswered_count,
        'class_options': class_options,
        'subject_options': subject_options,
        'selected_class': selected_class,
        'selected_subject': selected_subject,
        'hide_sidebar': True,
        'is_mobile': mobile_view,
    })


@login_required
def ask_question(request):
    if request.user.role != 'student':
        return HttpResponseForbidden("Only students can ask questions.")

    mobile_view = is_mobile_request(request)

    if request.method == "POST":
        form = QuestionForm(request.POST, request.FILES)
        if form.is_valid():
            with transaction.atomic():
                question = form.save(commit=False)
                question.created_by = request.user

                try:
                    assignment = ClassAssessment.objects.filter(account=request.user, role='student').first()
                    if assignment:
                        question.standard = assignment.standard
                        print(f"✅ Class detected: {assignment.standard}")  # Debug check
                    else:
                        question.standard = None
                        print("⚠️ No ClassAssessment found for this user with student role.")
                except Exception as e:
                    question.standard = None
                    print("⚠️ No StudentClassAssignment found for this user.")

                question.save()
                messages.success(request, "✅ Your question has been posted successfully!")
                return redirect('forum_home')
    else:
        form = QuestionForm()
        
    return render(request, 'forum/ask_question.html', {
        'form': form,
        'hide_sidebar': True,
        'is_mobile': mobile_view,
    })


@login_required
def question_detail(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    answers = question.answers.all().order_by('-created_at')
    form = AnswerForm()
    mobile_view = is_mobile_request(request)
    return render(request, 'forum/question_detail.html', {
        'question': question,
        'answers': answers,
        'form': form,
        'hide_sidebar': True,
        'is_mobile': mobile_view,
    })


@login_required
def add_answer(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    if request.user.role in ['teacher', 'principal', 'admin']:
        if request.method == "POST":
            form = AnswerForm(request.POST)
            if form.is_valid():
                answer = form.save(commit=False)
                answer.question = question
                answer.created_by = request.user
                answer.save()
                return redirect('question_detail', question_id=question.id)
    return HttpResponseForbidden("Only teachers, principals, and admins can answer questions.")


@login_required
def upvote_answer(request, answer_id):
    answer = get_object_or_404(Answer, id=answer_id)
    if request.user.role == 'student':
        Upvote.objects.get_or_create(answer=answer, student=request.user)
    return redirect('question_detail', question_id=answer.question.id)


@login_required
def delete_answer(request, answer_id):
    answer = get_object_or_404(Answer, id=answer_id)
    if request.user != answer.created_by and not request.user.is_staff:
        return HttpResponseForbidden("You don't have permission to delete this answer.")
    question_id = answer.question.id
    answer.delete()
    return redirect('question_detail', question_id=question_id)


@login_required
def my_questions(request):
    """
    Student dashboard:
    Shows only the questions created by the logged-in student.
    """
    if request.user.role != 'student':
        # You *can* choose to allow teachers to see this too, but per requirement it's student-facing.
        return HttpResponseForbidden("Only students can view My Questions.")

    # Fetch only THIS user's questions
    questions = (
        Question.objects.filter(created_by=request.user)
        .annotate(
            answer_count=Count('answers'),
            latest_activity=Coalesce(Max('answers__created_at'), 'created_at'),
        )
        .order_by('-latest_activity')
    )

    # We can reuse some stats just for fun/insight
    total_questions = questions.count()
    total_answers = Answer.objects.filter(question__created_by=request.user).count()
    unanswered_count = questions.filter(answers__isnull=True).count()

    mobile_view = is_mobile_request(request)

    return render(request, 'forum/my_questions.html', {
        'questions': questions,
        'total_questions': total_questions,
        'total_answers': total_answers,
        'unanswered_count': unanswered_count,
        'hide_sidebar': True,
        'is_mobile': mobile_view,
    })


@login_required
def my_answers(request):
    """
    Mentor dashboard:
    Shows only the answers written by the logged-in teacher/principal/admin.
    Each answer links back to the question.
    """
    if request.user.role not in ['teacher', 'principal', 'admin']:
        return HttpResponseForbidden("Only teachers, principals, and admins can view My Answers.")

    # Fetch answers written by THIS user
    answers = (
        Answer.objects
        .filter(created_by=request.user)
        .select_related('question', 'created_by', 'question__created_by')
        .annotate(
            upvote_count=Count('upvotes'),
        )
        .order_by('-created_at')
    )

    # Mentor stats (nice to motivate response behavior)
    total_answers = answers.count()
    total_upvotes = sum(a.upvote_count for a in answers)
    # "open" questions = questions you've answered where there are no other mentor answers yet?
    # simple version: unanswered_count is how many student questions still have 0 answers overall
    unanswered_count = Question.objects.filter(answers__isnull=True).count()

    mobile_view = is_mobile_request(request)

    return render(request, 'forum/my_answers.html', {
        'answers': answers,
        'total_answers': total_answers,
        'total_upvotes': total_upvotes,
        'unanswered_count': unanswered_count,
        'hide_sidebar': True,
        'is_mobile': mobile_view,
    })


@login_required
def delete_question(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    if request.user.role in ['teacher', 'principal', 'admin']:
        question.delete()
        return redirect('forum_home')
    return HttpResponseForbidden("Only teachers, principals, and admins can delete questions.")


@login_required
def delete_answer(request, answer_id):
    answer = get_object_or_404(Answer, id=answer_id)
    if request.user.role in ['teacher', 'principal', 'admin']:
        answer.delete()
        return redirect('question_detail', question_id=answer.question.id)
    return HttpResponseForbidden("Only teachers, principals, and admins can delete answers.")
