from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "cashflow"

urlpatterns = [
    path("", views.home, name="home"),
    path("app/", views.record_list, name="record_list"),
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(
            template_name="cashflow/auth/login.html",
        ),
        name="login",
    ),
    path(
        "accounts/logout/",
        views.logout_user,
        name="logout",
    ),
    path(
        "register/",
        views.register,
        name="register",
    ),
]
