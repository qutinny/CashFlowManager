import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name="id",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="создано",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="обновлено",
    )

    class Meta:
        abstract = True


class Status(TimeStampedModel):
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="название",
    )

    class Meta:
        verbose_name = "статус"
        verbose_name_plural = "статусы"
        ordering = ["name"]

    def __str__(self):
        return self.name


class TransactionType(TimeStampedModel):
    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="название",
    )

    class Meta:
        verbose_name = "тип операции"
        verbose_name_plural = "типы операций"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Category(TimeStampedModel):
    type = models.ForeignKey(
        TransactionType,
        on_delete=models.PROTECT,
        related_name="categories",
        verbose_name="тип операции",
    )
    name = models.CharField(
        max_length=100,
        verbose_name="название",
    )

    class Meta:
        verbose_name = "категория"
        verbose_name_plural = "категории"
        ordering = ["type__name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["type", "name"],
                name="unique_category_name_per_type",
            )
        ]

    def __str__(self):
        return f"{self.type} / {self.name}"


class Subcategory(TimeStampedModel):
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="subcategories",
        verbose_name="категория",
    )
    name = models.CharField(
        max_length=100,
        verbose_name="название",
    )

    class Meta:
        verbose_name = "подкатегория"
        verbose_name_plural = "подкатегории"
        ordering = ["category__type__name", "category__name", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["category", "name"],
                name="unique_subcategory_name_per_category",
            )
        ]

    def __str__(self):
        return f"{self.category} / {self.name}"


class CashFlowRecord(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="cashflow_records",
        verbose_name="пользователь",
    )

    operation_date = models.DateField(
        default=timezone.localdate,
        verbose_name="дата операции",
    )

    status = models.ForeignKey(
        Status,
        on_delete=models.PROTECT,
        related_name="records",
        verbose_name="статус",
    )

    subcategory = models.ForeignKey(
        Subcategory,
        on_delete=models.PROTECT,
        related_name="records",
        verbose_name="подкатегория",
    )

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="сумма",
    )

    comment = models.TextField(
        blank=True,
        verbose_name="комментарий",
    )

    class Meta:
        verbose_name = "операция"
        verbose_name_plural = "операции"
        ordering = ["-operation_date", "-created_at"]
        indexes = [
            models.Index(fields=["user", "operation_date"]),
            models.Index(fields=["user", "status"]),
            models.Index(fields=["operation_date"]),
        ]

    def __str__(self):
        return f"{self.operation_date} — {self.amount} ₽"

    @property
    def category(self):
        return self.subcategory.category

    @property
    def type(self):
        return self.subcategory.category.type

    def clean(self):
        super().clean()

        if self.amount is not None and self.amount <= 0:
            raise ValidationError({"amount": "Сумма должна быть больше нуля."})
