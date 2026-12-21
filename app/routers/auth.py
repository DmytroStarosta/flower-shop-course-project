from pathlib import Path

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates

from app.api.dependencies import get_auth_service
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
    request.session["user_name"] = user.name
    request.session["user_surname"] = user.surname
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/account", response_class=HTMLResponse)
async def account_page(request: Request, ordered: int = 0) -> Response:
    if "user_id" not in request.session:
        return RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(
        request=request,
        name="account.html",
        context={
            "ordered": bool(ordered),
            "name": request.session.get("user_name", ""),
            "surname": request.session.get("user_surname", ""),
        },
    )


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
