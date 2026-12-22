from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_auth_service
from app.database import get_session
from app.models.models import Bouquet, BouquetOrder, ClientCard, Delivery, Notification, Order, Packing, Role, Salon, User
from app.services.client_cards import card_benefits, card_description, card_label
from app.services.auth_service import AuthService


router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, registered: int = 0) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="auth/login.html", context={"registered": bool(registered)})


@router.post("/login", response_class=HTMLResponse)
async def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    auth_service: AuthService = Depends(get_auth_service),
) -> Response:
    user = await auth_service.authenticate(email=email, password=password)
    if user is None:
        return templates.TemplateResponse(
            request=request, name="auth/login.html",
            context={"error": "Неправильна електронна пошта або пароль", "email": email},
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    request.session["user_id"] = user.id
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/account", response_class=HTMLResponse)
async def account_page(
    request: Request,
    ordered: int = 0,
    session: AsyncSession = Depends(get_session),
) -> Response:
    user_id = request.session.get("user_id")
    if user_id is None:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    user = await session.get(User, user_id)
    if user is None:
        request.session.clear()
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)

    card = await session.get(ClientCard, user.card_id) if user.card_id else None
    role = await session.get(Role, user.role_id)
    card_title = card.title if card else "Standard"
    benefits = card_benefits(card_title)
    order_rows = (await session.execute(
        select(Order, Salon.address, Delivery.title)
        .join(Salon, Salon.id == Order.salon_id)
        .outerjoin(Delivery, Delivery.id == Order.delivery_id)
        .where(Order.user_id == user.id)
        .order_by(Order.id.desc())
    )).all()
    orders = []
    for order, salon_address, delivery_title in order_rows:
        item_rows = (await session.execute(
            select(Bouquet.name, BouquetOrder.quantity, Packing.title, BouquetOrder.greeting_card_message)
            .join(BouquetOrder, BouquetOrder.bouquet_id == Bouquet.id)
            .outerjoin(Packing, Packing.id == BouquetOrder.packing_id)
            .where(BouquetOrder.order_id == order.id)
        )).all()
        orders.append({
            "id": order.id,
            "status": order.status,
            "price": order.price,
            "salon": salon_address,
            "delivery": delivery_title or "Самовивіз",
            "items": [
                {"name": name, "quantity": quantity, "packing": packing_title, "greeting_card_message": card_message}
                for name, quantity, packing_title, card_message in item_rows
            ],
        })
    return templates.TemplateResponse(
        request=request,
        name="profile.html",
        context={
            "ordered": bool(ordered),
            "user": user,
            "card_name": card_label(card_title),
            "card_description": card_description(card_title),
            "benefits": benefits,
            "orders": orders,
            "is_admin": bool(role and role.title.casefold() == "admin"),
        },
    )


@router.get("/notifications", response_class=HTMLResponse)
async def notifications_page(
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> Response:
    user_id = request.session.get("user_id")
    if user_id is None:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    notifications = list(await session.scalars(
        select(Notification)
        .where(Notification.user_id == user_id)
        .order_by(Notification.date.desc(), Notification.id.desc())
    ))
    return templates.TemplateResponse(
        request=request,
        name="notifications.html",
        context={
            "unread_notifications": [item for item in notifications if not item.is_read],
            "read_notifications": [item for item in notifications if item.is_read],
        },
    )


@router.post("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: int,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> Response:
    user_id = request.session.get("user_id")
    if user_id is None:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    notification = await session.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        )
    )
    if notification is None:
        raise HTTPException(status_code=404, detail="Сповіщення не знайдено")
    notification.is_read = True
    await session.commit()
    return RedirectResponse(url="/notifications", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="auth/register.html")


@router.post("/register", response_class=HTMLResponse)
async def register(
    request: Request,
    name: str = Form(...),
    surname: str = Form(...),
    phone_number: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    password_confirmation: str = Form(...),
    auth_service: AuthService = Depends(get_auth_service),
) -> Response:
    form_data = {"name": name, "surname": surname, "phone_number": phone_number, "email": email}
    if password != password_confirmation:
        return templates.TemplateResponse(
            request=request, name="auth/register.html",
            context={"error": "Паролі не збігаються", **form_data},
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )
    if len(password) < 8:
        return templates.TemplateResponse(
            request=request, name="auth/register.html",
            context={"error": "Пароль має містити щонайменше 8 символів", **form_data},
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )

    try:
        await auth_service.register(password=password, **form_data)
    except ValueError as error:
        return templates.TemplateResponse(
            request=request, name="auth/register.html",
            context={"error": str(error), **form_data},
            status_code=status.HTTP_409_CONFLICT,
        )

    return RedirectResponse(url="/login?registered=1", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/logout")
async def logout(request: Request) -> RedirectResponse:
    request.session.clear()
    return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
