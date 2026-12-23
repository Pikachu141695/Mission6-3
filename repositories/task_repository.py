# 저장소: 할 일. 프로젝트와 조인해 소유자를 확인합니다.
from sqlalchemy import Select, select
from sqlalchemy.orm import Session, contains_eager

from models import Project, Task


class TaskRepository:
    def __init__(self, db: Session):
        self.db = db

    # contains_eager: 조인한 프로젝트 행으로 task.project를 채워, 이름을 읽을 때 추가 조회가 없습니다.
    def _owned(self, owner_id: int) -> Select:
        return (
            select(Task)
            .join(Task.project)
            .where(Project.owner_id == owner_id)
            .options(contains_eager(Task.project))
        )

    # 조건이 있는 것만 WHERE에 덧붙입니다.
    def find_all(
        self, owner_id: int, project_id: int | None = None, status: str = "", keyword: str = ""
    ) -> list[Task]:
        query = self._owned(owner_id).order_by(Task.id.desc())
        if project_id is not None:
            query = query.where(Task.project_id == project_id)
        if status:
            query = query.where(Task.status == status)
        if keyword:
            # autoescape=True: 검색어의 %와 _를 와일드카드가 아닌 글자로 취급합니다.
            query = query.where(Task.title.contains(keyword, autoescape=True))
        return list(self.db.scalars(query))

    def find_owned(self, owner_id: int, task_id: int) -> Task | None:
        return self.db.scalar(self._owned(owner_id).where(Task.id == task_id))

    def add(self, task: Task) -> Task:
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def save(self) -> None:
        self.db.commit()

    def delete(self, task: Task) -> None:
        self.db.delete(task)
        self.db.commit()
