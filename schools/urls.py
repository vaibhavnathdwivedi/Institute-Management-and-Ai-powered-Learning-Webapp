from django.urls import path
from schools import views


urlpatterns = [
    path("api/fetch_class_data/", views.fetch_class_data, name="fetch_class_data"),
    path("api/change-password", views.change_password, name="change_password"),
    path("api/add_student", views.add_student, name="add_student"),
    path("api/bulk_add_student", views.bulk_add_student, name="bulk_add_student"),
    path("api/add_teacher", views.add_teacher, name="add_teacher"),
    path("api/bulk_upload_teachers", views.bulk_upload_teachers, name="bulk_upload_teachers"),
    path("api/delete_teacher", views.delete_teacher, name="delete_teacher"),
    path("api/update_student", views.update_student, name="update_student"),
    path("api/update_teacher", views.update_teacher, name="update_teacher"),
    path("api/event", views.get_events, name="events"),
    path("api/add_event", views.add_event, name="add_event"),
    path("api/delete_event", views.delete_event, name="delete_event"),
    path("api/add_attendance", views.add_attendance, name="add_attendance"),
    path("api/get_attendance", views.get_attendance, name="get_attendance"),
    path("api/get_fee_status/", views.get_fee_status, name="get_fee_status"),
    path("api/update_fee_status", views.update_fee_status, name="update_fee_status"),
    path("api/get_all_students", views.get_all_students, name="get_all_students"),
    path("api/get_all_teachers", views.get_all_teachers, name="get_all_teachers"),
    path("api/send_montly_attendance_mail", views.send_montly_attendance_mail, name="send_montly_attendance_mail"),
    path("dashboard", views.dashboard, name="dashboard"),
    path("teacher/dashboard/v2", views.teacher_dashboard_v2, name="teacher_dashboard_v2"),
    path("teacher/dashboard/legacy", views.teacher_dashboard_legacy, name="teacher_dashboard_legacy"),
    path("student/dashboard/legacy", views.student_dashboard_legacy, name="student_dashboard_legacy"),
    path("api/get_student_progress", views.get_student_progress, name="get_student_progress"),
    path("featurehub", views.featurehub, name="featurehub"),
    
    # Student-teacher linking endpoints
    path(
        "api/student_add_teacher",
        views.student_add_teacher,
        name="student_add_teacher"
    ),
    path(
        "api/teacher_add_student",
        views.teacher_add_student,
        name="teacher_add_student"
    ),
]
