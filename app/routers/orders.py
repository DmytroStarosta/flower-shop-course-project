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
from app.patterns.builder import CustomBouquetBuilder, FLOWER_PRICES
from app.patterns.decorator import BouquetComponent, DeliveryDecorator, GiftWrapDecorator, GreetingCardDecorator
from app.patterns.observer import LoyaltyNotificationObserver, OrderNotificationObserver, Subject
from app.services.loyalty import calculate_loyalty


router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))
@router.get("/constructor", response_class=HTMLResponse)
async def bouquet_constructor_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="constructor.html",
        context={"flower_prices": FLOWER_PRICES},
    )


@router.post("/constructor")
async def build_custom_bouquet(
    request: Request,
    flower_quantities: list[str] = Form(...),
    greenery: bool = Form(False),
    ribbon: bool = Form(False),
    session: AsyncSession = Depends(get_session),
) -> Response:
    if request.session.get("user_id") is None:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    flower_counts: dict[str, int] = {}
    try:
        for entry in flower_quantities:
            flower_name, raw_quantity = entry.rsplit("|", 1)
            quantity = int(raw_quantity)
            if quantity < 0 or quantity > 101:
                raise ValueError("Кількість кожного виду квітів має бути від 0 до 101.")
            if quantity:
                flower_counts[flower_name] = quantity
        built = CustomBouquetBuilder().set_flowers(flower_counts).add_greenery(greenery).add_ribbon(ribbon).build()
    except (ValueError, TypeError) as error:
        return templates.TemplateResponse(
            request=request,
            name="constructor.html",
            context={
                "flower_prices": FLOWER_PRICES,
                "error": str(error),
                "selected_quantities": flower_counts,
                "greenery_selected": greenery,
                "ribbon_selected": ribbon,
            },
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )
    bouquet = Bouquet(
        name=built.name,
        description=built.description,
        price=built.price,
        amount=1,
        is_custom=True,
        custom_owner_id=request.session["user_id"],
    )
    session.add(bouquet)
    await session.commit()
    deliveries = list(await session.scalars(select(Delivery).order_by(Delivery.price, Delivery.id)))
    pickup = next((item for item in deliveries if "Самовивіз" in item.title), deliveries[0] if deliveries else None)
    salon = await session.scalar(select(Salon).order_by(Salon.id).limit(1))
    if pickup is None or salon is None:
        raise HTTPException(status_code=400, detail="Не налаштовано самовивіз або салон")
    return RedirectResponse(
        url=f"/orders/new?bouquet_id={bouquet.id}&quantity=1&delivery_id={pickup.id}&salon_id={salon.id}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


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
    greeting_card_message: str = "",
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
    if bouquet.is_custom and bouquet.custom_owner_id != user.id:
        raise HTTPException(status_code=404, detail="Букет не знайдено")
    if quantity < 1 or quantity > bouquet.amount:
        raise HTTPException(status_code=400, detail="Недостатньо букетів у наявності")
    if packing_id and packing is None or delivery_id and delivery is None:
        raise HTTPException(status_code=400, detail="Обрана опція недоступна")
    if delivery is not None and salon is None:
        salon = await session.scalar(select(Salon).order_by(Salon.id).limit(1))
    if salon is None:
        raise HTTPException(status_code=400, detail="Оберіть салон для самовивозу")

    card = await session.get(ClientCard, user.card_id) if user.card_id else None
    component = BouquetComponent(bouquet.name, bouquet.description, bouquet.price)
    if packing is not None:
        component = GiftWrapDecorator(component, packing.title, packing.price)
    if greeting_card_message.strip():
        component = GreetingCardDecorator(component, greeting_card_message)
    if delivery is not None:
        component = DeliveryDecorator(component, delivery.title, delivery.price)
    item_total = float(component.get_price() * quantity)
    delivery_total = float(component.get_delivery_price())
    result = calculate_loyalty(
        card,
        bouquet_price=item_total,
        delivery_price=delivery_total,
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
        "greeting_card_message": greeting_card_message.strip(),
        "decorated_description": component.get_description(),
        "decorated_item_price": component.get_price(),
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
    greeting_card_message: str = "",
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
            greeting_card_message=greeting_card_message,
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
    greeting_card_message: str = Form(""),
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
            greeting_card_message=greeting_card_message,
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
        status="Прийнято",
    )
    session.add(order)
    await session.flush()
    session.add(BouquetOrder(
        bouquet_id=bouquet.id,
        order_id=order.id,
        packing_id=data["packing"].id if data["packing"] else None,
        quantity=quantity,
        greeting_card_message=data["greeting_card_message"] or None,
    ))
    notification_subject = Subject()
    notification_subject.attach(OrderNotificationObserver(session))
    notification_subject.attach(LoyaltyNotificationObserver(session))
    await notification_subject.notify("order_created", {
        "user_id": user.id,
        "order_id": order.id,
        "order_price": order.price,
        "delivery_title": data["delivery"].title if data["delivery"] else "Самовивіз",
    })
    bouquet.amount -= quantity

    spent_before = await session.scalar(
        select(func.coalesce(func.sum(Order.price), 0)).where(Order.user_id == user.id)
    )
    if float(spent_before or 0) >= 5000 and (data["card"] is None or data["card"].title.casefold() != "gold"):
        gold_card = await session.scalar(select(ClientCard).where(func.lower(ClientCard.title) == "gold"))
        if gold_card is not None:
            user.card_id = gold_card.id
            await notification_subject.notify("gold_card_awarded", {"user_id": user.id})

    await session.commit()
    return RedirectResponse(url="/account?ordered=1", status_code=status.HTTP_303_SEE_OTHER)
