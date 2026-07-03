import uuid
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from .models import (
    CashFlowRecord,
    Category,
    Status,
    Subcategory,
    TransactionType,
)


class InitialDictionariesTest(TestCase):
    def test_initial_statuses_are_created(self):
        self.assertTrue(Status.objects.filter(name="Бизнес").exists())
        self.assertTrue(Status.objects.filter(name="Личное").exists())
        self.assertTrue(Status.objects.filter(name="Налог").exists())

    def test_initial_transaction_types_are_created(self):
        self.assertTrue(TransactionType.objects.filter(name="Пополнение").exists())
        self.assertTrue(TransactionType.objects.filter(name="Списание").exists())

    def test_initial_categories_and_subcategories_are_created(self):
        withdrawal_type = TransactionType.objects.get(name="Списание")

        infrastructure = Category.objects.get(
            type=withdrawal_type,
            name="Инфраструктура",
        )
        marketing = Category.objects.get(
            type=withdrawal_type,
            name="Маркетинг",
        )

        self.assertTrue(
            Subcategory.objects.filter(
                category=infrastructure,
                name="VPS",
            ).exists()
        )
        self.assertTrue(
            Subcategory.objects.filter(
                category=infrastructure,
                name="Proxy",
            ).exists()
        )
        self.assertTrue(
            Subcategory.objects.filter(
                category=marketing,
                name="Farpost",
            ).exists()
        )
        self.assertTrue(
            Subcategory.objects.filter(
                category=marketing,
                name="Avito",
            ).exists()
        )


class CashFlowModelsTest(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="testuser",
            password="testpass123",
        )
        self.status = Status.objects.create(name="Test status")
        self.transaction_type = TransactionType.objects.create(name="Test type")
        self.category = Category.objects.create(
            type=self.transaction_type,
            name="Test category",
        )
        self.subcategory = Subcategory.objects.create(
            category=self.category,
            name="Test subcategory",
        )

    def test_models_use_uuid_primary_keys(self):
        self.assertIsInstance(self.status.id, uuid.UUID)
        self.assertIsInstance(self.transaction_type.id, uuid.UUID)
        self.assertIsInstance(self.category.id, uuid.UUID)
        self.assertIsInstance(self.subcategory.id, uuid.UUID)

    def test_cashflow_record_gets_category_and_type_from_subcategory(self):
        record = CashFlowRecord.objects.create(
            user=self.user,
            status=self.status,
            subcategory=self.subcategory,
            amount=Decimal("1000.00"),
            comment="Test payment",
        )

        self.assertEqual(record.category, self.category)
        self.assertEqual(record.type, self.transaction_type)

    def test_cashflow_record_amount_must_be_positive(self):
        record = CashFlowRecord(
            user=self.user,
            status=self.status,
            subcategory=self.subcategory,
            amount=Decimal("0.00"),
        )

        with self.assertRaises(ValidationError):
            record.full_clean()

    def test_used_status_cannot_be_deleted(self):
        CashFlowRecord.objects.create(
            user=self.user,
            status=self.status,
            subcategory=self.subcategory,
            amount=Decimal("1000.00"),
        )

        with self.assertRaises(ProtectedError):
            self.status.delete()

    def test_used_subcategory_cannot_be_deleted(self):
        CashFlowRecord.objects.create(
            user=self.user,
            status=self.status,
            subcategory=self.subcategory,
            amount=Decimal("1000.00"),
        )

        with self.assertRaises(ProtectedError):
            self.subcategory.delete()

    def test_category_with_subcategory_cannot_be_deleted(self):
        with self.assertRaises(ProtectedError):
            self.category.delete()

    def test_transaction_type_with_category_cannot_be_deleted(self):
        with self.assertRaises(ProtectedError):
            self.transaction_type.delete()


class CashFlowRecordFilterTest(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="filteruser",
            password="testpass123",
        )
        self.other_user = get_user_model().objects.create_user(
            username="otherfilteruser",
            password="testpass123",
        )
        self.status = Status.objects.create(name="Filter status")
        self.income_type = TransactionType.objects.create(name="Income filter type")
        self.expense_type = TransactionType.objects.create(name="Expense filter type")
        self.income_category = Category.objects.create(
            type=self.income_type,
            name="Income filter category",
        )
        self.expense_category = Category.objects.create(
            type=self.expense_type,
            name="Expense filter category",
        )
        self.income_subcategory = Subcategory.objects.create(
            category=self.income_category,
            name="Income filter subcategory",
        )
        self.expense_subcategory = Subcategory.objects.create(
            category=self.expense_category,
            name="Expense filter subcategory",
        )
        self.income_record = CashFlowRecord.objects.create(
            user=self.user,
            status=self.status,
            subcategory=self.income_subcategory,
            amount=Decimal("1000.00"),
            operation_date=date(2026, 1, 10),
        )
        self.expense_record = CashFlowRecord.objects.create(
            user=self.user,
            status=self.status,
            subcategory=self.expense_subcategory,
            amount=Decimal("2000.00"),
            operation_date=date(2026, 2, 10),
        )
        CashFlowRecord.objects.create(
            user=self.other_user,
            status=self.status,
            subcategory=self.income_subcategory,
            amount=Decimal("3000.00"),
            operation_date=date(2026, 3, 10),
        )
        self.client.force_login(self.user)

    def test_category_without_type_filters_records(self):
        response = self.client.get(
            reverse("cashflow:record_list"),
            {"category": str(self.income_category.id)},
        )

        self.assertEqual(response.context["total_records"], 1)
        self.assertEqual(
            list(response.context["records"].object_list),
            [self.income_record],
        )

    def test_subcategory_without_category_or_type_filters_records(self):
        response = self.client.get(
            reverse("cashflow:record_list"),
            {"subcategory": str(self.expense_subcategory.id)},
        )

        self.assertEqual(response.context["total_records"], 1)
        self.assertEqual(
            list(response.context["records"].object_list),
            [self.expense_record],
        )

    def test_incompatible_type_and_category_resets_category(self):
        response = self.client.get(
            reverse("cashflow:record_list"),
            {
                "type": str(self.income_type.id),
                "category": str(self.expense_category.id),
            },
        )

        self.assertEqual(response.context["filters"]["category"], "")
        self.assertEqual(response.context["filters"]["subcategory"], "")
        self.assertEqual(response.context["total_records"], 1)
        self.assertEqual(
            list(response.context["records"].object_list),
            [self.income_record],
        )

    def test_incompatible_category_and_subcategory_resets_subcategory(self):
        response = self.client.get(
            reverse("cashflow:record_list"),
            {
                "category": str(self.income_category.id),
                "subcategory": str(self.expense_subcategory.id),
            },
        )

        self.assertEqual(response.context["filters"]["subcategory"], "")
        self.assertEqual(response.context["total_records"], 1)
        self.assertEqual(
            list(response.context["records"].object_list),
            [self.income_record],
        )

    def test_invalid_date_range_does_not_apply_date_filters(self):
        response = self.client.get(
            reverse("cashflow:record_list"),
            {
                "date_from": "2026-02-15",
                "date_to": "2026-01-01",
            },
        )

        self.assertEqual(response.context["total_records"], 2)
        self.assertIn(
            "Дата начала не может быть позже даты окончания.",
            response.context["filter_errors"],
        )

    def test_record_export_uses_normalized_filtering(self):
        response = self.client.get(
            reverse("cashflow:record_export"),
            {
                "category": str(self.income_category.id),
                "subcategory": str(self.expense_subcategory.id),
            },
        )
        content = response.content.decode("utf-8-sig")

        self.assertIn("1000.00", content)
        self.assertNotIn("2000.00", content)
