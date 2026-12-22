from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import List

from sqlalchemy import Boolean, Date, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class Salon(Base):
    __tablename__ = "salons"

    id: Mapped[int] = mapped_column(primary_key=True)
    address: Mapped[str] = mapped_column(String(255))
    phone_number: Mapped[str] = mapped_column(String(32))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    found_date: Mapped[date] = mapped_column(Date)

    users: Mapped[List[User]] = relationship(back_populates="salon")
    orders: Mapped[List[Order]] = relationship(back_populates="salon")


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100), unique=True)

    users: Mapped[List[User]] = relationship(back_populates="role")


class ClientCard(Base):
    __tablename__ = "client_cards"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)

    users: Mapped[List[User]] = relationship(back_populates="card")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))
    card_id: Mapped[int | None] = mapped_column(ForeignKey("client_cards.id"))
    salon_id: Mapped[int | None] = mapped_column(ForeignKey("salons.id"))
    name: Mapped[str] = mapped_column(String(100))
    surname: Mapped[str] = mapped_column(String(100))
    phone_number: Mapped[str] = mapped_column(String(32))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    bonuses: Mapped[int] = mapped_column(Integer, default=0)

    role: Mapped[Role] = relationship(back_populates="users")
    card: Mapped[ClientCard | None] = relationship(back_populates="users")
    salon: Mapped[Salon | None] = relationship(back_populates="users")
    notifications: Mapped[List[Notification]] = relationship(back_populates="user")
    orders: Mapped[List[Order]] = relationship(back_populates="user")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    date: Mapped[date] = mapped_column(Date)
    title: Mapped[str] = mapped_column(String(255))
    message: Mapped[str] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped[User] = relationship(back_populates="notifications")


class Delivery(Base):
    __tablename__ = "deliveries"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)

    orders: Mapped[List[Order]] = relationship(back_populates="delivery")


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    salon_id: Mapped[int] = mapped_column(ForeignKey("salons.id"), index=True)
    delivery_id: Mapped[int | None] = mapped_column(ForeignKey("deliveries.id"))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    status: Mapped[str] = mapped_column(String(50), default="Прийнято")

    user: Mapped[User] = relationship(back_populates="orders")
    salon: Mapped[Salon] = relationship(back_populates="orders")
    delivery: Mapped[Delivery | None] = relationship(back_populates="orders")
    bouquets: Mapped[List[BouquetOrder]] = relationship(back_populates="order")


class Packing(Base):
    __tablename__ = "packings"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)

    bouquet_orders: Mapped[List[BouquetOrder]] = relationship(back_populates="packing")
    bouquet_events: Mapped[List[BouquetEvent]] = relationship(back_populates="packing")


class Bouquet(Base):
    __tablename__ = "bouquets"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    image: Mapped[str | None] = mapped_column(String(500))
    description: Mapped[str | None] = mapped_column(Text)
    amount: Mapped[int] = mapped_column(Integer, default=0)
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    custom_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    orders: Mapped[List[BouquetOrder]] = relationship(back_populates="bouquet")
    events: Mapped[List[BouquetEvent]] = relationship(back_populates="bouquet")


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(150))
    description: Mapped[str | None] = mapped_column(Text)

    bouquets: Mapped[List[BouquetEvent]] = relationship(back_populates="event")


class BouquetOrder(Base):
    __tablename__ = "bouquet_orders"

    bouquet_id: Mapped[int] = mapped_column(ForeignKey("bouquets.id"), primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), primary_key=True)
    packing_id: Mapped[int | None] = mapped_column(ForeignKey("packings.id"))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    greeting_card_message: Mapped[str | None] = mapped_column(Text)

    bouquet: Mapped[Bouquet] = relationship(back_populates="orders")
    order: Mapped[Order] = relationship(back_populates="bouquets")
    packing: Mapped[Packing | None] = relationship(back_populates="bouquet_orders")


class BouquetEvent(Base):
    __tablename__ = "bouquet_events"

    bouquet_id: Mapped[int] = mapped_column(ForeignKey("bouquets.id"), primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"), primary_key=True)
    packing_id: Mapped[int] = mapped_column(ForeignKey("packings.id"), primary_key=True)

    bouquet: Mapped[Bouquet] = relationship(back_populates="events")
    event: Mapped[Event] = relationship(back_populates="bouquets")
    packing: Mapped[Packing] = relationship(back_populates="bouquet_events")
