from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.models import (
    Bouquet,
    BouquetOrder,
    ClientCard,
    Delivery,
    Order,
    Packing,
    Salon,
    User,
)
from app.patterns.observer import LoyaltyNotificationObserver, Subject
from app.services.loyalty import calculate_loyalty


router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))


async def _checkout_data(
    *,
    request: Request,
    session: AsyncSession,
    bouquet_id: int,
    quantity: int,
    packing_id: int,
    delivery_id: int,
    salon_id: int,
    use_bonuses: bool,
) -> dict:
    user_id = request.session.get("user_id")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    user = await session.get(User, user_id)
    bouquet = await session.get(Bouquet, bouquet_id)
    packing = await session.get(Packing, packing_id) if packing_id else None
    delivery = await session.get(Delivery, delivery_id) if delivery_id else None
    salon = await session.get(Salon, salon_id) if salon_id else None
    if user is None or bouquet is None:
        raise HTTPException(status_code=404, detail="Користувача або букет не знайдено")
    if quantity < 1 or quantity > bouquet.amount:
        raise HTTPException(status_code=400, detail="Недостатньо букетів у наявності")
    if packing_id and packing is None or delivery_id and delivery is None:
        raise HTTPException(status_code=400, detail="Обрана опція недоступна")
    if delivery is not None and salon is None:
        salon = await session.scalar(select(Salon).order_by(Salon.id).limit(1))
    if salon is None:
        raise HTTPException(status_code=400, detail="Оберіть салон для самовивозу")

    card = await session.get(ClientCard, user.card_id) if user.card_id else None
    item_total = float((bouquet.price + (packing.price if packing else Decimal("0"))) * quantity)
    result = calculate_loyalty(
        card,
        bouquet_price=item_total,
        delivery_price=float(delivery.price) if delivery else 0.0,
        available_bonuses=user.bonuses,
        use_bonuses=use_bonuses,
    )
    return {
        "user": user,
        "card": card,
        "bouquet": bouquet,
        "packing": packing,
        "delivery": delivery,
        "salon": salon,
        "quantity": quantity,
        "result": result,
        "use_bonuses": use_bonuses,
    }


@router.get("/orders/new", response_class=HTMLResponse)
async def order_create_page(
    request: Request,
    bouquet_id: int,
    quantity: int = 1,
    packing_id: int = 0,
    delivery_id: int = 0,
    salon_id: int = 0,
    use_bonuses: bool = False,
    session: AsyncSession = Depends(get_session),
) -> Response:
    try:
        data = await _checkout_data(
            request=request,
            session=session,
            bouquet_id=bouquet_id,
            quantity=quantity,
            packing_id=packing_id,
            delivery_id=delivery_id,
            salon_id=salon_id,
            use_bonuses=use_bonuses,
        )
    except HTTPException as error:
        if error.status_code == status.HTTP_401_UNAUTHORIZED:
            return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
        raise
    return templates.TemplateResponse(request=request, name="order_create.html", context=data)


@router.post("/orders/create")
async def create_order(
    request: Request,
    bouquet_id: int = Form(...),
    quantity: int = Form(...),
    packing_id: int = Form(0),
    delivery_id: int = Form(0),
    salon_id: int = Form(0),
    use_bonuses: bool = Form(False),
    session: AsyncSession = Depends(get_session),
) -> Response:
    try:
        data = await _checkout_data(
            request=request,
            session=session,
            bouquet_id=bouquet_id,
            quantity=quantity,
            packing_id=packing_id,
            delivery_id=delivery_id,
            salon_id=salon_id,
            use_bonuses=use_bonuses,
        )
    except HTTPException as error:
        if error.status_code == status.HTTP_401_UNAUTHORIZED:
            return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
        raise

    user = data["user"]
    bouquet = data["bouquet"]
    result = data["result"]
    user.bonuses = user.bonuses - result["spent_bonuses"] + result["earned_bonuses"]
    order = Order(
        user_id=user.id,
        salon_id=data["salon"].id,
        delivery_id=data["delivery"].id if data["delivery"] else None,
        price=Decimal(str(result["total"])),
    )
    session.add(order)
    await session.flush()
    session.add(BouquetOrder(
        bouquet_id=bouquet.id,
        order_id=order.id,
        packing_id=data["packing"].id if data["packing"] else None,
        quantity=quantity,
    ))
    bouquet.amount -= quantity

    spent_before = await session.scalar(
        select(func.coalesce(func.sum(Order.price), 0)).where(Order.user_id == user.id)
    )
    if float(spent_before or 0) >= 5000 and (data["card"] is None or data["card"].title.casefold() != "gold"):
        gold_card = await session.scalar(select(ClientCard).where(func.lower(ClientCard.title) == "gold"))
        if gold_card is not None:
            user.card_id = gold_card.id
            observer_subject = Subject()
            observer_subject.attach(LoyaltyNotificationObserver(session))
            await observer_subject.notify("gold_card_awarded", {"user_id": user.id})

    await session.commit()
    return RedirectResponse(url="/account?ordered=1", status_code=status.HTTP_303_SEE_OTHER)
