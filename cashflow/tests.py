import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.test import TestCase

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
