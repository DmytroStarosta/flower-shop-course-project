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
from app.repositories.models import (
    BouquetRepository,
    ClientCardRepository,
    DeliveryRepository,
    EventRepository,
    NotificationRepository,
    OrderRepository,
    PackingRepository,
    RoleRepository,
    SalonRepository,
    UserRepository,
)
from app.services.crud import BaseService


class SalonService(BaseService[Salon, SalonRepository]):
    pass


class RoleService(BaseService[Role, RoleRepository]):
    pass


class ClientCardService(BaseService[ClientCard, ClientCardRepository]):
    pass


class UserService(BaseService[User, UserRepository]):
    async def get_by_email(self, email: str) -> User | None:
        return await self.repository.get_by_email(email)


class NotificationService(BaseService[Notification, NotificationRepository]):
    pass


class DeliveryService(BaseService[Delivery, DeliveryRepository]):
    pass


class OrderService(BaseService[Order, OrderRepository]):
    async def list_by_user(self, user_id: int) -> list[Order]:
        return await self.repository.list_by_user(user_id)


class PackingService(BaseService[Packing, PackingRepository]):
    pass


class BouquetService(BaseService[Bouquet, BouquetRepository]):
    pass


class EventService(BaseService[Event, EventRepository]):
    pass
