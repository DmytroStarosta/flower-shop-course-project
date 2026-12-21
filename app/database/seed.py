from __future__ import annotations

from datetime import date
from decimal import Decimal

from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import (
    Bouquet,
    BouquetEvent,
    ClientCard,
    Delivery,
    Event,
    Packing,
    Role,
    Salon,
    User,
)
from app.patterns.factory import event_bouquet_factories


password_hash = PasswordHash.recommended()


async def _get_or_create(session: AsyncSession, model: type, **filters):
    entity = await session.scalar(select(model).filter_by(**filters))
    if entity is None:
        entity = model(**filters)
        session.add(entity)
        await session.flush()
    return entity


async def seed_database(session: AsyncSession) -> None:
    """Insert initial data once, using natural keys to stay idempotent."""
    roles = {
        title: await _get_or_create(session, Role, title=title)
        for title in ("client", "admin")
    }

    cards = {
        title: await _get_or_create(session, ClientCard, title=title, description=description)
        for title, description in {
            "Standard": "Базова картка для кожного клієнта.",
            "Gold": "Знижки та привілеї для постійних клієнтів.",
            "Bonus": "Підвищене нарахування бонусних балів.",
            "Social": "Спеціальна соціальна знижка.",
        }.items()
    }

    events = {
        title: await _get_or_create(session, Event, title=title, description=description)
        for title, description in {
            "Весілля": "Букети для весільних церемоній.",
            "День народження": "Яскраві композиції для святкування.",
            "День Валентина": "Романтичні букети для закоханих.",
            "Похорони": "Стримані композиції для церемонії прощання.",
        }.items()
    }

    packings = {
        title: await _get_or_create(session, Packing, title=title, description=description, price=price)
        for title, description, price in (
            ("Крафт-папір", "Лаконічне екологічне пакування.", Decimal("80.00")),
            ("Подарункова коробка", "Святкова коробка зі стрічкою.", Decimal("250.00")),
            ("Преміум-пакування", "Ексклюзивне пакування для особливих подій.", Decimal("400.00")),
        )
    }

    for title, price in (
        ("Самовивіз", Decimal("0.00")),
        ("Доставка по місту", Decimal("150.00")),
        ("Термінова доставка", Decimal("300.00")),
    ):
        await _get_or_create(session, Delivery, title=title, price=price)

    for address, phone_number, email, found_date in (
        ("вул. Хрещатик, 12, Київ", "+380441111111", "kyiv@flowers.ua", date(2015, 3, 8)),
        ("вул. Дерибасівська, 21, Одеса", "+380482222222", "odesa@flowers.ua", date(2017, 6, 12)),
        ("просп. Свободи, 35, Львів", "+380322333333", "lviv@flowers.ua", date(2019, 9, 1)),
    ):
        await _get_or_create(
            session, Salon, address=address, phone_number=phone_number,
            email=email, found_date=found_date,
        )

    default_packing = next(iter(packings.values()))
    for factory in event_bouquet_factories():
        event = events[factory.event_title]
        for prepared_bouquet in factory.create_bouquets():
            bouquet = await _get_or_create(
                session, Bouquet, name=prepared_bouquet.name,
                price=prepared_bouquet.price, image=prepared_bouquet.image,
                description=prepared_bouquet.description, amount=prepared_bouquet.amount,
            )
            relation = await session.scalar(
                select(BouquetEvent).where(
                    BouquetEvent.bouquet_id == bouquet.id,
                    BouquetEvent.event_id == event.id,
                    BouquetEvent.packing_id == default_packing.id,
                )
            )
            if relation is None:
                session.add(BouquetEvent(
                    bouquet_id=bouquet.id,
                    event_id=event.id,
                    packing_id=default_packing.id,
                ))

    admin = await session.scalar(select(User).where(User.email == "admin@flowers.ua"))
    if admin is None:
        session.add(User(
            role_id=roles["admin"].id,
            card_id=cards["Gold"].id,
            name="Адміністратор",
            surname="Flower Shop",
            phone_number="+380500000000",
            email="admin@flowers.ua",
            password_hash=password_hash.hash("admin123"),
            bonuses=0,
        ))

    await session.commit()
