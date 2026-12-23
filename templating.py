# 모든 라우터가 함께 쓰는 Jinja2 설정
from fastapi import Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from database import BASE_DIR
from services.task_service import STATUS_LABELS, TRANSITIONS


# 안내 문구(flash)는 화면에 한 번 그리면 지웁니다.
def flash_context(request: Request) -> dict:
    if "flash" in request.session:
        return {"notice": request.session.pop("flash")}
    return {}


templates = Jinja2Templates(directory=BASE_DIR / "templates", context_processors=[flash_context])
templates.env.globals["STATUS_LABELS"] = {key.value: label for key, label in STATUS_LABELS.items()}
templates.env.globals["TRANSITIONS"] = {
    key.value: [item.value for item in items] for key, items in TRANSITIONS.items()
}


# 303 See Other: 브라우저가 다음 요청을 GET으로 보냅니다(PRG).
def redirect(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=303)
