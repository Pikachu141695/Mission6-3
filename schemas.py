# Pydantic 스키마: 폼 입력 검증(~Form)과 화면에 내보낼 값(~Read)
import re
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, field_validator

TITLE_MAX = 100
CONTENT_MAX = 2000
PASSWORD_MIN = 8
PASSWORD_MAX_BYTES = 72  # bcrypt가 처리할 수 있는 최대 길이


# 제목이나 이름처럼 비워 둘 수 없는 한 줄 입력
def required_line(value: str, label: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError(f"{label}을 입력해 주세요.")
    if len(value) > TITLE_MAX:
        raise ValueError(f"{label}은 {TITLE_MAX}자까지 입력할 수 있습니다.")
    return value


# 브라우저는 줄바꿈을 \r\n으로 보내므로 \n으로 맞춘 뒤 길이를 셉니다.
def long_text(value: str) -> str:
    value = value.replace("\r\n", "\n").strip()
    if len(value) > CONTENT_MAX:
        raise ValueError(f"내용은 {CONTENT_MAX}자까지 입력할 수 있습니다.")
    return value


class SignupForm(BaseModel):
    username: str
    password: str

    @field_validator("username", mode="before")
    @classmethod
    def check_username(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.fullmatch(r"[a-z0-9_]{3,20}", value):
            raise ValueError("아이디는 영문, 숫자, _ 로 3~20자여야 합니다.")
        return value

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        if len(value) < PASSWORD_MIN:
            raise ValueError(f"비밀번호는 {PASSWORD_MIN}자 이상이어야 합니다.")
        if len(value.encode()) > PASSWORD_MAX_BYTES:
            raise ValueError("비밀번호가 너무 깁니다. 영문과 숫자 기준 72자까지입니다.")
        return value


class ProjectForm(BaseModel):
    name: str
    description: str = ""

    @field_validator("name", mode="before")
    @classmethod
    def check_name(cls, value: str) -> str:
        return required_line(value, "이름")

    @field_validator("description", mode="before")
    @classmethod
    def check_description(cls, value: str) -> str:
        return long_text(value)


# 상태는 이 폼에 없습니다. 상태는 전이 규칙을 거치는 별도 요청으로만 바뀝니다.
class TaskForm(BaseModel):
    title: str
    content: str = ""
    due_date: date | None = None

    @field_validator("title", mode="before")
    @classmethod
    def check_title(cls, value: str) -> str:
        return required_line(value, "제목")

    @field_validator("content", mode="before")
    @classmethod
    def check_content(cls, value: str) -> str:
        return long_text(value)

    @field_validator("due_date", mode="before")
    @classmethod
    def check_due_date(cls, value: str) -> date | None:
        if not value:
            return None
        try:
            return date.fromisoformat(value)
        except ValueError:
            raise ValueError("마감일은 2026-12-31 같은 형식의 실제 날짜여야 합니다.") from None


# from_attributes=True 덕분에 ORM 객체의 속성을 읽어 바로 만들 수 있습니다.
class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    created_at: datetime


class ProjectSummary(ProjectRead):
    task_count: int


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    due_date: date | None
    status: str
    created_at: datetime
    project_id: int
    project_name: str
