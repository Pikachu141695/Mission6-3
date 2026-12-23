# 보호 경로가 Depends로 사용하는 인증 검사
from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from auth.session import end_session
from database import get_db
from repositories.user_repository import UserRepository


class LoginRequired(Exception):
    pass


@dataclass(frozen=True)
class CurrentUser:
    id: int
    username: str


def require_user(request: Request, db: Session = Depends(get_db)) -> CurrentUser:
    user_id = request.session.get("user_id")
    # 쿠키에 번호가 있어도 DB에 회원이 있는지 매번 확인합니다.
    user = UserRepository(db).find_by_id(user_id) if user_id else None
    if user is None:
        if user_id:
            end_session(request)
        raise LoginRequired
    return CurrentUser(user.id, user.username)
