# 할 일: 프로젝트에 속합니다. 소유자는 project.owner_id로 확인합니다.
from datetime import date, datetime
from enum import Enum

from sqlalchemy import Date, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


# str을 함께 상속하면 문자열 "todo"와 그대로 비교할 수 있습니다(Python 3.10에서도 동작).
class TaskStatus(str, Enum):
    TODO = "todo"
    DOING = "doing"
    DONE = "done"


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    content: Mapped[str] = mapped_column(Text, default="")
    due_date: Mapped[date | None] = mapped_column(Date, default=None)
    status: Mapped[str] = mapped_column(String(10), default=TaskStatus.TODO.value)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    project: Mapped["Project"] = relationship(back_populates="tasks")  # noqa: F821

    @property
    def project_name(self) -> str:
        return self.project.name
