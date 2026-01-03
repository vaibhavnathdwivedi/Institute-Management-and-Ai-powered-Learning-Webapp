from django.urls import path
from . import views

urlpatterns = [
    path('', views.forum_home, name='forum_home'),
    path('ask/', views.ask_question, name='ask_question'),
    path('question/<int:question_id>/', views.question_detail, name='question_detail'),
    path('question/<int:question_id>/answer/', views.add_answer, name='add_answer'),
    path('answer/<int:answer_id>/upvote/', views.upvote_answer, name='upvote_answer'),
    path('question/<int:question_id>/delete/', views.delete_question, name='delete_question'),
    path('answer/<int:answer_id>/delete/', views.delete_answer, name='delete_answer'),
    
    # New URLs for My Questions and My Answers
    path('my-questions/', views.my_questions, name='my_questions'),
    path('my-answers/', views.my_answers, name='my_answers'),
]
