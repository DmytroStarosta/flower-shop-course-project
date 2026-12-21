from pathlib import Path

from decimal import Decimal, ROUND_FLOOR

from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.models import Bouquet, BouquetEvent, BouquetOrder, ClientCard, Delivery, Event, Order, Packing, Salon, User
from app.patterns.factory import event_bouquet_factories
from app.services.bouquet_images import bouquet_image_url
from app.services.client_cards import apply_card_benefits, card_benefits


router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))


@router.get("/bouquets/{bouquet_id}", response_class=HTMLResponse)
async def bouquet_page(
    request: Request,
    bouquet_id: int,
    session: AsyncSession = Depends(get_session),
) -> HTMLResponse:
    bouquet = await session.get(Bouquet, bouquet_id)
    if bouquet is None:
        raise HTTPException(status_code=404, detail="Букет не знайдено")

    packings = list(await session.scalars(select(Packing).order_by(Packing.price, Packing.id)))
    deliveries = list(await session.scalars(select(Delivery).order_by(Delivery.price, Delivery.id)))
    salons = list(await session.scalars(select(Salon).order_by(Salon.id)))
    user_id = request.session.get("user_id")
    user = await session.get(User, user_id) if user_id else None
    card = await session.get(ClientCard, user.card_id) if user and user.card_id else None
    benefits = card_benefits(card.title if card else "Standard")
    return templates.TemplateResponse(
        request=request,
        name="bouquet_detail.html",
        context={
            "bouquet": bouquet,
            "bouquet_image": bouquet_image_url(bouquet.image),
            "packings": packings,
            "deliveries": deliveries,
            "salons": salons,
            "card_name": card.title if card else "Standard",
            "card_benefits": benefits,
        },
    )


@router.post("/bouquets/{bouquet_id}/order")
async def place_bouquet_order(
    request: Request,
    bouquet_id: int,
    quantity: int = Form(...),
    packing_id: int = Form(0),
    delivery_id: int = Form(0),
    salon_id: int = Form(0),
    session: AsyncSession = Depends(get_session),
) -> Response:
    user_id = request.session.get("user_id")
    if user_id is None:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    bouquet = await session.get(Bouquet, bouquet_id)
    salon = await session.get(Salon, salon_id) if salon_id else None
    packing = await session.get(Packing, packing_id) if packing_id else None
    delivery = await session.get(Delivery, delivery_id) if delivery_id else None
    if delivery is not None and salon is None:
        salon = await session.scalar(select(Salon).order_by(Salon.id).limit(1))
    if bouquet is None or salon is None or quantity < 1 or quantity > bouquet.amount:
        raise HTTPException(status_code=400, detail="Перевірте букет, салон і кількість")
    if (packing_id and packing is None) or (delivery_id and delivery is None):
        raise HTTPException(status_code=400, detail="Обрана опція недоступна")

    user = await session.get(User, user_id)
    if user is None:
        request.session.clear()
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    card = await session.get(ClientCard, user.card_id) if user.card_id else None
    card_title = card.title if card else "Standard"
    subtotal = (bouquet.price + (packing.price if packing else Decimal("0"))) * quantity
    total, _, _ = apply_card_benefits(
        title=card_title,
        subtotal=subtotal,
        delivery_price=delivery.price if delivery else Decimal("0"),
    )
    benefits = card_benefits(card_title)
    if int(benefits["bonus_percent"]):
        earned = int((total * Decimal(int(benefits["bonus_percent"])) / Decimal("100")).to_integral_value(rounding=ROUND_FLOOR))
        user.bonuses += earned
    order = Order(user_id=user_id, salon_id=salon.id, delivery_id=delivery.id if delivery else None, price=total)
    session.add(order)
    await session.flush()
    session.add(BouquetOrder(
        bouquet_id=bouquet.id,
        order_id=order.id,
        packing_id=packing.id if packing else None,
        quantity=quantity,
    ))
    bouquet.amount -= quantity
    await session.commit()
    return RedirectResponse(url="/account?ordered=1", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/", response_class=HTMLResponse)
async def catalog_page(
    request: Request,
    event_id: int | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
) -> HTMLResponse:
    bouquet_query = select(Bouquet).order_by(Bouquet.id)
    if event_id is not None:
        bouquet_query = (
            bouquet_query.join(BouquetEvent, BouquetEvent.bouquet_id == Bouquet.id)
            .where(BouquetEvent.event_id == event_id)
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
            "selected_event_id": event_id,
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
