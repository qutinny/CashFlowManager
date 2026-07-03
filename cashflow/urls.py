from django.contrib.auth import views as auth_views
from django.urls import path

from .forms import RussianAuthenticationForm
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
            authentication_form=RussianAuthenticationForm,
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
    path("users/", views.user_list, name="user_list"),
    path("users/<int:user_id>/", views.user_detail, name="user_detail"),
    path("users/<int:user_id>/edit/", views.user_edit, name="user_edit"),
    path("dictionaries/", views.dictionary_list, name="dictionary_list"),
    path("dictionaries/statuses/create/", views.status_create, name="status_create"),
    path(
        "dictionaries/statuses/<uuid:status_id>/edit/",
        views.status_edit,
        name="status_edit",
    ),
    path(
        "dictionaries/statuses/<uuid:status_id>/delete/",
        views.status_delete,
        name="status_delete",
    ),
    path("dictionaries/types/create/", views.type_create, name="type_create"),
    path(
        "dictionaries/types/<uuid:type_id>/edit/",
        views.type_edit,
        name="type_edit",
    ),
    path(
        "dictionaries/types/<uuid:type_id>/delete/",
        views.type_delete,
        name="type_delete",
    ),
    path(
        "dictionaries/categories/create/",
        views.category_create,
        name="category_create",
    ),
    path(
        "dictionaries/categories/<uuid:category_id>/edit/",
        views.category_edit,
        name="category_edit",
    ),
    path(
        "dictionaries/categories/<uuid:category_id>/delete/",
        views.category_delete,
        name="category_delete",
    ),
    path(
        "dictionaries/subcategories/create/",
        views.subcategory_create,
        name="subcategory_create",
    ),
    path(
        "dictionaries/subcategories/<uuid:subcategory_id>/edit/",
        views.subcategory_edit,
        name="subcategory_edit",
    ),
    path(
        "dictionaries/subcategories/<uuid:subcategory_id>/delete/",
        views.subcategory_delete,
        name="subcategory_delete",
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
