from pathlib import Path

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.models.models import Bouquet, BouquetEvent, Event, Salon
from app.patterns.factory import event_bouquet_factories


router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))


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
