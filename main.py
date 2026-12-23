# 앱 시작점: 세션, 라우터, 전역 예외 처리
import os
import secrets
from contextlib import asynccontextmanager
from urllib.parse import quote

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.middleware.sessions import SessionMiddleware

import models  # noqa: F401  모델을 불러와야 create_all이 테이블을 압니다.
from auth.dependencies import LoginRequired
from auth.session import flash
from database import BASE_DIR, Base, SessionLocal, engine
from errors import AppError
from routers import auth_router, home_router, project_router, task_router
from services.auth_service import AuthService
from templating import redirect, templates

# 세션 서명 키는 코드에 적지 않습니다. 환경 변수가 없으면 실행할 때마다 새로 만들며,
# 이 경우 서버를 다시 켜면 모든 로그인이 풀립니다.
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_urlsafe(32)


# 서버가 켜질 때 없는 테이블을 만들고 연습용 계정을 준비합니다.
@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        AuthService(db).ensure_demo_user()
    yield


app = FastAPI(title="프로젝트 할 일 관리", lifespan=lifespan)

# 쿠키는 HttpOnly로 설정되고, SameSite=lax라서 다른 사이트의 POST에는 실리지 않습니다.
app.add_middleware(
    SessionMiddleware, secret_key=SECRET_KEY, same_site="lax", max_age=8 * 60 * 60
)


# 로그인해야 보이는 화면은 저장해 두지 않게 해서, 로그아웃 뒤 "뒤로" 가기로 다시 보이지 않게 합니다.
@app.middleware("http")
async def no_store_for_private_pages(request: Request, call_next):
    response = await call_next(request)
    if request.url.path == "/app" or request.url.path.startswith("/app/"):
        response.headers["Cache-Control"] = "no-store"
    return response


app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.include_router(home_router.router)
app.include_router(auth_router.router)
app.include_router(project_router.router)
app.include_router(task_router.router)


def error_page(request: Request, status_code: int, message: str):
    context = {"message": message, "status_code": status_code}
    return templates.TemplateResponse(request, "error.html", context, status_code=status_code)


# 비로그인 접근은 로그인 화면으로 보냅니다. GET이었다면 원래 주소를 next에 담습니다.
@app.exception_handler(LoginRequired)
def handle_login_required(request: Request, error: LoginRequired):
    target = "/app"
    if request.method == "GET":
        target = request.url.path
        if request.url.query:
            target += "?" + request.url.query
    # 왜 로그인 화면으로 왔는지 알 수 있게 안내 문구를 남깁니다.
    flash(request, "로그인이 필요한 화면입니다. 먼저 로그인해 주세요.")
    return redirect("/login?next=" + quote(target, safe=""))


# NotFound(404), InvalidTransition(409)처럼 서비스가 던진 예외를 한 곳에서 화면으로 바꿉니다.
@app.exception_handler(AppError)
def handle_app_error(request: Request, error: AppError):
    return error_page(request, error.status_code, error.message)


# 없는 주소도 같은 안내 화면을 보여 줍니다. 그 밖의 HTTP 오류는 기본 처리에 맡깁니다.
@app.exception_handler(HTTPException)
async def handle_http_error(request: Request, error: HTTPException):
    if error.status_code == 404:
        return error_page(request, 404, "해당 데이터를 찾을 수 없습니다")
    return await http_exception_handler(request, error)
