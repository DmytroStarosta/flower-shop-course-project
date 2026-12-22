from app.models.models import ClientCard
from app.patterns.strategy import get_loyalty_strategy


def calculate_loyalty(
    card: ClientCard | None,
    bouquet_price: float,
    delivery_price: float,
    available_bonuses: int = 0,
    use_bonuses: bool = False,
) -> dict:
    return get_loyalty_strategy(card.title if card else "Standard").calculate(
        bouquet_price=bouquet_price,
        delivery_price=delivery_price,
        available_bonuses=available_bonuses,
        use_bonuses=use_bonuses,
    )
