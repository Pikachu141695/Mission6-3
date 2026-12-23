# 보호 경로: 할 일
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from auth.dependencies import CurrentUser, require_user
from auth.session import flash
from database import get_db
from errors import InvalidForm
from services.project_service import ProjectService
from services.task_service import TaskService
from templating import redirect, templates

router = APIRouter(prefix="/app", dependencies=[Depends(require_user)])


def get_service(db: Session = Depends(get_db)) -> TaskService:
    return TaskService(db)


def get_project_service(db: Session = Depends(get_db)) -> ProjectService:
    return ProjectService(db)


def read_form(title: str = Form(""), content: str = Form(""), due_date: str = Form("")) -> dict:
    return {"title": title, "content": content, "due_date": due_date}


# 등록과 수정이 같은 템플릿을 씁니다. 저장 주소와 취소 주소만 다릅니다.
def render_form(
    request: Request, heading: str, action: str, cancel: str, values: dict, errors=None
):
    context = {
        "heading": heading,
        "action": action,
        "cancel": cancel,
        "values": values,
        "errors": errors or {},
    }
    status_code = 400 if errors else 200
    return templates.TemplateResponse(request, "tasks/form.html", context, status_code=status_code)


def new_form(request: Request, project_id: int, values: dict, errors=None):
    return render_form(
        request,
        "할 일 등록",
        f"/app/projects/{project_id}/tasks",
        f"/app/projects/{project_id}",
        values,
        errors,
    )


def edit_form(request: Request, task_id: int, values: dict, errors=None):
    path = f"/app/tasks/{task_id}"
    return render_form(request, "할 일 수정", f"{path}/edit", path, values, errors)


# 내 모든 프로젝트의 할 일
@router.get("/tasks", response_class=HTMLResponse)
def list_page(
    request: Request,
    status: str = "",
    q: str = "",
    user: CurrentUser = Depends(require_user),
    service: TaskService = Depends(get_service),
):
    context = {
        "tasks": service.list_tasks(user.id, status=status, keyword=q),
        "status": status,
        "q": q.strip(),
    }
    return templates.TemplateResponse(request, "tasks/list.html", context)


@router.get("/projects/{project_id:int}/tasks/new", response_class=HTMLResponse)
def new_page(
    request: Request,
    project_id: int,
    user: CurrentUser = Depends(require_user),
    projects: ProjectService = Depends(get_project_service),
):
    projects.get_project(user.id, project_id)  # 남의 프로젝트면 폼도 보여 주지 않습니다.
    return new_form(request, project_id, {})


@router.post("/projects/{project_id:int}/tasks")
def create(
    request: Request,
    project_id: int,
    data: dict = Depends(read_form),
    user: CurrentUser = Depends(require_user),
    service: TaskService = Depends(get_service),
):
    try:
        task = service.create_task(user.id, project_id, data)
    except InvalidForm as error:
        return new_form(request, project_id, data, error.errors)
    flash(request, "할 일을 등록했습니다.")
    return redirect(f"/app/tasks/{task.id}")


@router.get("/tasks/{task_id:int}", response_class=HTMLResponse)
def detail_page(
    request: Request,
    task_id: int,
    user: CurrentUser = Depends(require_user),
    service: TaskService = Depends(get_service),
):
    context = {"task": service.get_task(user.id, task_id)}
    return templates.TemplateResponse(request, "tasks/detail.html", context)


@router.get("/tasks/{task_id:int}/edit", response_class=HTMLResponse)
def edit_page(
    request: Request,
    task_id: int,
    user: CurrentUser = Depends(require_user),
    service: TaskService = Depends(get_service),
):
    return edit_form(request, task_id, service.get_task(user.id, task_id).model_dump())


@router.post("/tasks/{task_id:int}/edit")
def update(
    request: Request,
    task_id: int,
    data: dict = Depends(read_form),
    user: CurrentUser = Depends(require_user),
    service: TaskService = Depends(get_service),
):
    try:
        service.update_task(user.id, task_id, data)
    except InvalidForm as error:
        return edit_form(request, task_id, data, error.errors)
    flash(request, "수정한 내용을 저장했습니다.")
    return redirect(f"/app/tasks/{task_id}")


# 허용되지 않는 전이는 서비스가 InvalidTransition을 던지고, 전역 처리기가 409 화면을 그립니다.
@router.post("/tasks/{task_id:int}/status")
def change_status(
    request: Request,
    task_id: int,
    status: str = Form(""),
    user: CurrentUser = Depends(require_user),
    service: TaskService = Depends(get_service),
):
    before, after = service.change_status(user.id, task_id, status)
    flash(request, f"상태를 '{before}'에서 '{after}'(으)로 바꿨습니다.")
    return redirect(f"/app/tasks/{task_id}")


@router.get("/tasks/{task_id:int}/delete", response_class=HTMLResponse)
def delete_page(
    request: Request,
    task_id: int,
    user: CurrentUser = Depends(require_user),
    service: TaskService = Depends(get_service),
):
    context = {"task": service.get_task(user.id, task_id)}
    return templates.TemplateResponse(request, "tasks/delete.html", context)


@router.post("/tasks/{task_id:int}/delete")
def delete(
    request: Request,
    task_id: int,
    user: CurrentUser = Depends(require_user),
    service: TaskService = Depends(get_service),
):
    project_id = service.delete_task(user.id, task_id)
    flash(request, "할 일을 삭제했습니다.")
    return redirect(f"/app/projects/{project_id}")
