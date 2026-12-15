from __future__ import annotations

from typing import Any, Generic, Protocol, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import Base
from app.repositories.crud import BaseRepository


ModelT = TypeVar("ModelT", bound=Base)


class RepositoryFactory(Protocol[ModelT]):
    def __call__(self, session: AsyncSession) -> BaseRepository[ModelT]: ...


RepositoryT = TypeVar("RepositoryT", bound=BaseRepository[Any])


class BaseService(Generic[ModelT, RepositoryT]):
    """Application layer: coordinates repository calls and transactions."""

    def __init__(self, session: AsyncSession, repository: RepositoryT) -> None:
        self.session = session
        self.repository = repository

    async def get(self, entity_id: int) -> ModelT | None:
        return await self.repository.get(entity_id)

    async def list(self, *, offset: int = 0, limit: int = 100) -> list[ModelT]:
        return await self.repository.list(offset=offset, limit=limit)

    async def create(self, **data: Any) -> ModelT:
        entity = await self.repository.create(**data)
        await self.session.commit()
        return entity

    async def update(self, entity: ModelT, **data: Any) -> ModelT:
        updated = await self.repository.update(entity, **data)
        await self.session.commit()
        return updated

    async def delete(self, entity_id: int) -> bool:
        deleted = await self.repository.delete(entity_id)
        if deleted:
            await self.session.commit()
        return deleted
