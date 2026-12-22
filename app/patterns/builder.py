from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


FLOWER_PRICES = {
    "Троянда": Decimal("120.00"),
    "Тюльпан": Decimal("70.00"),
    "Півонія": Decimal("180.00"),
    "Хризантема": Decimal("80.00"),
    "Лілія": Decimal("150.00"),
}
GREENERY_PRICE = Decimal("80.00")
RIBBON_PRICE = Decimal("45.00")


@dataclass(frozen=True)
class BuiltBouquet:
    name: str
    description: str
    price: Decimal


class CustomBouquetBuilder:
    """Build an individual bouquet one choice at a time."""

    def __init__(self) -> None:
        self._flowers: dict[str, int] = {}
        self._greenery = False
        self._ribbon = False

    def set_flowers(self, flowers: dict[str, int] | list[str]) -> CustomBouquetBuilder:
        if isinstance(flowers, dict):
            counts = {name: int(count) for name, count in flowers.items()}
        else:
            counts: dict[str, int] = {}
            for name in flowers:
                counts[name] = counts.get(name, 0) + 1
        if not counts or any(name not in FLOWER_PRICES for name in counts):
            raise ValueError("Оберіть щонайменше один доступний вид квітів.")
        if any(count < 1 or count > 101 for count in counts.values()):
            raise ValueError("Кількість кожного виду квітів має бути від 1 до 101.")
        self._flowers = counts
        return self

    def add_greenery(self, enabled: bool = True) -> CustomBouquetBuilder:
        self._greenery = enabled
        return self

    def add_ribbon(self, enabled: bool = True) -> CustomBouquetBuilder:
        self._ribbon = enabled
        return self

    def build(self) -> BuiltBouquet:
        if not self._flowers:
            raise ValueError("Спочатку оберіть квіти для букета.")
        composition = [f"{name} — {count} шт." for name, count in self._flowers.items()]
        price = sum((FLOWER_PRICES[name] * count for name, count in self._flowers.items()), Decimal("0.00"))
        if self._greenery:
            composition.append("декоративна зелень")
            price += GREENERY_PRICE
        if self._ribbon:
            composition.append("подарункова стрічка")
            price += RIBBON_PRICE
        flower_names = ", ".join(self._flowers)
        return BuiltBouquet(
            name=f"Індивідуальний букет: {flower_names}",
            description="Склад букета: " + "; ".join(composition) + ".",
            price=price,
        )
