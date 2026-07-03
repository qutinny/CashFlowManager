from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.utils import timezone

from .models import (
    CashFlowRecord,
    Category,
    Status,
    Subcategory,
    TransactionType,
)


class RussianAuthenticationForm(AuthenticationForm):
    error_messages = {
        "invalid_login": "Пожалуйста, введите правильные логин и пароль.",
        "inactive": "Этот аккаунт неактивен.",
    }

    username = forms.CharField(
        label="Логин",
        error_messages={
            "required": "Введите логин.",
        },
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "autofocus": True,
            },
        ),
    )
    password = forms.CharField(
        label="Пароль",
        strip=False,
        error_messages={
            "required": "Введите пароль.",
        },
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )


class RussianUserCreationForm(UserCreationForm):
    error_messages = {
        "password_mismatch": "Пароли не совпадают.",
    }

    class Meta(UserCreationForm.Meta):
        labels = {
            "username": "Логин",
        }
        error_messages = {
            "username": {
                "required": "Введите логин.",
                "unique": "Пользователь с таким логином уже существует.",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["username"].label = "Логин"
        self.fields["password1"].label = "Пароль"
        self.fields["password2"].label = "Повторите пароль"
        self.fields["username"].error_messages["required"] = "Введите логин."
        self.fields["username"].error_messages["unique"] = (
            "Пользователь с таким логином уже существует."
        )
        self.fields["password1"].error_messages["required"] = "Введите пароль."
        self.fields["password2"].error_messages["required"] = "Повторите пароль."

        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})


class CashFlowRecordForm(forms.ModelForm):
    type = forms.ModelChoiceField(
        queryset=TransactionType.objects.order_by("name"),
        label="Тип",
        required=True,
        empty_label="Выберите тип",
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.none(),
        label="Категория",
        required=True,
        empty_label="Выберите категорию",
    )

    class Meta:
        model = CashFlowRecord
        fields = (
            "operation_date",
            "status",
            "type",
            "category",
            "subcategory",
            "amount",
            "comment",
        )
        labels = {
            "operation_date": "Дата",
            "status": "Статус",
            "subcategory": "Подкатегория",
            "amount": "Сумма",
            "comment": "Комментарий",
        }
        widgets = {
            "operation_date": forms.DateInput(
                attrs={
                    "type": "date",
                    "class": "form-control",
                },
                format="%Y-%m-%d",
            ),
            "status": forms.Select(
                attrs={
                    "class": "form-select",
                },
            ),
            "subcategory": forms.Select(
                attrs={
                    "class": "form-select",
                },
            ),
            "amount": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": "0.01",
                    "step": "0.01",
                    "placeholder": "1000.00",
                },
            ),
            "comment": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Необязательный комментарий",
                },
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["operation_date"].initial = timezone.localdate()
        self.fields["status"].queryset = Status.objects.order_by("name")
        self.fields["type"].widget.attrs.update({"class": "form-select"})
        self.fields["category"].widget.attrs.update({"class": "form-select"})

        self.fields["subcategory"].queryset = Subcategory.objects.none()

        if self.instance and not self.instance._state.adding:
            current_subcategory = self.instance.subcategory
            current_category = current_subcategory.category
            current_type = current_category.type

            self.fields["type"].initial = current_type
            self.fields["category"].initial = current_category
            self.fields["category"].queryset = Category.objects.filter(
                type=current_type,
            ).order_by("name")
            self.fields["subcategory"].queryset = Subcategory.objects.filter(
                category=current_category,
            ).order_by("name")

        if self.data:
            type_id = self.data.get("type")
            category_id = self.data.get("category")

            if type_id:
                self.fields["category"].queryset = Category.objects.filter(
                    type_id=type_id,
                ).order_by("name")

            if category_id:
                self.fields["subcategory"].queryset = Subcategory.objects.filter(
                    category_id=category_id,
                ).order_by("name")

    def clean(self):
        cleaned_data = super().clean()

        selected_type = cleaned_data.get("type")
        category = cleaned_data.get("category")
        subcategory = cleaned_data.get("subcategory")

        if selected_type and category and category.type_id != selected_type.id:
            self.add_error(
                "category",
                "Категория не относится к выбранному типу.",
            )

        if category and subcategory and subcategory.category_id != category.id:
            self.add_error(
                "subcategory",
                "Подкатегория не относится к выбранной категории.",
            )

        return cleaned_data


class StatusForm(forms.ModelForm):
    class Meta:
        model = Status
        fields = ("name",)
        labels = {
            "name": "Название",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
        }


class TransactionTypeForm(forms.ModelForm):
    class Meta:
        model = TransactionType
        fields = ("name",)
        labels = {
            "name": "Название",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("type", "name")
        labels = {
            "type": "Тип",
            "name": "Название",
        }
        widgets = {
            "type": forms.Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["type"].queryset = TransactionType.objects.order_by("name")


class SubcategoryForm(forms.ModelForm):
    type = forms.ModelChoiceField(
        queryset=TransactionType.objects.order_by("name"),
        label="Тип",
        required=True,
        empty_label="Выберите тип",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = Subcategory
        fields = ("type", "category", "name")
        labels = {
            "category": "Категория",
            "name": "Название",
        }
        widgets = {
            "category": forms.Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["category"].queryset = Category.objects.none()

        if self.instance and not self.instance._state.adding:
            current_category = self.instance.category
            current_type = current_category.type

            self.fields["type"].initial = current_type
            self.fields["category"].initial = current_category
            self.fields["category"].queryset = Category.objects.filter(
                type=current_type,
            ).order_by("name")

        if self.data:
            type_id = self.data.get("type")

            if type_id:
                self.fields["category"].queryset = Category.objects.filter(
                    type_id=type_id,
                ).order_by("name")

    def clean(self):
        cleaned_data = super().clean()

        selected_type = cleaned_data.get("type")
        category = cleaned_data.get("category")

        if selected_type and category and category.type_id != selected_type.id:
            self.add_error(
                "category",
                "Категория не относится к выбранному типу.",
            )

        return cleaned_data


class UserRoleForm(forms.Form):
    ROLE_USER = "user"
    ROLE_STAFF = "staff"

    ROLE_CHOICES = (
        (ROLE_USER, "Пользователь"),
        (ROLE_STAFF, "Администратор"),
    )

    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        label="Роль",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    is_active = forms.BooleanField(
        label="Активен",
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def __init__(self, *args, instance, current_user, **kwargs):
        super().__init__(*args, **kwargs)

        self.instance = instance
        self.current_user = current_user

        if not self.is_bound:
            self.fields["role"].initial = (
                self.ROLE_STAFF if instance.is_staff else self.ROLE_USER
            )
            self.fields["is_active"].initial = instance.is_active

    def clean(self):
        cleaned_data = super().clean()

        role = cleaned_data.get("role")
        is_active = cleaned_data.get("is_active")

        if self.current_user == self.instance:
            if role == self.ROLE_USER and (
                self.current_user.is_staff or self.current_user.is_superuser
            ):
                self.add_error(
                    "role",
                    "Нельзя снять роль администратора у самого себя.",
                )

            if not is_active:
                self.add_error(
                    "is_active",
                    "Нельзя деактивировать собственный аккаунт.",
                )

        if self.instance.is_superuser and role == self.ROLE_USER:
            self.add_error(
                "role",
                "Нельзя изменить роль суперадминистратора в этом интерфейсе.",
            )

        return cleaned_data

    def save(self):
        role = self.cleaned_data["role"]

        if not self.instance.is_superuser:
            self.instance.is_staff = role == self.ROLE_STAFF

        self.instance.is_active = self.cleaned_data["is_active"]
        self.instance.save(update_fields=["is_staff", "is_active"])

        return self.instance
