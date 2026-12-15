from sqlalchemy import select

from app.models.models import BouquetEvent
from app.repositories.crud import BaseRepository


class BouquetEventRepository(BaseRepository[BouquetEvent]):
    model = BouquetEvent

    async def get_by_keys(
        self, bouquet_id: int, event_id: int, packing_id: int
    ) -> BouquetEvent | None:
        statement = select(BouquetEvent).where(
            BouquetEvent.bouquet_id == bouquet_id,
            BouquetEvent.event_id == event_id,
            BouquetEvent.packing_id == packing_id,
        )
        return await self.session.scalar(statement)
