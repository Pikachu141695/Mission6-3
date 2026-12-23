# 로그인 상태는 서명된 쿠키(SessionMiddleware)에 담습니다.
from urllib.parse import urlsplit

from fastapi import Request

DEFAULT_NEXT = "/app"


# 로그인 전에 있던 값을 모두 버리고 새로 담습니다(세션 고정 방지).
def start_session(request: Request, user_id: int, username: str) -> None:
    request.session.clear()
    request.session["user_id"] = user_id
    request.session["username"] = username


def end_session(request: Request) -> None:
    request.session.clear()


# 다음 화면에서 한 번만 보여 줄 안내 문구
def flash(request: Request, message: str) -> None:
    request.session["flash"] = message


# 로그인 뒤 이동할 주소는 이 사이트 안의 경로만 허용합니다(오픈 리다이렉트 방지).
def safe_next(value: str) -> str:
    # "//evil.com"은 다른 사이트 주소이고, 브라우저는 "\"를 "/"로 읽습니다.
    if not value.startswith("/") or value.startswith("//") or "\\" in value:
        return DEFAULT_NEXT
    # 브라우저가 지우는 탭, 줄바꿈이 섞이면 "/\t/evil.com"이 "//evil.com"이 됩니다.
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        return DEFAULT_NEXT
    parts = urlsplit(value)
    if parts.scheme or parts.netloc:
        return DEFAULT_NEXT
    return value
