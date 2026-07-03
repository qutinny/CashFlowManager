# CashFlow Manager

CashFlow Manager is a Django web application for tracking cash flow operations.
It provides a user-facing interface for creating, filtering, viewing, editing,
deleting, and exporting cash flow records, plus a lightweight staff interface
for managing dictionaries and users.

The application UI is localized in Russian.

## Features

- User registration and authentication.
- Personal cash flow records: each user sees and manages only their own records.
- Record list with dependent filters:
  - date range;
  - status;
  - transaction type;
  - category;
  - subcategory.
- CSV export with the same filtering rules as the list page.
- Record details, create, edit, and delete flows.
- User profile page.
- Staff-only dictionary management:
  - statuses;
  - transaction types;
  - categories;
  - subcategories.
- Staff-only user management:
  - view users;
  - change user role between user and staff;
  - activate/deactivate users.
- Standard Django admin remains available at `/admin/` as a technical fallback.

## Domain Model

The cash flow dictionary hierarchy is:

```text
TransactionType -> Category -> Subcategory -> CashFlowRecord
```

`CashFlowRecord` stores a direct link to `Subcategory`. Category and type are
derived through the subcategory relation.

Core models:

- `Status`
- `TransactionType`
- `Category`
- `Subcategory`
- `CashFlowRecord`

## User Roles

There is no separate administrator entity.

Administrators are regular Django users with:

- `is_staff=True`, or
- `is_superuser=True`.

Staff users use the same `/app/` records interface as regular users and still
see only their own cash flow records. Additional staff navigation is available
for dictionaries, users, and Django admin.

## Requirements

- Python 3.12+
- uv
- Django 6

Project dependencies are defined in `pyproject.toml`.

## Installation

Clone the repository:

```bash
git clone git@github.com:qutinny/CashFlowManager.git
cd CashFlowManager
```

Install dependencies:

```bash
uv sync
```

Apply migrations:

```bash
uv run python manage.py migrate
```

Create a superuser:

```bash
uv run python manage.py createsuperuser
```

Run the development server:

```bash
uv run python manage.py runserver
```

Open:

- Application UI: `http://127.0.0.1:8000/`
- Django admin: `http://127.0.0.1:8000/admin/`

## Tests

Run the test suite:

```bash
uv run python manage.py test
```

The current suite covers:

- initial dictionary seed data;
- model constraints and protected deletes;
- record filter normalization;
- export filtering;
- user record isolation;
- staff-only access rules;
- dictionary management flows;
- user management flows;
- authentication form localization;
- AJAX dependent options;
- record form validation.

## Project Structure

```text
CashFlowManager/
├── cashflow/
│   ├── migrations/
│   ├── static/
│   ├── templates/
│   ├── admin.py
│   ├── forms.py
│   ├── models.py
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── config/
│   ├── settings.py
│   └── urls.py
├── manage.py
├── pyproject.toml
├── uv.lock
├── README.md
└── README.ru.md
```

## Development Notes

- The project currently uses SQLite for local development.
- `LANGUAGE_CODE` is set to `ru-ru`.
- The default Django admin is intentionally kept as a fallback for operations
  that are not yet implemented in the custom UI.
- Dictionary deletes are protected: records and dependent dictionaries are
  checked before deletion, and `ProtectedError` is handled in the staff UI.

## Production Notes

Before deploying, review and externalize production settings:

- `SECRET_KEY`
- `DEBUG`
- `ALLOWED_HOSTS`
- database configuration
- static files configuration
- HTTPS/security settings

The current settings are suitable for local development only.
