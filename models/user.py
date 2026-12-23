# 회원. 비밀번호는 원문이 아니라 bcrypt 해시만 저장합니다.
from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(20), unique=True)
    password_hash: Mapped[str] = mapped_column(String(60))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    # User 1:N Project. 회원을 지우면 그 회원의 프로젝트도 함께 지웁니다.
    # 주인 없는 프로젝트는 아무도 볼 수 없는 데이터가 되기 때문입니다.
    projects: Mapped[list["Project"]] = relationship(  # noqa: F821
        back_populates="owner", cascade="all, delete-orphan"
    )
