from django.contrib import admin

from .models import (
    CashFlowRecord,
    Category,
    Status,
    Subcategory,
    TransactionType,
)


@admin.register(Status)
class StatusAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "created_at", "updated_at")
    search_fields = ("name",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(TransactionType)
class TransactionTypeAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "created_at", "updated_at")
    search_fields = ("name",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "type", "created_at", "updated_at")
    list_filter = ("type",)
    search_fields = ("name", "type__name")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Subcategory)
class SubcategoryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "category",
        "get_type",
        "created_at",
        "updated_at",
    )
    list_filter = ("category__type", "category")
    search_fields = (
        "name",
        "category__name",
        "category__type__name",
    )
    readonly_fields = ("created_at", "updated_at")

    @admin.display(description="тип")
    def get_type(self, obj):
        return obj.category.type


@admin.register(CashFlowRecord)
class CashFlowRecordAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "operation_date",
        "user",
        "status",
        "get_type",
        "get_category",
        "subcategory",
        "amount",
        "created_at",
        "updated_at",
    )
    list_filter = (
        "operation_date",
        "status",
        "subcategory__category__type",
        "subcategory__category",
        "subcategory",
    )
    search_fields = (
        "comment",
        "user__username",
        "status__name",
        "subcategory__name",
        "subcategory__category__name",
        "subcategory__category__type__name",
    )
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "operation_date"

    @admin.display(description="тип")
    def get_type(self, obj):
        return obj.type

    @admin.display(description="категория")
    def get_category(self, obj):
        return obj.category
