from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    # Caregiver
    path("", auth_views.LoginView.as_view(redirect_authenticated_user=True), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("account/", views.account, name="account"),
    path("account/start/", views.start_session, name="start_session"),
    # Resident mode
    path("session/welcome/", views.handover, name="handover"),
    path("session/", views.resident_home, name="resident_home"),
    path("session/topics/", views.resident_domains, name="resident_domains"),
    path("session/feedback/", views.resident_feedback, name="resident_feedback"),
    path("session/exit/", views.resident_exit, name="resident_exit"),
]