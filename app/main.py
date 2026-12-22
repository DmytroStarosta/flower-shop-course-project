from contextlib import asynccontextmanager
import os
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.database import async_session_factory, init_db
from app.database.seed import seed_database
from app.routers.auth import router as auth_router
from app.routers.admin import router as admin_router
from app.routers.catalog import router as catalog_router
from app.routers.orders import router as orders_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    await init_db()
    async with async_session_factory() as session:
        await seed_database(session)
    yield


app = FastAPI(title="Flower Shop API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET_KEY", "change-this-development-secret"),
    same_site="lax",
)
app.include_router(auth_router)
app.include_router(catalog_router)
app.include_router(orders_router)
app.include_router(admin_router)
static_dir = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")

templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent / "templates"))


@app.get("/health", tags=["system"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}
