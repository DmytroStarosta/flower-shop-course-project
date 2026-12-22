from collections.abc import AsyncIterator
import os

from dotenv import load_dotenv
from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase


load_dotenv()


class Base(DeclarativeBase):
    """Base class for all database models."""


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./flower_shop.db")

engine = create_async_engine(
    DATABASE_URL,
    echo=os.getenv("SQLALCHEMY_ECHO", "false").lower() == "true",
)
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with async_session_factory() as session:
        yield session


async def init_db() -> None:
    # Importing models registers every table in Base.metadata before create_all.
    from app.models import models  # noqa: F401

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
        await connection.run_sync(_add_auth_columns)


def _add_auth_columns(connection: Connection) -> None:
    """Keep existing development databases compatible with the auth model."""
    inspector = inspect(connection)
    if "users" not in inspector.get_table_names():
        return
    if "bouquets" in inspector.get_table_names():
        bouquet_columns = {column["name"] for column in inspector.get_columns("bouquets")}
        if "is_custom" not in bouquet_columns:
            connection.execute(text("ALTER TABLE bouquets ADD COLUMN is_custom BOOLEAN NOT NULL DEFAULT FALSE"))
        if "custom_owner_id" not in bouquet_columns:
            connection.execute(text("ALTER TABLE bouquets ADD COLUMN custom_owner_id INTEGER"))
    if "notifications" in inspector.get_table_names():
        notification_columns = {column["name"] for column in inspector.get_columns("notifications")}
        if "is_read" not in notification_columns:
            connection.execute(text("ALTER TABLE notifications ADD COLUMN is_read BOOLEAN NOT NULL DEFAULT FALSE"))
    user_columns = {column["name"] for column in inspector.get_columns("users")}
    if "password_hash" not in user_columns:
        connection.execute(text("ALTER TABLE users ADD COLUMN password_hash VARCHAR(255)"))

    table_columns = {
        "packings": {column["name"] for column in inspector.get_columns("packings")},
        "deliveries": {column["name"] for column in inspector.get_columns("deliveries")},
    }
    if "price" not in table_columns["packings"]:
        connection.execute(text("ALTER TABLE packings ADD COLUMN price NUMERIC(10, 2) NOT NULL DEFAULT 0"))
    if "price" not in table_columns["deliveries"]:
        connection.execute(text("ALTER TABLE deliveries ADD COLUMN price NUMERIC(10, 2) NOT NULL DEFAULT 0"))

    if "bouquet_orders" in inspector.get_table_names():
        bouquet_order_columns = {column["name"] for column in inspector.get_columns("bouquet_orders")}
        if "quantity" not in bouquet_order_columns:
            connection.execute(text("ALTER TABLE bouquet_orders ADD COLUMN quantity INTEGER NOT NULL DEFAULT 1"))
        if "greeting_card_message" not in bouquet_order_columns:
            connection.execute(text("ALTER TABLE bouquet_orders ADD COLUMN greeting_card_message TEXT"))

    if "orders" in inspector.get_table_names():
        connection.execute(text("UPDATE orders SET status = 'Прийнято' WHERE status = 'created'"))
