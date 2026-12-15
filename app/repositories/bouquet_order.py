from sqlalchemy import select

from app.models.models import BouquetOrder
from app.repositories.crud import BaseRepository


class BouquetOrderRepository(BaseRepository[BouquetOrder]):
    model = BouquetOrder

    async def get_by_keys(self, bouquet_id: int, order_id: int) -> BouquetOrder | None:
        statement = select(BouquetOrder).where(
            BouquetOrder.bouquet_id == bouquet_id,
            BouquetOrder.order_id == order_id,
        )
        return await self.session.scalar(statement)

    async def delete_by_keys(self, bouquet_id: int, order_id: int) -> bool:
        entity = await self.get_by_keys(bouquet_id, order_id)
        if entity is None:
            return False
        await self.session.delete(entity)
        await self.session.flush()
        return True
