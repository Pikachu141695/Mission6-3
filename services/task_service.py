# 서비스: 할 일과 상태 전이 규칙
from sqlalchemy.orm import Session

from errors import InvalidTransition, NotFound
from models import Task, TaskStatus
from repositories.task_repository import TaskRepository
from schemas import TaskForm, TaskRead
from services.project_service import ProjectService
from services.validation import MAX_ID, validate

STATUS_LABELS = {TaskStatus.TODO: "대기", TaskStatus.DOING: "진행중", TaskStatus.DONE: "완료"}

# 지금 상태에서 갈 수 있는 상태. 시작하지 않은 일을 바로 완료할 수는 없습니다.
TRANSITIONS = {
    TaskStatus.TODO: (TaskStatus.DOING,),
    TaskStatus.DOING: (TaskStatus.DONE, TaskStatus.TODO),
    TaskStatus.DONE: (TaskStatus.DOING,),
}


class TaskService:
    def __init__(self, db: Session):
        self.tasks = TaskRepository(db)
        self.project_service = ProjectService(db)

    # 정해진 값이 아닌 상태 필터는 "전체"로 봅니다.
    def list_tasks(
        self, user_id: int, project_id: int | None = None, status: str = "", keyword: str = ""
    ) -> list[TaskRead]:
        if status not in {item.value for item in TaskStatus}:
            status = ""
        tasks = self.tasks.find_all(user_id, project_id, status, keyword.strip())
        return [TaskRead.model_validate(task) for task in tasks]

    def get_task(self, user_id: int, task_id: int) -> TaskRead:
        return TaskRead.model_validate(self._find(user_id, task_id))

    # 내 프로젝트인지 먼저 확인해야 남의 프로젝트에 할 일을 넣을 수 없습니다.
    def create_task(self, user_id: int, project_id: int, data: dict) -> TaskRead:
        project = self.project_service.find(user_id, project_id)
        form = validate(TaskForm, data)
        task = self.tasks.add(Task(**form.model_dump(), project=project))
        return TaskRead.model_validate(task)

    def update_task(self, user_id: int, task_id: int, data: dict) -> None:
        task = self._find(user_id, task_id)
        form = validate(TaskForm, data)
        for name, value in form.model_dump().items():
            setattr(task, name, value)
        self.tasks.save()

    # (이전 상태 이름, 새 상태 이름)을 돌려줍니다.
    def change_status(self, user_id: int, task_id: int, new_status: str) -> tuple[str, str]:
        task = self._find(user_id, task_id)
        current = TaskStatus(task.status)
        allowed = {item.value: item for item in TRANSITIONS[current]}
        if new_status not in allowed:
            target = next((STATUS_LABELS[s] for s in TaskStatus if s.value == new_status), "알 수 없는 값")
            raise InvalidTransition(
                f"'{STATUS_LABELS[current]}'에서 '{target}'(으)로는 바꿀 수 없습니다."
            )
        task.status = new_status
        self.tasks.save()
        return STATUS_LABELS[current], STATUS_LABELS[allowed[new_status]]

    def delete_task(self, user_id: int, task_id: int) -> int:
        task = self._find(user_id, task_id)
        project_id = task.project_id
        self.tasks.delete(task)
        return project_id

    def _find(self, user_id: int, task_id: int) -> Task:
        task = self.tasks.find_owned(user_id, task_id) if 0 < task_id <= MAX_ID else None
        if task is None:
            raise NotFound
        return task
