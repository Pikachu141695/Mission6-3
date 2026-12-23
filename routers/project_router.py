# 보호 경로: 내 정보(프로젝트 목록)와 프로젝트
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

# 라우터에 건 dependencies는 아래 모든 경로에 적용됩니다.
router = APIRouter(prefix="/app", dependencies=[Depends(require_user)])


def get_service(db: Session = Depends(get_db)) -> ProjectService:
    return ProjectService(db)


def get_task_service(db: Session = Depends(get_db)) -> TaskService:
    return TaskService(db)


def read_form(name: str = Form(""), description: str = Form("")) -> dict:
    return {"name": name, "description": description}


def render_form(request: Request, values: dict, project_id: int | None = None, errors=None):
    context = {"values": values, "project_id": project_id, "errors": errors or {}}
    status_code = 400 if errors else 200
    return templates.TemplateResponse(
        request, "projects/form.html", context, status_code=status_code
    )


@router.get("", response_class=HTMLResponse)
def my_page(
    request: Request,
    user: CurrentUser = Depends(require_user),
    service: ProjectService = Depends(get_service),
):
    context = {"user": user, "projects": service.list_projects(user.id)}
    return templates.TemplateResponse(request, "projects/me.html", context)


@router.get("/projects/new", response_class=HTMLResponse)
def new_page(request: Request):
    return render_form(request, {})


@router.post("/projects")
def create(
    request: Request,
    data: dict = Depends(read_form),
    user: CurrentUser = Depends(require_user),
    service: ProjectService = Depends(get_service),
):
    try:
        project = service.create_project(user.id, data)
    except InvalidForm as error:
        return render_form(request, data, errors=error.errors)
    flash(request, "프로젝트를 만들었습니다.")
    return redirect(f"/app/projects/{project.id}")


@router.get("/projects/{project_id:int}", response_class=HTMLResponse)
def detail_page(
    request: Request,
    project_id: int,
    status: str = "",
    q: str = "",
    user: CurrentUser = Depends(require_user),
    service: ProjectService = Depends(get_service),
    task_service: TaskService = Depends(get_task_service),
):
    context = {
        "project": service.get_project(user.id, project_id),
        "tasks": task_service.list_tasks(user.id, project_id, status, q),
        "status": status,
        "q": q.strip(),
    }
    return templates.TemplateResponse(request, "projects/detail.html", context)


@router.get("/projects/{project_id:int}/edit", response_class=HTMLResponse)
def edit_page(
    request: Request,
    project_id: int,
    user: CurrentUser = Depends(require_user),
    service: ProjectService = Depends(get_service),
):
    values = service.get_project(user.id, project_id).model_dump()
    return render_form(request, values, project_id)


@router.post("/projects/{project_id:int}/edit")
def update(
    request: Request,
    project_id: int,
    data: dict = Depends(read_form),
    user: CurrentUser = Depends(require_user),
    service: ProjectService = Depends(get_service),
):
    try:
        service.update_project(user.id, project_id, data)
    except InvalidForm as error:
        return render_form(request, data, project_id, error.errors)
    flash(request, "수정한 내용을 저장했습니다.")
    return redirect(f"/app/projects/{project_id}")


@router.get("/projects/{project_id:int}/delete", response_class=HTMLResponse)
def delete_page(
    request: Request,
    project_id: int,
    user: CurrentUser = Depends(require_user),
    service: ProjectService = Depends(get_service),
    task_service: TaskService = Depends(get_task_service),
):
    context = {
        "project": service.get_project(user.id, project_id),
        "task_count": len(task_service.list_tasks(user.id, project_id)),
    }
    return templates.TemplateResponse(request, "projects/delete.html", context)


@router.post("/projects/{project_id:int}/delete")
def delete(
    request: Request,
    project_id: int,
    user: CurrentUser = Depends(require_user),
    service: ProjectService = Depends(get_service),
):
    service.delete_project(user.id, project_id)
    flash(request, "프로젝트와 그 안의 할 일을 삭제했습니다.")
    return redirect("/app")
