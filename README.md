# Flower Shop API

Базовий каркас FastAPI + SQLAlchemy для мережі квіткових салонів.

## Запуск

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

За замовчуванням використовується SQLite-файл `flower_shop.db`. Щоб під'єднати PostgreSQL, створіть у корені проєкту файл `.env` (він не потрапляє в Git) і додайте:

```text
DATABASE_URL=postgresql+asyncpg://postgres:your_password@localhost:5432/flower_shop
```

Замініть `your_password` на пароль користувача PostgreSQL і переконайтеся, що сервер запущений, а база `flower_shop` створена. Застосунок завантажує `.env` під час старту. Таблиці створюються автоматично; для production надалі варто додати Alembic-міграції замість `create_all`.

## Структура

- `app/database` — engine, session factory та dependency `get_session`.
- `app/models` — SQLAlchemy-моделі предметної області.
- `app/main.py` — FastAPI application і health endpoint.

Моделі не містять бізнес-логіки, тому їх можна безпечно використовувати як основу для шарів repository, service та controller.
