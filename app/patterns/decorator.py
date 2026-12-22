from __future__ import annotations

from decimal import Decimal


class BouquetComponent:
    def __init__(self, name: str, description: str | None, price: Decimal) -> None:
        self.name = name
        self.description = description or name
        self.price = Decimal(price)

    def get_description(self) -> str:
        return self.description

    def get_price(self) -> Decimal:
        return self.price

    def get_delivery_price(self) -> Decimal:
        return Decimal("0.00")


class BouquetDecorator:
    def __init__(self, component: BouquetComponent) -> None:
        self.component = component

    def get_description(self) -> str:
        return self.component.get_description()

    def get_price(self) -> Decimal:
        return self.component.get_price()

    def get_delivery_price(self) -> Decimal:
        return self.component.get_delivery_price()


class GiftWrapDecorator(BouquetDecorator):
    def __init__(self, component: BouquetComponent, packing_title: str, price: Decimal) -> None:
        super().__init__(component)
        self.packing_title = packing_title
        self.price = Decimal(price)

    def get_description(self) -> str:
        return f"{self.component.get_description()} Пакування: {self.packing_title}."

    def get_price(self) -> Decimal:
        return self.component.get_price() + self.price


class GreetingCardDecorator(BouquetDecorator):
    PRICE = Decimal("80.00")

    def __init__(self, component: BouquetComponent, message: str) -> None:
        super().__init__(component)
        self.message = message.strip()

    def get_description(self) -> str:
        return f'{self.component.get_description()} Вітальна листівка: «{self.message}».'

    def get_price(self) -> Decimal:
        return self.component.get_price() + self.PRICE


class DeliveryDecorator(BouquetDecorator):
    def __init__(self, component: BouquetComponent, delivery_title: str, price: Decimal) -> None:
        super().__init__(component)
        self.delivery_title = delivery_title
        self.price = Decimal(price)

    def get_description(self) -> str:
        return f"{self.component.get_description()} Отримання: {self.delivery_title}."

    def get_delivery_price(self) -> Decimal:
        return self.component.get_delivery_price() + self.price
