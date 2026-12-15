from collections.abc import Callable
from typing import TypeVar

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.repositories.crud import BaseRepository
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
from app.services.auth_service import AuthService
from app.services.models import (
    BouquetService,
    ClientCardService,
    DeliveryService,
    EventService,
    NotificationService,
    OrderService,
    PackingService,
    RoleService,
    SalonService,
    UserService,
)


RepositoryT = TypeVar("RepositoryT", bound=BaseRepository)
ServiceT = TypeVar("ServiceT", bound=BaseService)


async def get_auth_service(
    session: AsyncSession = Depends(get_session),
) -> AuthService:
    return AuthService(session)


def repository_dependency(repository_type: type[RepositoryT]) -> Callable[..., RepositoryT]:
    async def dependency(
        session: AsyncSession = Depends(get_session),
    ) -> RepositoryT:
        return repository_type(session)

    return dependency


def service_dependency(
    service_type: type[ServiceT], repository_type: type[RepositoryT]
) -> Callable[..., ServiceT]:
    async def dependency(
        session: AsyncSession = Depends(get_session),
    ) -> ServiceT:
        return service_type(session, repository_type(session))

    return dependency


get_salon_repository = repository_dependency(SalonRepository)
get_role_repository = repository_dependency(RoleRepository)
get_client_card_repository = repository_dependency(ClientCardRepository)
get_user_repository = repository_dependency(UserRepository)
get_notification_repository = repository_dependency(NotificationRepository)
get_delivery_repository = repository_dependency(DeliveryRepository)
get_order_repository = repository_dependency(OrderRepository)
get_packing_repository = repository_dependency(PackingRepository)
get_bouquet_repository = repository_dependency(BouquetRepository)
get_event_repository = repository_dependency(EventRepository)

get_salon_service = service_dependency(SalonService, SalonRepository)
get_role_service = service_dependency(RoleService, RoleRepository)
get_client_card_service = service_dependency(ClientCardService, ClientCardRepository)
get_user_service = service_dependency(UserService, UserRepository)
get_notification_service = service_dependency(NotificationService, NotificationRepository)
get_delivery_service = service_dependency(DeliveryService, DeliveryRepository)
get_order_service = service_dependency(OrderService, OrderRepository)
get_packing_service = service_dependency(PackingService, PackingRepository)
get_bouquet_service = service_dependency(BouquetService, BouquetRepository)
get_event_service = service_dependency(EventService, EventRepository)
