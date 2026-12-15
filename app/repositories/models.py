from sqlalchemy import select

from app.models.models import (
    Bouquet,
    ClientCard,
    Delivery,
    Event,
    Notification,
    Order,
    Packing,
    Role,
    Salon,
    User,
)
from app.repositories.crud import BaseRepository


class SalonRepository(BaseRepository[Salon]):
    model = Salon


class RoleRepository(BaseRepository[Role]):
    model = Role

    async def get_by_title(self, title: str) -> Role | None:
        statement = select(Role).where(Role.title == title)
        return await self.session.scalar(statement)


class ClientCardRepository(BaseRepository[ClientCard]):
    model = ClientCard


class UserRepository(BaseRepository[User]):
    model = User

    async def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(User.email == email)
        return await self.session.scalar(statement)


class NotificationRepository(BaseRepository[Notification]):
    model = Notification


class DeliveryRepository(BaseRepository[Delivery]):
    model = Delivery


class OrderRepository(BaseRepository[Order]):
    model = Order

    async def list_by_user(self, user_id: int) -> list[Order]:
        statement = select(Order).where(Order.user_id == user_id)
        result = await self.session.scalars(statement)
        return list(result.all())


class PackingRepository(BaseRepository[Packing]):
    model = Packing


class BouquetRepository(BaseRepository[Bouquet]):
    model = Bouquet


class EventRepository(BaseRepository[Event]):
    model = Event
