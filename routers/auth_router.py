# 공개 경로: 로그인, 회원가입, 로그아웃
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from auth.session import end_session, flash, safe_next, start_session
from database import get_db
from errors import InvalidForm
from services.auth_service import AuthService
from templating import redirect, templates

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db)


def render_login(request: Request, next_url: str, username: str = "", error: str = ""):
    context = {"next": next_url, "username": username, "error": error}
    status_code = 401 if error else 200
    return templates.TemplateResponse(request, "auth/login.html", context, status_code=status_code)


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, next: str = ""):
    return render_login(request, safe_next(next))


@router.post("/login")
def login(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    next: str = Form(""),
    service: AuthService = Depends(get_service),
):
    user = service.authenticate(username, password)
    if user is None:
        # 아이디와 비밀번호 중 무엇이 틀렸는지는 알려 주지 않습니다.
        return render_login(
            request, safe_next(next), username, "아이디 또는 비밀번호가 올바르지 않습니다."
        )
    start_session(request, user.id, user.username)
    flash(request, "로그인했습니다.")
    # 숨은 입력칸의 값은 바꿀 수 있으므로 여기서 다시 검사합니다.
    return redirect(safe_next(next))


@router.get("/signup", response_class=HTMLResponse)
def signup_page(request: Request):
    return templates.TemplateResponse(request, "auth/signup.html", {"errors": {}, "username": ""})


@router.post("/signup")
def signup(
    request: Request,
    username: str = Form(""),
    password: str = Form(""),
    password_confirm: str = Form(""),
    service: AuthService = Depends(get_service),
):
    try:
        service.signup(username, password, password_confirm)
    except InvalidForm as error:
        # 비밀번호는 화면에 다시 채우지 않습니다.
        context = {"errors": error.errors, "username": username}
        return templates.TemplateResponse(request, "auth/signup.html", context, status_code=400)
    flash(request, "가입했습니다. 로그인해 주세요.")
    return redirect("/login")


# 로그아웃은 상태를 바꾸므로 POST입니다.
@router.post("/logout")
def logout(request: Request):
    end_session(request)
    flash(request, "로그아웃했습니다.")
    return redirect("/login")
