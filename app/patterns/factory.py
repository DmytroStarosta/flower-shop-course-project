from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal

from app.models.models import Bouquet


@dataclass(frozen=True)
class BouquetBlueprint:
    name: str
    price: Decimal
    description: str
    image: str
    amount: int = 10


class EventBouquetFactory(ABC):
    """Factory Method base for ready-made bouquets for a specific event."""

    event_title: str

    @abstractmethod
    def blueprints(self) -> tuple[BouquetBlueprint, ...]:
        """Return bouquet specifications for the event."""

    def create_bouquets(self) -> list[Bouquet]:
        return [
            Bouquet(
                name=blueprint.name,
                price=blueprint.price,
                description=blueprint.description,
                image=blueprint.image,
                amount=blueprint.amount,
            )
            for blueprint in self.blueprints()
        ]


class WeddingBouquetFactory(EventBouquetFactory):
    event_title = "Весілля"

    def blueprints(self) -> tuple[BouquetBlueprint, ...]:
        return (
            BouquetBlueprint("Ніжність нареченої", Decimal("1850.00"), "Світла композиція для весільної церемонії.", "/static/images/wedding-soft.jpg"),
            BouquetBlueprint("Весільна класика", Decimal("2450.00"), "Елегантний букет із білих квітів та зелені.", "/static/images/wedding-classic.jpg"),
        )


class BirthdayBouquetFactory(EventBouquetFactory):
    event_title = "День народження"

    def blueprints(self) -> tuple[BouquetBlueprint, ...]:
        return (
            BouquetBlueprint("Яскравий комплімент", Decimal("1250.00"), "Барвиста композиція для святкового настрою.", "/static/images/birthday-bright.jpg"),
            BouquetBlueprint("Свято кольорів", Decimal("1650.00"), "Соковитий букет для особливого дня.", "/static/images/birthday-colors.jpg"),
        )


class ValentineBouquetFactory(EventBouquetFactory):
    event_title = "День Валентина"

    def blueprints(self) -> tuple[BouquetBlueprint, ...]:
        return (
            BouquetBlueprint("Червоне серце", Decimal("2100.00"), "Романтичний букет із червоних троянд.", "/static/images/valentine-heart.jpg"),
            BouquetBlueprint("Теплі почуття", Decimal("1750.00"), "Ніжна композиція для освідчення в почуттях.", "/static/images/valentine-warm.jpg"),
        )


class FuneralBouquetFactory(EventBouquetFactory):
    event_title = "Похорони"

    def blueprints(self) -> tuple[BouquetBlueprint, ...]:
        return (
            BouquetBlueprint("Світла пам’ять", Decimal("1400.00"), "Стримана композиція зі світлих квітів.", "/static/images/funeral-light.jpg"),
            BouquetBlueprint("Остання шана", Decimal("1900.00"), "Гідний букет для церемонії прощання.", "/static/images/funeral-honor.jpg"),
        )


def event_bouquet_factories() -> tuple[EventBouquetFactory, ...]:
    return (
        WeddingBouquetFactory(),
        BirthdayBouquetFactory(),
        ValentineBouquetFactory(),
        FuneralBouquetFactory(),
    )
