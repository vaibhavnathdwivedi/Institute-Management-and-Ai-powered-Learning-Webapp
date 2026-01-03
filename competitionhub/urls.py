from django.urls import path
from . import views

app_name = "competitionhub"

urlpatterns = [
    # Principal (Question Bank)
    path("manage/", views.manage_questions, name="manage_questions"),
    path("add/", views.add_question, name="add_question"),
    path("edit/<int:pk>/", views.edit_question, name="edit_question"),
    path("delete/<int:pk>/", views.delete_question, name="delete_question"),
    path("detail/<int:pk>/", views.question_detail, name="question_detail"),
    path("bulk/", views.bulk_upload_simple, name="bulk_upload"),
    path("bulk/template/", views.bulk_template, name="bulk_template"),

    # Options (Dependent dropdowns)
    path("options/subjects/", views.get_subjects, name="get_subjects"),
    path("options/topics/", views.get_topics, name="get_topics"),
    path("options/subtopics/", views.get_subtopics, name="get_subtopics"),

    # Student (Assessments)
    path("select/", views.assessment_selection, name="assessment_selection"),
    path("start/", views.start_assessment, name="start_assessment"),
    path("player/<int:session_id>/", views.assessment_player, name="assessment_player"),
    path("player/<int:session_id>/submit/", views.submit_answer, name="submit_answer"),
    path("player/<int:session_id>/finish/", views.finish_session, name="finish_session"),
    path("player/<int:session_id>/skip/", views.skip_question, name="skip_question"),
    path("summary/<int:session_id>/", views.practice_summary, name="practice_summary"),
]
