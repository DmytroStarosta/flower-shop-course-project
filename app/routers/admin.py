from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.models import ClientCard, Role, User
from app.patterns.observer import LoyaltyNotificationObserver, Subject


router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))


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
    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={"cards": cards, "users": users, "updated": bool(updated)},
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
