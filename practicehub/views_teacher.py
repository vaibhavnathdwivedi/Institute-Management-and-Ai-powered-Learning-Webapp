# from django.contrib.auth.decorators import login_required
# from django.db.models import Avg, Count, Q
# from django.shortcuts import get_object_or_404, render
# from django.contrib.auth import get_user_model

# from .models import PracticeSession, Question

# User = get_user_model()

# @login_required
# def class_analytics(request):
#     # Adjust this to your "teacher's class" logic if you have class assignments.
#     # For now, we show global analytics of all students (or filter by teacher's related students if available).
#     # A simple extension is to filter by students in the teacher's sections.

#     # Average score by subject
#     subjects = Question.objects.values_list('subject', flat=True).distinct()
#     subject_stats = []
#     for subj in subjects:
#         sessions = PracticeSession.objects.filter(subject=subj, completed_at__isnull=False)
#         if sessions.exists():
#             avg_score = sessions.aggregate(avg=Avg("correct_count"))["avg"] or 0
#             # since each session has different totals, compute normalized average (%)
#             percent = 0
#             if sessions.count() > 0:
#                 total_pct = 0
#                 for s in sessions:
#                     total_pct += (s.correct_count / max(s.total_questions, 1)) * 100
#                 percent = round(total_pct / sessions.count(), 1)
#             subject_stats.append({"subject": subj, "avg_percent": percent, "count": sessions.count()})

#     # Struggle topics: lowest performing topics across all sessions
#     topic_perf = []
#     topics = Question.objects.values_list('topic', flat=True).distinct()
#     for t in topics:
#         sessions = PracticeSession.objects.filter(topic=t, completed_at__isnull=False)
#         if not sessions.exists():
#             continue
#         total_pct = 0
#         for s in sessions:
#             total_pct += (s.correct_count / max(s.total_questions, 1)) * 100
#         avg_pct = total_pct / sessions.count()
#         # Get the subject for this topic by looking at any question with this topic
#         subject = Question.objects.filter(topic=t).first()
#         subject_name = subject.subject if subject else "Unknown"
#         topic_perf.append({"topic": t, "subject": subject_name, "avg_percent": round(avg_pct, 1)})

#     topic_perf.sort(key=lambda x: x["avg_percent"])
#     struggle_topics = topic_perf[:5]

#     # Students list (for drill down) – replace with teacher's class if you have it
#     students = User.objects.filter(groups__name="Student").order_by("first_name", "last_name")[:200]

#     return render(request, "practicehub/analytics_class.html", {
#         "subject_stats": subject_stats,
#         "struggle_topics": struggle_topics,
#         "students": students,
#     })

# @login_required
# def student_detail(request, user_id):
#     student = get_user_or_404_student(user_id)
#     sessions = PracticeSession.objects.filter(student=student, completed_at__isnull=False).order_by("-completed_at")
#     # Per-subject average
#     per_subject = []
#     subjects = Question.objects.filter(
#         practice_session__student=student,
#         practice_session__completed_at__isnull=False
#     ).values_list('subject', flat=True).distinct()
#     for subj in subjects:
#         ss = sessions.filter(subject=subj)
#         if not ss.exists():
#             continue
#         total_pct = 0
#         for s in ss:
#             total_pct += (s.correct_count / max(s.total_questions, 1)) * 100
#         per_subject.append({"subject": subj, "avg_percent": round(total_pct / ss.count(), 1)})

#     # weak topics for the student
#     per_topic = []
#     topics = Question.objects.filter(
#         practice_session__student=student,
#         practice_session__completed_at__isnull=False
#     ).values_list('topic', flat=True).distinct()
#     for t in topics:
#         ss = sessions.filter(topic=t)
#         if not ss.exists():
#             continue
#         total_pct = 0
#         for s in ss:
#             total_pct += (s.correct_count / max(s.total_questions, 1)) * 100
#         # Get the subject for this topic
#         subject = Question.objects.filter(topic=t).first()
#         subject_name = subject.subject if subject else "Unknown"
#         per_topic.append({"topic": t, "subject": subject_name, "avg_percent": round(total_pct / ss.count(), 1)})

#     per_topic.sort(key=lambda x: x["avg_percent"])
#     weak_topics = per_topic[:5]

#     return render(request, "practicehub/analytics_student.html", {
#         "student": student,
#         "sessions": sessions,
#         "per_subject": per_subject,
#         "weak_topics": weak_topics,
#     })

# def get_user_or_404_student(user_id):
#     from django.shortcuts import get_object_or_404
#     from django.contrib.auth import get_user_model
#     User = get_user_model()
#     return get_object_or_404(User, pk=user_id, groups__name="Student")
