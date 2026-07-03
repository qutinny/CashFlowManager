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
    path("app/records/create/", views.record_create, name="record_create"),
    path("ajax/categories/", views.category_options, name="category_options"),
    path("ajax/subcategories/", views.subcategory_options, name="subcategory_options"),
    path("profile/", views.profile, name="profile"),
    path("app/records/<uuid:record_id>/", views.record_detail, name="record_detail"),
    path("app/records/<uuid:record_id>/edit/", views.record_edit, name="record_edit"),
    path("app/records/<uuid:record_id>/delete/", views.record_delete, name="record_delete"),
    path("app/export/", views.record_export, name="record_export"),
]
