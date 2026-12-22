from abc import ABC, abstractmethod
from math import floor


class ILoyaltyStrategy(ABC):
    @abstractmethod
    def calculate(
        self,
        bouquet_price: float,
        delivery_price: float,
        available_bonuses: int = 0,
        use_bonuses: bool = False,
    ) -> dict:
        """Return the complete loyalty and checkout calculation."""


class StandardCardStrategy(ILoyaltyStrategy):
    def calculate(self, bouquet_price: float, delivery_price: float, available_bonuses: int = 0, use_bonuses: bool = False) -> dict:
        subtotal = max(0.0, bouquet_price) + max(0.0, delivery_price)
        earned = floor(subtotal * 0.02)
        return _result(subtotal, subtotal, 0.0, 0, earned, False, max(0.0, delivery_price))


class GoldCardStrategy(ILoyaltyStrategy):
    def calculate(self, bouquet_price: float, delivery_price: float, available_bonuses: int = 0, use_bonuses: bool = False) -> dict:
        bouquet = max(0.0, bouquet_price)
        order_before_benefits = bouquet + max(0.0, delivery_price)
        free_delivery = order_before_benefits >= 10_000
        delivery = 0.0 if free_delivery else max(0.0, delivery_price)
        discount = bouquet * 0.10
        total = bouquet + delivery - discount
        earned = floor(total * 0.05)
        return _result(order_before_benefits, total, discount, 0, earned, free_delivery, delivery)


class BonusCardStrategy(ILoyaltyStrategy):
    def calculate(self, bouquet_price: float, delivery_price: float, available_bonuses: int = 0, use_bonuses: bool = False) -> dict:
        subtotal = max(0.0, bouquet_price) + max(0.0, delivery_price)
        spent = min(max(0, available_bonuses), floor(subtotal * 0.50)) if use_bonuses else 0
        total = max(0.0, subtotal - spent)
        earned = floor(total * 0.10)
        return _result(subtotal, total, 0.0, spent, earned, False, max(0.0, delivery_price))


class SocialCardStrategy(ILoyaltyStrategy):
    def calculate(self, bouquet_price: float, delivery_price: float, available_bonuses: int = 0, use_bonuses: bool = False) -> dict:
        subtotal = max(0.0, bouquet_price) + max(0.0, delivery_price)
        discount = subtotal * 0.15
        total = subtotal - discount
        earned = floor(total * 0.03)
        return _result(subtotal, total, discount, 0, earned, False, max(0.0, delivery_price))


def _result(
    subtotal: float,
    total: float,
    discount: float,
    spent_bonuses: int,
    earned_bonuses: int,
    free_delivery: bool,
    delivery_price: float,
) -> dict:
    return {
        "subtotal": round(subtotal, 2),
        "total": round(max(0.0, total), 2),
        "discount": round(discount, 2),
        "delivery_price": delivery_price,
        "spent_bonuses": spent_bonuses,
        "earned_bonuses": earned_bonuses,
        "free_delivery": free_delivery,
    }


def get_loyalty_strategy(card_title: str) -> ILoyaltyStrategy:
    normalized = card_title.strip().casefold()
    strategies = {
        "standard": StandardCardStrategy,
        "gold": GoldCardStrategy,
        "bonus": BonusCardStrategy,
        "social": SocialCardStrategy,
    }
    return strategies.get(normalized, StandardCardStrategy)()
