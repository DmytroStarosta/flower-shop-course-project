from abc import ABC, abstractmethod
from datetime import date
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Notification


class IObserver(ABC):
    @abstractmethod
    async def update(self, event: str, payload: dict[str, Any]) -> None:
        pass


class Subject:
    def __init__(self) -> None:
        self._observers: list[IObserver] = []

    def attach(self, observer: IObserver) -> None:
        self._observers.append(observer)

    async def notify(self, event: str, payload: dict[str, Any]) -> None:
        for observer in self._observers:
            await observer.update(event, payload)


class LoyaltyNotificationObserver(IObserver):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def update(self, event: str, payload: dict[str, Any]) -> None:
        if event == "gold_card_awarded":
            title = "Вітаємо з карткою Gold!"
            message = (
                "Ваші замовлення разом перевищили 5000 грн. Gold активовано: "
                "10% знижки на букет, 5% бонусів і безкоштовна доставка "
                "для замовлень від 10000 грн."
            )
        elif event == "client_card_changed":
            title = "Змінено клієнтську картку"
            message = f"Адміністратор призначив вам картку «{payload['card_title']}»."
        else:
            return
        self.session.add(Notification(
            user_id=int(payload["user_id"]),
            date=date.today(),
            title=title,
            message=message,
        ))
