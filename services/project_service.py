# 서비스: 프로젝트. 남의 것은 없는 것과 똑같이 NotFound입니다.
from sqlalchemy.orm import Session

from errors import NotFound
from models import Project
from repositories.project_repository import ProjectRepository
from schemas import ProjectForm, ProjectRead, ProjectSummary
from services.validation import MAX_ID, validate


class ProjectService:
    def __init__(self, db: Session):
        self.projects = ProjectRepository(db)

    def list_projects(self, user_id: int) -> list[ProjectSummary]:
        return [ProjectSummary.model_validate(p) for p in self.projects.find_all(user_id)]

    def get_project(self, user_id: int, project_id: int) -> ProjectRead:
        return ProjectRead.model_validate(self.find(user_id, project_id))

    # 소유자는 폼이 아니라 로그인한 회원 번호로 정합니다.
    def create_project(self, user_id: int, data: dict) -> ProjectRead:
        form = validate(ProjectForm, data)
        project = self.projects.add(Project(**form.model_dump(), owner_id=user_id))
        return ProjectRead.model_validate(project)

    def update_project(self, user_id: int, project_id: int, data: dict) -> None:
        project = self.find(user_id, project_id)
        form = validate(ProjectForm, data)
        for name, value in form.model_dump().items():
            setattr(project, name, value)
        self.projects.save()

    def delete_project(self, user_id: int, project_id: int) -> None:
        self.projects.delete(self.find(user_id, project_id))

    def find(self, user_id: int, project_id: int) -> Project:
        project = None
        if 0 < project_id <= MAX_ID:
            project = self.projects.find_owned(user_id, project_id)
        if project is None:
            raise NotFound
        return project
