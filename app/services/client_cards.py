from decimal import Decimal


CARD_BENEFITS: dict[str, dict[str, int | bool]] = {
    "standard": {"discount_percent": 0, "bonus_percent": 0, "free_delivery": False},
    "gold": {"discount_percent": 0, "bonus_percent": 0, "free_delivery": True},
    "bonus": {"discount_percent": 0, "bonus_percent": 5, "free_delivery": False},
    "social": {"discount_percent": 10, "bonus_percent": 0, "free_delivery": False},
}

CARD_LABELS = {
    "standard": "Стандартна",
    "gold": "Gold",
    "bonus": "Бонусна",
    "social": "Соціальна",
}

CARD_DESCRIPTIONS = {
    "standard": "Базові умови замовлення.",
    "gold": "Безкоштовна доставка замовлення.",
    "bonus": "5% від вартості замовлення нараховується бонусними балами.",
    "social": "Знижка 10% на замовлення.",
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
    benefits = card_benefits(title)
    effective_delivery = Decimal("0") if benefits["free_delivery"] else delivery_price
    eligible_total = subtotal + effective_delivery
    discount = eligible_total * Decimal(int(benefits["discount_percent"])) / Decimal("100")
    return eligible_total - discount, discount, effective_delivery
