import csv

from django.http import HttpResponse, JsonResponse
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CashFlowRecordForm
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

    if date_from:
        records = records.filter(operation_date__gte=date_from)

    if date_to:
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
    }

    return records, filters


@login_required
def home(request):
    if request.user.is_staff or request.user.is_superuser:
        return redirect("cashflow:admin_dashboard")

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

    records, filters = get_user_filtered_records(request)

    total_records = records.count()
    total_amount = records.aggregate(total=Sum("amount"))["total"] or 0

    used_categories_count = (
        records.values("subcategory__category_id").distinct().count()
    )
    used_subcategories_count = records.values("subcategory_id").distinct().count()

    page_size = request.GET.get("page_size", "10")

    if page_size not in {"10", "25", "50"}:
        page_size = "10"

    filters["page_size"] = page_size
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
        "types": TransactionType.objects.all(),
        "categories": Category.objects.select_related("type"),
        "subcategories": Subcategory.objects.select_related(
            "category",
            "category__type",
        ),
        "filters": filters,
    }

    return render(request, "cashflow/record_list.html", context)


@login_required
def record_export(request):
    records, _ = get_user_filtered_records(request)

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

    categories = Category.objects.none()

    if type_id:
        categories = Category.objects.filter(type_id=type_id).order_by("name")

    return JsonResponse(
        {
            "items": [
                {
                    "id": str(category.id),
                    "name": category.name,
                }
                for category in categories
            ],
        },
    )


@login_required
def subcategory_options(request):
    category_id = request.GET.get("category_id")

    subcategories = Subcategory.objects.none()

    if category_id:
        subcategories = Subcategory.objects.filter(
            category_id=category_id,
        ).order_by("name")

    return JsonResponse(
        {
            "items": [
                {
                    "id": str(subcategory.id),
                    "name": subcategory.name,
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


def register(request):
    if request.user.is_authenticated:
        return redirect("cashflow:record_list")

    if request.method == "POST":
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("cashflow:record_list")
    else:
        form = UserCreationForm()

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
