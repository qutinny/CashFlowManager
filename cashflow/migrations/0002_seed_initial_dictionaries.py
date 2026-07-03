from django.db import migrations


def seed_initial_dictionaries(apps, schema_editor):
    Status = apps.get_model("cashflow", "Status")
    TransactionType = apps.get_model("cashflow", "TransactionType")
    Category = apps.get_model("cashflow", "Category")
    Subcategory = apps.get_model("cashflow", "Subcategory")

    for status_name in ["Бизнес", "Личное", "Налог"]:
        Status.objects.get_or_create(name=status_name)

    replenishment_type, _ = TransactionType.objects.get_or_create(name="Пополнение")
    withdrawal_type, _ = TransactionType.objects.get_or_create(name="Списание")

    infrastructure_category, _ = Category.objects.get_or_create(
        type=withdrawal_type,
        name="Инфраструктура",
    )
    marketing_category, _ = Category.objects.get_or_create(
        type=withdrawal_type,
        name="Маркетинг",
    )

    for subcategory_name in ["VPS", "Proxy"]:
        Subcategory.objects.get_or_create(
            category=infrastructure_category,
            name=subcategory_name,
        )

    for subcategory_name in ["Farpost", "Avito"]:
        Subcategory.objects.get_or_create(
            category=marketing_category,
            name=subcategory_name,
        )


class Migration(migrations.Migration):
    dependencies = [
        ("cashflow", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(
            seed_initial_dictionaries,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
