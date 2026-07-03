import uuid
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from .forms import CashFlowRecordForm, RussianAuthenticationForm, RussianUserCreationForm
from .models import (
    CashFlowRecord,
    Category,
    Status,
    Subcategory,
    TransactionType,
)


class CashFlowTestDataMixin:
    def create_dictionary_set(self, prefix="Test"):
        status = Status.objects.create(name=f"{prefix} status")
        transaction_type = TransactionType.objects.create(name=f"{prefix} type")
        category = Category.objects.create(
            type=transaction_type,
            name=f"{prefix} category",
        )
        subcategory = Subcategory.objects.create(
            category=category,
            name=f"{prefix} subcategory",
        )

        return status, transaction_type, category, subcategory

    def create_record(self, user, status, subcategory, amount="1000.00"):
        return CashFlowRecord.objects.create(
            user=user,
            status=status,
            subcategory=subcategory,
            amount=Decimal(amount),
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


class CashFlowRecordAccessTest(CashFlowTestDataMixin, TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="recorduser",
            password="testpass123",
        )
        self.other_user = get_user_model().objects.create_user(
            username="otherrecorduser",
            password="testpass123",
        )
        self.staff = get_user_model().objects.create_user(
            username="recordstaff",
            password="testpass123",
            is_staff=True,
        )
        self.status, _, _, self.subcategory = self.create_dictionary_set(
            "Record access",
        )
        self.user_record = self.create_record(
            self.user,
            self.status,
            self.subcategory,
            amount="100.00",
        )
        self.other_record = self.create_record(
            self.other_user,
            self.status,
            self.subcategory,
            amount="200.00",
        )
        self.staff_record = self.create_record(
            self.staff,
            self.status,
            self.subcategory,
            amount="300.00",
        )

    def test_staff_record_list_shows_only_own_records(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse("cashflow:record_list"))

        self.assertEqual(response.context["total_records"], 1)
        self.assertEqual(
            list(response.context["records"].object_list),
            [self.staff_record],
        )

    def test_record_detail_does_not_allow_other_user_record(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("cashflow:record_detail", args=[self.other_record.id]),
        )

        self.assertEqual(response.status_code, 404)

    def test_record_edit_does_not_allow_other_user_record(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("cashflow:record_edit", args=[self.other_record.id]),
        )

        self.assertEqual(response.status_code, 404)

    def test_record_delete_does_not_allow_other_user_record(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse("cashflow:record_delete", args=[self.other_record.id]),
        )

        self.assertEqual(response.status_code, 404)

    def test_record_export_includes_only_current_user_records(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("cashflow:record_export"))
        content = response.content.decode("utf-8-sig")

        self.assertIn("100.00", content)
        self.assertNotIn("200.00", content)
        self.assertNotIn("300.00", content)


class StaffOnlyAccessTest(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="regularaccess",
            password="testpass123",
        )
        self.staff = get_user_model().objects.create_user(
            username="staffaccess",
            password="testpass123",
            is_staff=True,
        )

    def test_regular_user_cannot_open_dictionary_list(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("cashflow:dictionary_list"))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("cashflow:login"), response["Location"])

    def test_staff_can_open_dictionary_list(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse("cashflow:dictionary_list"))

        self.assertEqual(response.status_code, 200)

    def test_regular_user_cannot_open_user_list(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("cashflow:user_list"))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("cashflow:login"), response["Location"])

    def test_staff_can_open_user_list(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse("cashflow:user_list"))

        self.assertEqual(response.status_code, 200)


class DictionaryManagementTest(CashFlowTestDataMixin, TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user(
            username="dictstaff",
            password="testpass123",
            is_staff=True,
        )
        self.user = get_user_model().objects.create_user(
            username="dictuser",
            password="testpass123",
        )
        self.client.force_login(self.staff)
        self.status, self.transaction_type, self.category, self.subcategory = (
            self.create_dictionary_set("Dictionary")
        )

    def test_status_create_edit_delete(self):
        response = self.client.post(
            reverse("cashflow:status_create"),
            {"name": "New status"},
        )
        status = Status.objects.get(name="New status")

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=statuses",
        )

        response = self.client.post(
            reverse("cashflow:status_edit", args=[status.id]),
            {"name": "Updated status"},
        )
        status.refresh_from_db()

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=statuses",
        )
        self.assertEqual(status.name, "Updated status")

        response = self.client.post(reverse("cashflow:status_delete", args=[status.id]))

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=statuses",
        )
        self.assertFalse(Status.objects.filter(id=status.id).exists())

    def test_used_status_cannot_be_deleted_from_ui(self):
        self.create_record(self.user, self.status, self.subcategory)

        response = self.client.post(
            reverse("cashflow:status_delete", args=[self.status.id]),
        )

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=statuses",
        )
        self.assertTrue(Status.objects.filter(id=self.status.id).exists())

    def test_type_create_edit_delete(self):
        response = self.client.post(
            reverse("cashflow:type_create"),
            {"name": "New type"},
        )
        transaction_type = TransactionType.objects.get(name="New type")

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=types",
        )

        response = self.client.post(
            reverse("cashflow:type_edit", args=[transaction_type.id]),
            {"name": "Updated type"},
        )
        transaction_type.refresh_from_db()

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=types",
        )
        self.assertEqual(transaction_type.name, "Updated type")

        response = self.client.post(
            reverse("cashflow:type_delete", args=[transaction_type.id]),
        )

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=types",
        )
        self.assertFalse(TransactionType.objects.filter(id=transaction_type.id).exists())

    def test_type_with_category_cannot_be_deleted_from_ui(self):
        response = self.client.post(
            reverse("cashflow:type_delete", args=[self.transaction_type.id]),
        )

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=types",
        )
        self.assertTrue(TransactionType.objects.filter(id=self.transaction_type.id).exists())

    def test_category_create_edit_delete(self):
        empty_type = TransactionType.objects.create(name="Empty category type")
        response = self.client.post(
            reverse("cashflow:category_create"),
            {
                "type": str(empty_type.id),
                "name": "New category",
            },
        )
        category = Category.objects.get(name="New category")

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=categories",
        )

        response = self.client.post(
            reverse("cashflow:category_edit", args=[category.id]),
            {
                "type": str(empty_type.id),
                "name": "Updated category",
            },
        )
        category.refresh_from_db()

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=categories",
        )
        self.assertEqual(category.name, "Updated category")

        response = self.client.post(
            reverse("cashflow:category_delete", args=[category.id]),
        )

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=categories",
        )
        self.assertFalse(Category.objects.filter(id=category.id).exists())

    def test_category_with_subcategory_cannot_be_deleted_from_ui(self):
        response = self.client.post(
            reverse("cashflow:category_delete", args=[self.category.id]),
        )

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=categories",
        )
        self.assertTrue(Category.objects.filter(id=self.category.id).exists())

    def test_subcategory_create_edit_delete(self):
        response = self.client.post(
            reverse("cashflow:subcategory_create"),
            {
                "type": str(self.transaction_type.id),
                "category": str(self.category.id),
                "name": "New subcategory",
            },
        )
        subcategory = Subcategory.objects.get(name="New subcategory")

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=subcategories",
        )

        response = self.client.post(
            reverse("cashflow:subcategory_edit", args=[subcategory.id]),
            {
                "type": str(self.transaction_type.id),
                "category": str(self.category.id),
                "name": "Updated subcategory",
            },
        )
        subcategory.refresh_from_db()

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=subcategories",
        )
        self.assertEqual(subcategory.name, "Updated subcategory")

        response = self.client.post(
            reverse("cashflow:subcategory_delete", args=[subcategory.id]),
        )

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=subcategories",
        )
        self.assertFalse(Subcategory.objects.filter(id=subcategory.id).exists())

    def test_used_subcategory_cannot_be_deleted_from_ui(self):
        self.create_record(self.user, self.status, self.subcategory)

        response = self.client.post(
            reverse("cashflow:subcategory_delete", args=[self.subcategory.id]),
        )

        self.assertRedirects(
            response,
            f"{reverse('cashflow:dictionary_list')}?tab=subcategories",
        )
        self.assertTrue(Subcategory.objects.filter(id=self.subcategory.id).exists())


class UserManagementTest(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user(
            username="userstaff",
            password="testpass123",
            is_staff=True,
        )
        self.superuser = get_user_model().objects.create_user(
            username="usersuper",
            password="testpass123",
            is_staff=True,
            is_superuser=True,
        )
        self.regular_user = get_user_model().objects.create_user(
            username="manageduser",
            password="testpass123",
        )

    def test_staff_can_promote_regular_user(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("cashflow:user_edit", args=[self.regular_user.id]),
            {
                "role": "staff",
                "is_active": "on",
            },
        )
        self.regular_user.refresh_from_db()

        self.assertRedirects(
            response,
            reverse("cashflow:user_detail", args=[self.regular_user.id]),
        )
        self.assertTrue(self.regular_user.is_staff)
        self.assertTrue(self.regular_user.is_active)

    def test_staff_can_demote_staff_user(self):
        managed_staff = get_user_model().objects.create_user(
            username="managedstaff",
            password="testpass123",
            is_staff=True,
        )
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("cashflow:user_edit", args=[managed_staff.id]),
            {
                "role": "user",
                "is_active": "on",
            },
        )
        managed_staff.refresh_from_db()

        self.assertRedirects(
            response,
            reverse("cashflow:user_detail", args=[managed_staff.id]),
        )
        self.assertFalse(managed_staff.is_staff)

    def test_staff_cannot_edit_superuser(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            reverse("cashflow:user_edit", args=[self.superuser.id]),
        )

        self.assertRedirects(response, reverse("cashflow:user_list"))

    def test_superuser_flag_is_not_changed_by_form(self):
        self.client.force_login(self.superuser)

        response = self.client.post(
            reverse("cashflow:user_edit", args=[self.superuser.id]),
            {
                "role": "staff",
                "is_active": "on",
            },
        )
        self.superuser.refresh_from_db()

        self.assertRedirects(
            response,
            reverse("cashflow:user_detail", args=[self.superuser.id]),
        )
        self.assertTrue(self.superuser.is_superuser)
        self.assertTrue(self.superuser.is_staff)

    def test_user_cannot_demote_self(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("cashflow:user_edit", args=[self.staff.id]),
            {
                "role": "user",
                "is_active": "on",
            },
        )
        self.staff.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            "role",
            "Нельзя снять роль администратора у самого себя.",
        )
        self.assertTrue(self.staff.is_staff)

    def test_user_cannot_deactivate_self(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("cashflow:user_edit", args=[self.staff.id]),
            {
                "role": "staff",
            },
        )
        self.staff.refresh_from_db()

        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            "is_active",
            "Нельзя деактивировать собственный аккаунт.",
        )
        self.assertTrue(self.staff.is_active)


class AuthFormLocalizationTest(TestCase):
    def test_registration_required_errors_are_russian(self):
        form = RussianUserCreationForm({})

        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["username"], ["Введите логин."])
        self.assertEqual(form.errors["password1"], ["Введите пароль."])
        self.assertEqual(form.errors["password2"], ["Повторите пароль."])

    def test_registration_unique_error_is_russian(self):
        get_user_model().objects.create_user(
            username="existing",
            password="testpass123",
        )
        form = RussianUserCreationForm(
            {
                "username": "existing",
                "password1": "StrongPass123",
                "password2": "StrongPass123",
            },
        )

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["username"],
            ["Пользователь с таким логином уже существует."],
        )

    def test_registration_password_mismatch_error_is_russian(self):
        form = RussianUserCreationForm(
            {
                "username": "newuser",
                "password1": "StrongPass123",
                "password2": "StrongPass124",
            },
        )

        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["password2"], ["Пароли не совпадают."])

    def test_login_required_errors_are_russian(self):
        form = RussianAuthenticationForm(None, data={})

        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["username"], ["Введите логин."])
        self.assertEqual(form.errors["password"], ["Введите пароль."])

    def test_login_invalid_credentials_error_is_russian(self):
        form = RussianAuthenticationForm(
            None,
            data={
                "username": "missing",
                "password": "wrongpass",
            },
        )

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.non_field_errors(),
            ["Пожалуйста, введите правильные логин и пароль."],
        )


class AjaxOptionsTest(CashFlowTestDataMixin, TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="ajaxuser",
            password="testpass123",
        )
        self.client.force_login(self.user)
        self.status, self.type_a, self.category_a, self.subcategory_a = (
            self.create_dictionary_set("Ajax A")
        )
        _, self.type_b, self.category_b, self.subcategory_b = self.create_dictionary_set(
            "Ajax B",
        )

    def test_category_options_filter_by_type(self):
        response = self.client.get(
            reverse("cashflow:category_options"),
            {"type_id": str(self.type_a.id)},
        )
        items = response.json()["items"]

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], str(self.category_a.id))
        self.assertEqual(items[0]["type_id"], str(self.type_a.id))

    def test_category_options_returns_all_without_type(self):
        response = self.client.get(reverse("cashflow:category_options"))
        item_ids = {item["id"] for item in response.json()["items"]}

        self.assertIn(str(self.category_a.id), item_ids)
        self.assertIn(str(self.category_b.id), item_ids)

    def test_category_options_handles_invalid_type(self):
        response = self.client.get(
            reverse("cashflow:category_options"),
            {"type_id": "not-a-uuid"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["items"], [])

    def test_subcategory_options_filter_by_category(self):
        response = self.client.get(
            reverse("cashflow:subcategory_options"),
            {"category_id": str(self.category_a.id)},
        )
        items = response.json()["items"]

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], str(self.subcategory_a.id))
        self.assertEqual(items[0]["category_id"], str(self.category_a.id))
        self.assertEqual(items[0]["type_id"], str(self.type_a.id))

    def test_subcategory_options_filter_by_type(self):
        response = self.client.get(
            reverse("cashflow:subcategory_options"),
            {"type_id": str(self.type_b.id)},
        )
        items = response.json()["items"]

        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["id"], str(self.subcategory_b.id))
        self.assertEqual(items[0]["type_id"], str(self.type_b.id))

    def test_subcategory_options_handles_invalid_category(self):
        response = self.client.get(
            reverse("cashflow:subcategory_options"),
            {"category_id": "not-a-uuid"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["items"], [])


class CashFlowRecordFormTest(CashFlowTestDataMixin, TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="formuser",
            password="testpass123",
        )
        self.client.force_login(self.user)
        self.status, self.type_a, self.category_a, self.subcategory_a = (
            self.create_dictionary_set("Form A")
        )
        _, self.type_b, self.category_b, self.subcategory_b = self.create_dictionary_set(
            "Form B",
        )

    def test_form_rejects_category_from_another_type(self):
        form = CashFlowRecordForm(
            {
                "operation_date": "2026-01-01",
                "status": str(self.status.id),
                "type": str(self.type_a.id),
                "category": str(self.category_b.id),
                "subcategory": str(self.subcategory_b.id),
                "amount": "100.00",
                "comment": "",
            },
        )

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["category"],
            ["Выберите корректный вариант. Вашего варианта нет среди допустимых значений."],
        )

    def test_form_rejects_subcategory_from_another_category(self):
        form = CashFlowRecordForm(
            {
                "operation_date": "2026-01-01",
                "status": str(self.status.id),
                "type": str(self.type_a.id),
                "category": str(self.category_a.id),
                "subcategory": str(self.subcategory_b.id),
                "amount": "100.00",
                "comment": "",
            },
        )

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["subcategory"],
            ["Выберите корректный вариант. Вашего варианта нет среди допустимых значений."],
        )

    def test_record_create_assigns_current_user(self):
        response = self.client.post(
            reverse("cashflow:record_create"),
            {
                "operation_date": "2026-01-01",
                "status": str(self.status.id),
                "type": str(self.type_a.id),
                "category": str(self.category_a.id),
                "subcategory": str(self.subcategory_a.id),
                "amount": "100.00",
                "comment": "",
            },
        )
        record = CashFlowRecord.objects.get(amount=Decimal("100.00"))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(record.user, self.user)
