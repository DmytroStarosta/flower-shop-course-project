from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.api.dependencies import get_auth_service
from app.models.models import ClientCard, Delivery, Order, Role, Salon, User
from app.patterns.observer import LoyaltyNotificationObserver, OrderNotificationObserver, Subject
from app.services.auth_service import AuthService


router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))
ORDER_STATUSES = ("Прийнято", "Готується", "Готове до видачі", "Виконано", "Скасовано")


async def _require_admin(request: Request, session: AsyncSession) -> User:
    user_id = request.session.get("user_id")
    user = await session.get(User, user_id) if user_id else None
    role = await session.get(Role, user.role_id) if user else None
    if user is None or role is None or role.title.casefold() != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Доступ лише для адміністратора")
    return user


@router.get("/admin", response_class=HTMLResponse)
async def admin_page(
    request: Request,
    updated: int = 0,
    admin_created: int = 0,
    admin_error: str = "",
    session: AsyncSession = Depends(get_session),
) -> Response:
    try:
        await _require_admin(request, session)
    except HTTPException as error:
        if error.status_code == status.HTTP_403_FORBIDDEN and request.session.get("user_id") is None:
            return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
        raise

    cards = list(await session.scalars(select(ClientCard).order_by(ClientCard.id)))
    rows = (await session.execute(
        select(User, Role.title, ClientCard.title)
        .join(Role, Role.id == User.role_id)
        .outerjoin(ClientCard, ClientCard.id == User.card_id)
        .order_by(User.id)
    )).all()
    users = [
        {"user": user, "role": role_title, "card_title": card_title}
        for user, role_title, card_title in rows
    ]
    order_rows = (await session.execute(
        select(Order, User.name, User.surname, Delivery.title, Salon.address)
        .join(User, User.id == Order.user_id)
        .join(Salon, Salon.id == Order.salon_id)
        .outerjoin(Delivery, Delivery.id == Order.delivery_id)
        .order_by(Order.id.desc())
    )).all()
    orders = [
        {
            "order": order,
            "customer": f"{name} {surname}",
            "delivery": delivery_title or "Самовивіз",
            "salon": salon_address,
        }
        for order, name, surname, delivery_title, salon_address in order_rows
    ]
    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={
            "cards": cards,
            "users": users,
            "orders": orders,
            "order_statuses": ORDER_STATUSES,
            "updated": bool(updated),
            "admin_created": bool(admin_created),
            "admin_error": admin_error,
        },
    )


@router.post("/admin/users/{user_id}/card")
async def change_client_card(
    request: Request,
    user_id: int,
    card_id: int = Form(...),
    session: AsyncSession = Depends(get_session),
) -> Response:
    await _require_admin(request, session)
    user = await session.get(User, user_id)
    card = await session.get(ClientCard, card_id)
    if user is None or card is None:
        raise HTTPException(status_code=404, detail="Користувача або картку не знайдено")
    if user.card_id != card.id:
        user.card_id = card.id
        subject = Subject()
        subject.attach(LoyaltyNotificationObserver(session))
        await subject.notify("client_card_changed", {"user_id": user.id, "card_title": card.title})
        await session.commit()
    return RedirectResponse(url="/admin?updated=1", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/admin/users/create-admin")
async def create_admin_account(
    request: Request,
    name: str = Form(...),
    surname: str = Form(...),
    phone_number: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    password_confirmation: str = Form(...),
    session: AsyncSession = Depends(get_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> Response:
    await _require_admin(request, session)
    if password != password_confirmation:
        return RedirectResponse(url="/admin?admin_error=password_mismatch", status_code=status.HTTP_303_SEE_OTHER)
    if len(password) < 8:
        return RedirectResponse(url="/admin?admin_error=weak_password", status_code=status.HTTP_303_SEE_OTHER)
    try:
        await auth_service.register(
            name=name,
            surname=surname,
            phone_number=phone_number,
            email=email,
            password=password,
            role_title="admin",
        )
    except ValueError:
        return RedirectResponse(url="/admin?admin_error=email_exists", status_code=status.HTTP_303_SEE_OTHER)
    return RedirectResponse(url="/admin?admin_created=1", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/admin/orders/{order_id}/status")
async def change_order_status(
    request: Request,
    order_id: int,
    order_status: str = Form(..., alias="status"),
    session: AsyncSession = Depends(get_session),
) -> Response:
    await _require_admin(request, session)
    if order_status not in ORDER_STATUSES:
        raise HTTPException(status_code=400, detail="Невідомий статус замовлення")
    order = await session.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Замовлення не знайдено")
    if order.status != order_status:
        order.status = order_status
        subject = Subject()
        subject.attach(OrderNotificationObserver(session))
        await subject.notify("order_status_changed", {
            "user_id": order.user_id,
            "order_id": order.id,
            "status": order_status,
        })
        await session.commit()
    return RedirectResponse(url="/admin?updated=1", status_code=status.HTTP_303_SEE_OTHER)
