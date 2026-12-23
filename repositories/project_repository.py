# 저장소: 프로젝트. 모든 조회에 owner_id 조건을 넣습니다.
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from models import Project


class ProjectRepository:
    def __init__(self, db: Session):
        self.db = db

    # selectinload: 프로젝트마다 할 일을 따로 조회하지 않고 한 번의 IN 조회로 가져옵니다(N+1 방지).
    def find_all(self, owner_id: int) -> list[Project]:
        query = (
            select(Project)
            .where(Project.owner_id == owner_id)
            .options(selectinload(Project.tasks))
            .order_by(Project.id.desc())
        )
        return list(self.db.scalars(query))

    # 번호와 소유자가 모두 맞아야 돌려줍니다.
    def find_owned(self, owner_id: int, project_id: int) -> Project | None:
        query = select(Project).where(Project.id == project_id, Project.owner_id == owner_id)
        return self.db.scalar(query)

    def add(self, project: Project) -> Project:
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        return project

    def save(self) -> None:
        self.db.commit()

    def delete(self, project: Project) -> None:
        self.db.delete(project)
        self.db.commit()
