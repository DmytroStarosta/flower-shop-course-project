from decimal import Decimal

from app.patterns.strategy import get_loyalty_strategy


CARD_BENEFITS: dict[str, dict[str, int | bool]] = {
    "standard": {"discount_percent": 0, "bonus_percent": 2, "free_delivery": False, "can_redeem": False},
    "gold": {"discount_percent": 10, "bonus_percent": 5, "free_delivery": True, "free_delivery_minimum": 10000, "can_redeem": False},
    "bonus": {"discount_percent": 0, "bonus_percent": 10, "free_delivery": False, "can_redeem": True},
    "social": {"discount_percent": 15, "bonus_percent": 3, "free_delivery": False, "can_redeem": False},
}

CARD_LABELS = {
    "standard": "Стандартна",
    "gold": "Gold",
    "bonus": "Бонусна",
    "social": "Соціальна",
}

CARD_DESCRIPTIONS = {
    "standard": "2% від суми замовлення повертається бонусами.",
    "gold": "10% знижки на букет, 5% бонусів і безкоштовна доставка для замовлень від 10000 грн.",
    "bonus": "10% кешбек бонусами; можна списати бонуси на суму до 50% замовлення.",
    "social": "Знижка 15% на замовлення та 3% бонусів.",
}


def card_key(title: str | None) -> str:
    return (title or "standard").strip().lower()


def card_benefits(title: str | None) -> dict[str, int | bool]:
    return CARD_BENEFITS.get(card_key(title), CARD_BENEFITS["standard"])


def card_label(title: str | None) -> str:
    key = card_key(title)
    return CARD_LABELS.get(key, title or "Стандартна")


def card_description(title: str | None) -> str:
    return CARD_DESCRIPTIONS.get(card_key(title), CARD_DESCRIPTIONS["standard"])


def apply_card_benefits(
    *, title: str | None, subtotal: Decimal, delivery_price: Decimal
) -> tuple[Decimal, Decimal, Decimal]:
    strategy = get_loyalty_strategy(title or "Standard")
    result = strategy.calculate(float(subtotal), float(delivery_price))
    return Decimal(str(result["total"])), Decimal(str(result["discount"])), Decimal(str(result["delivery_price"]))