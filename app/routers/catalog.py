from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.models import Bouquet, BouquetEvent, ClientCard, Delivery, Event, Packing, Salon, User
from app.patterns.factory import event_bouquet_factories
from app.services.bouquet_images import bouquet_image_url


router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))


@router.get("/bouquets/{bouquet_id}", response_class=HTMLResponse)
async def bouquet_page(
    request: Request,
    bouquet_id: int,
    session: AsyncSession = Depends(get_session),
) -> HTMLResponse:
    bouquet = await session.get(Bouquet, bouquet_id)
    if bouquet is None or (bouquet.is_custom and bouquet.custom_owner_id != request.session.get("user_id")):
        raise HTTPException(status_code=404, detail="Букет не знайдено")

    packings = list(await session.scalars(select(Packing).order_by(Packing.price, Packing.id)))
    deliveries = list(await session.scalars(select(Delivery).order_by(Delivery.price, Delivery.id)))
    salons = list(await session.scalars(select(Salon).order_by(Salon.id)))
    user_id = request.session.get("user_id")
    user = await session.get(User, user_id) if user_id else None
    card = await session.get(ClientCard, user.card_id) if user and user.card_id else None
    card_title = card.title if card else "Standard"
    benefits = {
        "discount_percent": 10 if card_title.casefold() == "gold" else 15 if card_title.casefold() == "social" else 0,
        "free_delivery": card_title.casefold() == "gold",
    }
    return templates.TemplateResponse(
        request=request,
        name="bouquet_detail.html",
        context={
            "bouquet": bouquet,
            "bouquet_image": bouquet_image_url(bouquet.image),
            "packings": packings,
            "deliveries": deliveries,
            "salons": salons,
            "card_name": card_title,
            "card_benefits": benefits,
        },
    )


@router.get("/", response_class=HTMLResponse)
async def catalog_page(
    request: Request,
    event_id: str | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
) -> HTMLResponse:
    selected_event_id: int | None = None
    if event_id:
        try:
            selected_event_id = int(event_id)
        except ValueError as error:
            raise HTTPException(status_code=422, detail="Некоректний ідентифікатор події") from error

    bouquet_query = select(Bouquet).where(Bouquet.is_custom.is_(False)).order_by(Bouquet.id)
    if selected_event_id is not None:
        bouquet_query = (
            bouquet_query.join(BouquetEvent, BouquetEvent.bouquet_id == Bouquet.id)
            .where(BouquetEvent.event_id == selected_event_id)
        )

    bouquet_result = await session.scalars(bouquet_query)
    bouquets = list(bouquet_result.unique().all())
    events = list(await session.scalars(select(Event).order_by(Event.id)))
    factory_offers = [
        {"event_title": factory.event_title, "bouquets": factory.create_bouquets()}
        for factory in event_bouquet_factories()
    ]
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "bouquets": bouquets,
            "bouquet_images": {bouquet.id: bouquet_image_url(bouquet.image) for bouquet in bouquets},
            "events": events,
            "selected_event_id": selected_event_id,
            "factory_offers": factory_offers,
        },
    )


@router.get("/salons", response_class=HTMLResponse)
async def salons_page(
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> HTMLResponse:
    salons = list(await session.scalars(select(Salon).order_by(Salon.id)))
    return templates.TemplateResponse(
        request=request,
        name="salons.html",
        context={"salons": salons},
    )
