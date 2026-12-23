# 프로젝트: 한 회원이 소유하고 할 일 여러 개를 담습니다.
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)

    owner: Mapped["User"] = relationship(back_populates="projects")  # noqa: F821

    # 삭제 정책: 할 일은 프로젝트의 일부이므로 프로젝트와 함께 지웁니다(cascade).
    # 남겨 두면 소속이 없어 소유자를 확인할 수 없는 행이 됩니다.
    # ondelete="CASCADE"는 ORM을 거치지 않고 지워도 DB가 같은 정책을 지키게 합니다.
    tasks: Mapped[list["Task"]] = relationship(  # noqa: F821
        back_populates="project", cascade="all, delete-orphan"
    )

    @property
    def task_count(self) -> int:
        return len(self.tasks)
