from django.urls import path
from notifications import views

urlpatterns = [
    path("", views.get_notifications, name="get_notifications"),
    path("clear/", views.clear_notifications, name="clear_notifications"),
]
