import csv

from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Count, Sum
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.dateparse import parse_date

from .forms import (
    CashFlowRecordForm,
    CategoryForm,
    RussianUserCreationForm,
    StatusForm,
    SubcategoryForm,
    TransactionTypeForm,
    UserRoleForm,
)
from .models import (
    CashFlowRecord,
    Category,
    Status,
    Subcategory,
    TransactionType,
)


def is_staff_user(user):
    return user.is_staff or user.is_superuser


def get_record_list_back_url(request):
    return request.session.get("last_record_list_url", "/app/")


def get_object_or_none(queryset, object_id):
    if not object_id:
        return None

    try:
        return queryset.get(id=object_id)
    except (queryset.model.DoesNotExist, ValidationError, ValueError):
        return None


def get_user_filtered_records(request):
    records = CashFlowRecord.objects.filter(user=request.user).select_related(
        "status",
        "subcategory",
        "subcategory__category",
        "subcategory__category__type",
    )

    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")
    status_id = request.GET.get("status")
    type_id = request.GET.get("type")
    category_id = request.GET.get("category")
    subcategory_id = request.GET.get("subcategory")
    page_size = request.GET.get("page_size", "10")
    filter_errors = []

    if page_size not in {"10", "25", "50"}:
        page_size = "10"

    selected_type = get_object_or_none(TransactionType.objects.all(), type_id)
    selected_status = get_object_or_none(Status.objects.all(), status_id)

    if type_id and not selected_type:
        type_id = ""
        category_id = ""
        subcategory_id = ""

    if status_id and not selected_status:
        status_id = ""

    selected_category = get_object_or_none(
        Category.objects.select_related("type"),
        category_id,
    )

    if category_id and not selected_category:
        category_id = ""
        subcategory_id = ""
    elif selected_category and type_id and selected_category.type_id != selected_type.id:
        category_id = ""
        subcategory_id = ""
        selected_category = None

    selected_subcategory = get_object_or_none(
        Subcategory.objects.select_related("category", "category__type"),
        subcategory_id,
    )

    if subcategory_id and not selected_subcategory:
        subcategory_id = ""
    elif selected_subcategory:
        if (
            category_id
            and selected_category
            and selected_subcategory.category_id != selected_category.id
        ):
            subcategory_id = ""
            selected_subcategory = None
        elif (
            type_id
            and selected_type
            and selected_subcategory.category.type_id != selected_type.id
        ):
            subcategory_id = ""
            selected_subcategory = None

    parsed_date_from = parse_date(date_from) if date_from else None
    parsed_date_to = parse_date(date_to) if date_to else None
    should_apply_dates = True

    if parsed_date_from and parsed_date_to and parsed_date_from > parsed_date_to:
        filter_errors.append("Дата начала не может быть позже даты окончания.")
        should_apply_dates = False

    if parsed_date_from and should_apply_dates:
        records = records.filter(operation_date__gte=date_from)

    if parsed_date_to and should_apply_dates:
        records = records.filter(operation_date__lte=date_to)

    if status_id:
        records = records.filter(status_id=status_id)

    if type_id:
        records = records.filter(subcategory__category__type_id=type_id)

    if category_id:
        records = records.filter(subcategory__category_id=category_id)

    if subcategory_id:
        records = records.filter(subcategory_id=subcategory_id)

    filters = {
        "date_from": date_from or "",
        "date_to": date_to or "",
        "status": status_id or "",
        "type": type_id or "",
        "category": category_id or "",
        "subcategory": subcategory_id or "",
        "page_size": page_size,
    }

    return records, filters, filter_errors


def get_available_record_filter_options(filters):
    type_id = filters.get("type")
    category_id = filters.get("category")
    subcategory_id = filters.get("subcategory")

    available_types = TransactionType.objects.all()
    available_categories = Category.objects.select_related("type")
    available_subcategories = Subcategory.objects.select_related(
        "category",
        "category__type",
    )

    selected_subcategory = get_object_or_none(
        Subcategory.objects.select_related("category", "category__type"),
        subcategory_id,
    )

    if category_id:
        available_subcategories = available_subcategories.filter(
            category_id=category_id,
        )
    elif type_id:
        available_subcategories = available_subcategories.filter(
            category__type_id=type_id,
        )

    if type_id:
        available_categories = available_categories.filter(type_id=type_id)
    elif selected_subcategory:
        available_categories = available_categories.filter(
            id=selected_subcategory.category_id,
        )

    return available_types, available_categories, available_subcategories


@login_required
def home(request):
    return redirect("cashflow:record_list")


@login_required
def record_detail(request, record_id):
    record = get_object_or_404(
        CashFlowRecord.objects.select_related(
            "status",
            "subcategory",
            "subcategory__category",
            "subcategory__category__type",
        ),
        id=record_id,
        user=request.user,
    )

    back_url = get_record_list_back_url(request)

    return render(
        request,
        "cashflow/record_detail.html",
        {
            "record": record,
            "back_url": back_url,
        },
    )


@login_required
def record_list(request):
    request.session["last_record_list_url"] = request.get_full_path()

    records, filters, filter_errors = get_user_filtered_records(request)

    total_records = records.count()
    total_amount = records.aggregate(total=Sum("amount"))["total"] or 0

    used_categories_count = (
        records.values("subcategory__category_id").distinct().count()
    )
    used_subcategories_count = records.values("subcategory_id").distinct().count()

    page_size = filters["page_size"]
    (
        available_types,
        available_categories,
        available_subcategories,
    ) = get_available_record_filter_options(filters)
    paginator = Paginator(records, int(page_size))
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "records": page_obj,
        "page_obj": page_obj,
        "paginator": paginator,
        "total_records": total_records,
        "page_size": page_size,
        "total_amount": total_amount,
        "used_categories_count": used_categories_count,
        "used_subcategories_count": used_subcategories_count,
        "statuses": Status.objects.all(),
        "available_types": available_types,
        "available_categories": available_categories,
        "available_subcategories": available_subcategories,
        "filters": filters,
        "filter_errors": filter_errors,
    }

    return render(request, "cashflow/record_list.html", context)


@login_required
def record_export(request):
    records, _, _ = get_user_filtered_records(request)

    response = HttpResponse(
        content_type="text/csv; charset=utf-8-sig",
    )
    response["Content-Disposition"] = 'attachment; filename="cashflow_records.csv"'

    response.write("\ufeff")

    writer = csv.writer(response, delimiter=";")

    writer.writerow(
        [
            "Дата",
            "Статус",
            "Тип",
            "Категория",
            "Подкатегория",
            "Сумма",
            "Комментарий",
        ],
    )

    for record in records:
        writer.writerow(
            [
                record.operation_date.strftime("%d.%m.%Y"),
                record.status.name,
                record.type.name,
                record.category.name,
                record.subcategory.name,
                record.amount,
                record.comment,
            ],
        )

    return response


@login_required
def profile(request):
    return render(request, "cashflow/profile.html")


@login_required
def record_create(request):
    back_url = get_record_list_back_url(request)

    if request.method == "POST":
        form = CashFlowRecordForm(request.POST)

        if form.is_valid():
            record = form.save(commit=False)
            record.user = request.user
            record.save()
            return redirect(back_url)
    else:
        form = CashFlowRecordForm()

    return render(
        request,
        "cashflow/record_form.html",
        {
            "form": form,
            "back_url": back_url,
        },
    )


@login_required
def record_edit(request, record_id):
    record = get_object_or_404(
        CashFlowRecord,
        id=record_id,
        user=request.user,
    )
    back_url = get_record_list_back_url(request)

    if request.method == "POST":
        form = CashFlowRecordForm(request.POST, instance=record)

        if form.is_valid():
            form.save()
            return redirect(back_url)
    else:
        form = CashFlowRecordForm(instance=record)

    return render(
        request,
        "cashflow/record_form.html",
        {
            "form": form,
            "record": record,
            "is_edit": True,
            "back_url": back_url,
        },
    )


@login_required
def record_delete(request, record_id):
    record = get_object_or_404(
        CashFlowRecord,
        id=record_id,
        user=request.user,
    )
    back_url = get_record_list_back_url(request)

    if request.method == "POST":
        record.delete()
        return redirect(back_url)

    return render(
        request,
        "cashflow/record_confirm_delete.html",
        {
            "record": record,
            "back_url": back_url,
        },
    )


@login_required
def category_options(request):
    type_id = request.GET.get("type_id")

    categories = Category.objects.select_related("type")

    if type_id:
        try:
            categories = Category.objects.filter(type_id=type_id).order_by("name")
        except (ValidationError, ValueError):
            categories = Category.objects.none()
    else:
        categories = categories.order_by("type__name", "name")

    return JsonResponse(
        {
            "items": [
                {
                    "id": str(category.id),
                    "name": category.name,
                    "type_id": str(category.type_id),
                }
                for category in categories
            ],
        },
    )


@login_required
def subcategory_options(request):
    category_id = request.GET.get("category_id")
    type_id = request.GET.get("type_id")

    subcategories = Subcategory.objects.select_related("category", "category__type")

    if category_id:
        try:
            subcategories = Subcategory.objects.filter(
                category_id=category_id,
            ).order_by("name")
        except (ValidationError, ValueError):
            subcategories = Subcategory.objects.none()
    elif type_id:
        try:
            subcategories = subcategories.filter(
                category__type_id=type_id,
            ).order_by("category__name", "name")
        except (ValidationError, ValueError):
            subcategories = Subcategory.objects.none()
    else:
        subcategories = subcategories.order_by(
            "category__type__name",
            "category__name",
            "name",
        )

    return JsonResponse(
        {
            "items": [
                {
                    "id": str(subcategory.id),
                    "name": subcategory.name,
                    "category_id": str(subcategory.category_id),
                    "type_id": str(subcategory.category.type_id),
                }
                for subcategory in subcategories
            ],
        },
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def admin_dashboard(request):
    records = CashFlowRecord.objects.select_related(
        "user",
        "status",
        "subcategory",
        "subcategory__category",
        "subcategory__category__type",
    )

    total_amount = records.aggregate(total=Sum("amount"))["total"] or 0

    statuses_count = Status.objects.count()
    types_count = TransactionType.objects.count()
    categories_count = Category.objects.count()
    subcategories_count = Subcategory.objects.count()

    context = {
        "records_count": records.count(),
        "total_amount": total_amount,
        "users_count": records.values("user_id").distinct().count(),
        "statuses_count": statuses_count,
        "types_count": types_count,
        "categories_count": categories_count,
        "subcategories_count": subcategories_count,
        "dictionaries_count": (
            statuses_count + types_count + categories_count + subcategories_count
        ),
        "latest_records": records[:8],
    }

    return render(request, "cashflow/admin_dashboard.html", context)


def get_dictionary_url(tab):
    return f"{reverse('cashflow:dictionary_list')}?tab={tab}"


@user_passes_test(is_staff_user, login_url="cashflow:login")
def dictionary_list(request):
    active_tab = request.GET.get("tab", "statuses")

    if active_tab not in {"statuses", "types", "categories", "subcategories"}:
        active_tab = "statuses"

    context = {
        "active_tab": active_tab,
        "statuses": Status.objects.annotate(
            usage_count=Count("records", distinct=True),
        ),
        "types": TransactionType.objects.annotate(
            category_count=Count("categories", distinct=True),
            usage_count=Count("categories__subcategories__records", distinct=True),
        ),
        "categories": Category.objects.select_related("type").annotate(
            subcategory_count=Count("subcategories", distinct=True),
            usage_count=Count("subcategories__records", distinct=True),
        ),
        "subcategories": Subcategory.objects.select_related(
            "category",
            "category__type",
        ).annotate(
            usage_count=Count("records", distinct=True),
        ),
    }

    return render(request, "cashflow/dictionaries/list.html", context)


def dictionary_form_view(
    request,
    form_class,
    tab,
    title,
    subtitle,
    success_message,
    instance=None,
):
    back_url = get_dictionary_url(tab)

    if request.method == "POST":
        form = form_class(request.POST, instance=instance)

        if form.is_valid():
            form.save()
            messages.success(request, success_message)
            return redirect(back_url)
    else:
        form = form_class(instance=instance)

    return render(
        request,
        "cashflow/dictionaries/form.html",
        {
            "form": form,
            "title": title,
            "subtitle": subtitle,
            "back_url": back_url,
            "submit_label": "Сохранить",
        },
    )


def dictionary_delete_view(
    request,
    obj,
    tab,
    object_type_label,
    can_delete,
    delete_block_reason,
    success_message,
):
    back_url = get_dictionary_url(tab)

    if request.method == "POST":
        if not can_delete():
            messages.error(request, delete_block_reason)
            return redirect(back_url)

        try:
            obj.delete()
        except ProtectedError:
            messages.error(request, delete_block_reason)
            return redirect(back_url)

        messages.success(request, success_message)
        return redirect(back_url)

    return render(
        request,
        "cashflow/dictionaries/confirm_delete.html",
        {
            "object_name": obj.name,
            "object_type_label": object_type_label,
            "back_url": back_url,
            "can_delete": can_delete(),
            "delete_block_reason": delete_block_reason,
        },
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def status_create(request):
    return dictionary_form_view(
        request=request,
        form_class=StatusForm,
        tab="statuses",
        title="Добавить статус",
        subtitle="Создайте новый статус операции.",
        success_message="Статус создан.",
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def status_edit(request, status_id):
    status = get_object_or_404(Status, id=status_id)

    return dictionary_form_view(
        request=request,
        form_class=StatusForm,
        tab="statuses",
        title="Редактировать статус",
        subtitle="Измените название статуса операции.",
        success_message="Статус обновлен.",
        instance=status,
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def status_delete(request, status_id):
    status = get_object_or_404(Status, id=status_id)
    delete_block_reason = "Нельзя удалить статус, потому что он используется в операциях."

    return dictionary_delete_view(
        request=request,
        obj=status,
        tab="statuses",
        object_type_label="статус",
        can_delete=lambda: not CashFlowRecord.objects.filter(status=status).exists(),
        delete_block_reason=delete_block_reason,
        success_message="Статус удален.",
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def type_create(request):
    return dictionary_form_view(
        request=request,
        form_class=TransactionTypeForm,
        tab="types",
        title="Добавить тип",
        subtitle="Создайте новый тип операции.",
        success_message="Тип создан.",
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def type_edit(request, type_id):
    transaction_type = get_object_or_404(TransactionType, id=type_id)

    return dictionary_form_view(
        request=request,
        form_class=TransactionTypeForm,
        tab="types",
        title="Редактировать тип",
        subtitle="Измените название типа операции.",
        success_message="Тип обновлен.",
        instance=transaction_type,
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def type_delete(request, type_id):
    transaction_type = get_object_or_404(TransactionType, id=type_id)
    delete_block_reason = (
        "Нельзя удалить тип, потому что у него есть категории или связанные операции."
    )

    return dictionary_delete_view(
        request=request,
        obj=transaction_type,
        tab="types",
        object_type_label="тип",
        can_delete=lambda: (
            not Category.objects.filter(type=transaction_type).exists()
            and not CashFlowRecord.objects.filter(
                subcategory__category__type=transaction_type,
            ).exists()
        ),
        delete_block_reason=delete_block_reason,
        success_message="Тип удален.",
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def category_create(request):
    return dictionary_form_view(
        request=request,
        form_class=CategoryForm,
        tab="categories",
        title="Добавить категорию",
        subtitle="Создайте новую категорию и привяжите ее к типу.",
        success_message="Категория создана.",
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def category_edit(request, category_id):
    category = get_object_or_404(Category, id=category_id)

    return dictionary_form_view(
        request=request,
        form_class=CategoryForm,
        tab="categories",
        title="Редактировать категорию",
        subtitle="Измените название категории или ее тип.",
        success_message="Категория обновлена.",
        instance=category,
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def category_delete(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    delete_block_reason = (
        "Нельзя удалить категорию, потому что у нее есть подкатегории или "
        "связанные операции."
    )

    return dictionary_delete_view(
        request=request,
        obj=category,
        tab="categories",
        object_type_label="категорию",
        can_delete=lambda: (
            not Subcategory.objects.filter(category=category).exists()
            and not CashFlowRecord.objects.filter(
                subcategory__category=category,
            ).exists()
        ),
        delete_block_reason=delete_block_reason,
        success_message="Категория удалена.",
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def subcategory_create(request):
    return dictionary_form_view(
        request=request,
        form_class=SubcategoryForm,
        tab="subcategories",
        title="Добавить подкатегорию",
        subtitle="Создайте новую подкатегорию и привяжите ее к категории.",
        success_message="Подкатегория создана.",
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def subcategory_edit(request, subcategory_id):
    subcategory = get_object_or_404(Subcategory, id=subcategory_id)

    return dictionary_form_view(
        request=request,
        form_class=SubcategoryForm,
        tab="subcategories",
        title="Редактировать подкатегорию",
        subtitle="Измените название подкатегории или ее категорию.",
        success_message="Подкатегория обновлена.",
        instance=subcategory,
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def subcategory_delete(request, subcategory_id):
    subcategory = get_object_or_404(Subcategory, id=subcategory_id)
    delete_block_reason = (
        "Нельзя удалить подкатегорию, потому что она используется в операциях."
    )

    return dictionary_delete_view(
        request=request,
        obj=subcategory,
        tab="subcategories",
        object_type_label="подкатегорию",
        can_delete=lambda: not CashFlowRecord.objects.filter(
            subcategory=subcategory,
        ).exists(),
        delete_block_reason=delete_block_reason,
        success_message="Подкатегория удалена.",
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def user_list(request):
    User = get_user_model()
    users = User.objects.annotate(
        records_count=Count("cashflow_records", distinct=True),
    ).order_by("username")

    return render(
        request,
        "cashflow/users/list.html",
        {
            "users": users,
        },
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def user_detail(request, user_id):
    User = get_user_model()
    viewed_user = get_object_or_404(User, id=user_id)
    records_count = CashFlowRecord.objects.filter(user=viewed_user).count()

    return render(
        request,
        "cashflow/users/detail.html",
        {
            "viewed_user": viewed_user,
            "records_count": records_count,
        },
    )


@user_passes_test(is_staff_user, login_url="cashflow:login")
def user_edit(request, user_id):
    User = get_user_model()
    edited_user = get_object_or_404(User, id=user_id)

    if (
        request.user.is_staff
        and not request.user.is_superuser
        and edited_user.is_superuser
    ):
        messages.error(
            request,
            "Недостаточно прав для редактирования суперадминистратора.",
        )
        return redirect("cashflow:user_list")

    if request.method == "POST":
        form = UserRoleForm(
            request.POST,
            instance=edited_user,
            current_user=request.user,
        )

        if form.is_valid():
            form.save()
            messages.success(request, "Пользователь обновлен.")
            return redirect("cashflow:user_detail", user_id=edited_user.id)
    else:
        form = UserRoleForm(instance=edited_user, current_user=request.user)

    return render(
        request,
        "cashflow/users/form.html",
        {
            "form": form,
            "edited_user": edited_user,
        },
    )


def register(request):
    if request.user.is_authenticated:
        return redirect("cashflow:record_list")

    if request.method == "POST":
        form = RussianUserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("cashflow:record_list")
    else:
        form = RussianUserCreationForm()

    return render(
        request,
        "cashflow/auth/register.html",
        {
            "form": form,
        },
    )


@login_required
def logout_user(request):
    logout(request)
    return redirect("cashflow:login")
