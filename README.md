# Mission 6-3 · 로그인이 있는 프로젝트 할 일 관리

Mission 6-2의 게시판을 확장한 FastAPI SSR 웹 서비스입니다. 회원이 로그인해 프로젝트를 만들고, 프로젝트 안의 할 일 상태를 대기, 진행중, 완료로 관리합니다. 다른 회원의 데이터는 볼 수도 바꿀 수도 없습니다.

- 저장소: <https://github.com/Pikachu141695/Mission6-3>
- Python: 3.10 이상 (3.10, 3.13에서 확인, Linux)

| 패키지 | 확인한 버전 | 용도 |
| --- | --- | --- |
| fastapi | 0.168.4 | 웹 프레임워크 |
| starlette | 1.11.2 | 세션 미들웨어, 템플릿 |
| uvicorn | 0.58.0 | ASGI 서버 |
| sqlalchemy | 2.1.10 | ORM |
| jinja2 | 3.1.6 | HTML 템플릿 |
| python-multipart | 0.0.37 | 폼 본문 파싱 |
| bcrypt | 5.1.0 | 비밀번호 해시 |
| itsdangerous | 2.2.0 | 세션 쿠키 서명 |

`requirements.txt`에는 버전 범위를 적었습니다. 범위의 가장 낮은 버전으로는 시험하지 않았습니다.

## 실행 방법

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(32))"
python -m uvicorn main:app --reload
```

`Activate.ps1` 실행이 차단되면 그 창에서만 `Set-ExecutionPolicy -Scope Process RemoteSigned`를 먼저 실행합니다.

macOS, Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python -m uvicorn main:app --reload
```

<http://localhost:8000> 을 엽니다. `SECRET_KEY`는 세션 쿠키에 서명하는 키입니다. 설정하지 않아도 실행되지만, 서버를 켤 때마다(`--reload`의 재시작 포함) 새 키가 만들어져 로그인이 풀립니다.

```bash
python -m unittest -v   # 임시 DB로 실제 서버를 띄워 시험
```

DB는 처음 실행할 때 프로젝트 폴더의 `database.db`에 만들어집니다.

## 테스트 계정

| 아이디 | 비밀번호 |
| --- | --- |
| `demo` | `demo1234` |

연습용 계정입니다. 서버가 처음 켜질 때 없으면 bcrypt 해시로 저장합니다(`services/auth_service.py`의 `ensure_demo_user`). 누구나 아는 비밀번호이므로 외부에 공개하는 서버에서는 이 코드를 빼야 합니다. 다른 회원의 차단을 보려면 `/signup`에서 계정을 하나 더 만듭니다.

## 공개, 보호 정책

| 경로 | 구분 | 비로그인 접근 |
| --- | --- | --- |
| `/`, `/login`, `/signup`, `/static/*` | 공개 | 화면 표시 |
| `POST /logout` | 공개 | 세션을 비우고 로그인 화면으로 |
| `/app`, `/app/...` | 보호 | `/login?next=...`로 303, 로그인 화면에 "로그인이 필요한 화면입니다" 안내 |

## 주요 경로

| 메서드 | 경로 | 하는 일 |
| --- | --- | --- |
| GET, POST | `/login`, `/signup` | 로그인, 회원가입 |
| POST | `/logout` | 로그아웃 |
| GET | `/app` | 내 정보와 프로젝트 목록 |
| GET, POST | `/app/projects/new`, `/app/projects` | 프로젝트 등록 |
| GET | `/app/projects/{id}?status=&q=` | 프로젝트 상세, 할 일 목록과 필터 |
| GET, POST | `/app/projects/{id}/edit`, `/app/projects/{id}/delete` | 수정, 삭제 |
| GET, POST | `/app/projects/{id}/tasks/new`, `/app/projects/{id}/tasks` | 할 일 등록 |
| GET | `/app/tasks?status=&q=` | 내 전체 할 일 |
| GET | `/app/tasks/{id}` | 할 일 상세 |
| GET, POST | `/app/tasks/{id}/edit`, `/app/tasks/{id}/delete` | 수정, 삭제 |
| POST | `/app/tasks/{id}/status` | 상태 변경 |

GET은 화면을 보여 주고 POST는 데이터를 바꿉니다. 성공한 POST는 303으로 응답해(PRG), 새로고침해도 같은 작업이 반복되지 않습니다.

핵심 흐름: 로그인 → 내 정보 → 프로젝트 만들기 → 할 일 만들기 → 상세에서 상태 변경 → 목록에서 상태로 확인.

## 전체 구조

사용자가 보는 순서는 위의 핵심 흐름이고, 요청 하나는 코드에서 다음 순서로 지나갑니다.

```text
브라우저
  → main.py          SessionMiddleware가 쿠키의 서명을 확인해 request.session을 채움
  → auth/            require_user가 로그인 여부 확인 (보호 경로만)
  → routers/         폼과 쿼리 값을 받아 서비스 호출
  → services/        검증, 소유권 확인, 상태 전이 규칙
  → repositories/    SQLAlchemy로 SQLite 조회와 저장
  → templates/       결과를 HTML로 그림 (또는 303)
```

| 위치 | 책임 |
| --- | --- |
| `auth/security.py`, `session.py`, `dependencies.py` | 해시, 세션 시작과 종료, `next` 검사, 접근 제한 |
| `routers/` | 요청과 응답, 화면 전환 |
| `services/` | 업무 규칙. HTTP를 모름 |
| `repositories/` | DB 접근 |
| `models/`, `schemas.py` | 테이블, 입력 검증과 출력 형태 |
| `errors.py`, `main.py` | 커스텀 예외와 전역 처리 |

## 인증 흐름

### 로그인

1. `routers/auth_router.py`의 `login`이 폼 값을 받아 `AuthService.authenticate`를 부릅니다.
2. 아이디로 회원을 찾고 `bcrypt.checkpw`로 비밀번호를 해시와 비교합니다. 없는 아이디도 같은 계산(`DUMMY_HASH`)을 해서 응답 시간 차이를 줄입니다.
3. 실패하면 401과 "로그인 실패" 문구를 보여 줍니다.
4. 성공하면 `auth/session.py`의 `start_session`이 세션을 비운 뒤 회원 번호와 아이디를 담습니다. 로그인 전의 세션 값이 이어지지 않게 하는 것입니다.
5. `safe_next`를 통과한 주소로 303 이동합니다. 화면 위에 "demo님 환영합니다"와 로그아웃 버튼이 보입니다.

### Depends가 차단하는 위치

`routers/project_router.py`와 `task_router.py`는 `APIRouter(prefix="/app", dependencies=[Depends(require_user)])`로 선언했습니다. 그 라우터의 모든 경로는 함수 본문이 실행되기 전에 `require_user`를 거칩니다. 세션에 회원 번호가 없거나 DB에 그 회원이 없으면 `LoginRequired`를 던지고, `main.py`의 `handle_login_required`가 로그인 화면으로 303 응답합니다. 로그인 화면에는 "로그인이 필요한 화면입니다. 먼저 로그인해 주세요."라는 안내가 나옵니다. 서비스와 저장소는 호출되지 않습니다.

회원 번호가 필요한 함수는 `user: CurrentUser = Depends(require_user)`를 매개변수로도 받습니다. FastAPI는 한 요청 안에서 같은 의존성의 결과를 재사용하므로 두 번 조회하지 않습니다.

| 방법 | 장점 | 단점 |
| --- | --- | --- |
| 라우터 단위 `Depends` (선택) | 새 경로를 같은 라우터에 넣으면 자동 보호 | 다른 라우터를 만들 때는 직접 걸어야 함 |
| 함수마다 `if`로 확인 | 눈에 잘 보임 | 하나라도 빠뜨리면 그 경로가 열림 |
| 미들웨어에서 경로 접두어 검사 | 한 곳에서 전부 처리 | 로그인한 회원 객체를 넘기기 불편하고 예외 경로 목록을 관리해야 함 |

### next와 오픈 리다이렉트

`next`를 그대로 쓰면 `/login?next=https://가짜사이트`라는 링크로, 진짜 사이트에서 로그인한 직후 가짜 사이트로 보낼 수 있습니다. `safe_next`는 `/`로 시작하는 경로만 허용하고 `//`, `\`, 스킴, 제어 문자를 거부해 `/app`으로 바꿉니다. 숨은 입력칸은 조작할 수 있으므로 GET뿐 아니라 POST에서도 검사합니다. POST 요청이 차단된 경우에는 그 주소를 GET으로 열 수 없으므로 `next=/app`을 씁니다.

### 세션을 고른 이유

Starlette의 `SessionMiddleware`는 세션 내용을 서버가 아니라 서명된 쿠키에 담습니다. 서명 덕분에 값을 바꾸면 거부되지만, 암호화가 아니라서 내용은 읽을 수 있습니다. 그래서 회원 번호, 아이디, 안내 문구만 넣습니다.

| 비교 | 세션 쿠키 (선택) | JWT (Authorization 헤더) |
| --- | --- | --- |
| 전송 | 브라우저가 쿠키를 자동으로 보냄 | 클라이언트 코드가 헤더에 붙여야 함 |
| SSR 폼과의 궁합 | 링크와 폼이 그대로 동작 | 일반 링크와 폼은 헤더를 붙일 수 없어 결국 쿠키에 담아야 함 |
| CSRF | 쿠키가 자동 전송되므로 대비 필요 | 헤더 방식이면 영향이 작음 |
| XSS | `HttpOnly`라 스크립트가 쿠키를 못 읽음 | `localStorage`에 두면 읽힘 |
| 강제 만료 | 지금 구조로는 불가 | 만료 전에는 마찬가지로 불가 |
| 맞는 상황 | 한 서버의 웹 화면 | 모바일 앱, 여러 서비스가 함께 쓰는 API |

화면을 서버가 그리는 서비스라 세션 쿠키가 단순합니다. 다만 서버에 세션 목록이 없으므로, 로그아웃은 그 브라우저의 쿠키를 지울 뿐입니다. 로그아웃 전에 복사해 둔 쿠키는 만료 전까지 쓸 수 있습니다(시험에서 확인했습니다). 이를 막으려면 세션을 DB나 Redis에 저장하고 쿠키에는 임의의 ID만 두거나, `users`에 세션 버전 칼럼을 두고 로그아웃할 때 올립니다.

쿠키 설정은 `HttpOnly`, `SameSite=lax`, 유효 기간 8시간입니다. 기간은 세션 내용이 마지막으로 바뀐 때(로그인, 안내 문구 표시)부터 셉니다. `lax`는 다른 사이트에서 보낸 POST에 쿠키를 싣지 않아 CSRF를 대부분 막습니다. 별도의 CSRF 토큰은 없어서, 같은 사이트로 취급되는 곳(다른 하위 도메인, localhost의 다른 포트)에서 온 요청은 막지 못합니다. 실제 배포에는 토큰과 HTTPS(`https_only=True`)가 필요합니다.

## 인증과 인가

- 인증: "누구인가"를 확인합니다. 로그인과 `require_user`가 담당합니다.
- 인가: "이 사람이 이 데이터에 손댈 수 있는가"를 확인합니다. 저장소의 `owner_id` 조건이 담당합니다.

`intruder`라는 회원은 로그인에 성공했으므로 인증은 통과합니다. 그래도 `demo`의 할 일 주소 `/app/tasks/1`을 열거나 상태 변경을 POST하면 `TaskRepository._owned`의 `Project.owner_id == 로그인한 회원` 조건에 걸려 결과가 없고, 서비스가 `NotFound`를 던져 404가 됩니다. 남의 프로젝트에 할 일을 넣는 요청은 `create_task`가 먼저 프로젝트 소유권을 확인해 막습니다.

403 대신 404를 쓴 것은 그 번호의 데이터가 있다는 사실도 알려 주지 않기 위해서입니다. 대신 권한 문제와 없는 주소를 응답만으로 구분할 수 없어, 운영에서는 로그로 남기는 것이 좋습니다. 조회한 뒤에 `if task.owner != user`로 비교하는 방법도 있지만, 경로마다 비교를 빠뜨릴 수 있어 조회 조건에 넣었습니다.

## 모델과 연관관계

```text
User 1 ── N Project 1 ── N Task
users.id ← projects.owner_id      projects.id ← tasks.project_id
```

| 관계 | 코드 | 설정 |
| --- | --- | --- |
| User와 Project | `User.projects`, `Project.owner` | `back_populates`, `cascade="all, delete-orphan"` |
| Project와 Task | `Project.tasks`, `Task.project` | `back_populates`, `cascade="all, delete-orphan"` |

- 할 일은 프로젝트 없이는 의미가 없으므로 `project_id`는 비울 수 없습니다.
- 할 일에 `owner_id`를 따로 두지 않았습니다. 소유자는 프로젝트를 따라가면 알 수 있고, 두 곳에 저장하면 서로 어긋날 수 있습니다. 대신 소유권 확인에 조인이 한 번 필요합니다. 여러 사람이 한 프로젝트에서 일하게 바꾼다면 작성자(`author_id`)와 참여자 테이블이 필요합니다.
- 양방향으로 둔 이유는 프로젝트에서 할 일 수를 세고(`task_count`), 할 일에서 프로젝트 이름을 보여 주는(`project_name`) 양쪽 방향을 모두 쓰기 때문입니다. 단방향이면 관계는 단순해지지만 반대 방향은 매번 쿼리를 직접 써야 합니다.

### 양방향 연관관계의 주의점

`Project.tasks`와 `Task.project`는 서로를 가리키므로 객체가 `project → task → project → ...`로 끝없이 이어집니다.

| 문제 | 생기는 일 | 이 앱의 대처 |
| --- | --- | --- |
| 직렬화의 무한 순환 | ORM 객체를 관계까지 따라가며 JSON으로 바꾸면 끝나지 않아 재귀 오류가 남 | ORM 객체를 밖으로 내보내지 않음. `schemas.py`의 `ProjectRead`, `TaskRead`에는 상대 객체 대신 `task_count`, `project_name` 같은 값만 있음 |
| 스키마끼리의 순환 | `ProjectRead`가 `TaskRead` 목록을, `TaskRead`가 다시 `ProjectRead`를 담으면 같은 문제가 되풀이됨 | 한쪽만 상대를 담음. API라면 `ProjectDetail` 안에 할 일 목록을 넣고, 할 일에는 `project_id`만 넣음 |
| 파일 사이의 순환 import | `project.py`와 `task.py`가 서로 import하면 실행할 때 오류가 남 | 관계의 타입을 문자열(`"Task"`)로 적어 SQLAlchemy가 나중에 찾게 함. 두 모델은 `models/__init__.py`에서 함께 불러옴 |
| `__repr__`의 순환 | 서로를 출력하면 로그를 찍다가 재귀 오류가 남 | `__repr__`에 관계를 넣지 않음 |
| 양쪽 값의 불일치 | `back_populates`가 없으면 한쪽만 바꿨을 때 commit 전까지 다른 쪽이 옛 값으로 보임 | `back_populates`로 양쪽을 연결 |
| 뜻하지 않은 조회 | 반대편을 읽는 순간 쿼리가 나가고, 세션이 닫힌 뒤라면 오류가 남 | 저장소에서 미리 읽고, 세션이 열린 동안 서비스에서 스키마로 바꿈 |

### 부모 삭제 정책

프로젝트를 지우면 할 일도 지웁니다. 확인 화면에 함께 지워질 개수를 보여 줍니다. ORM의 `cascade`와 외래 키의 `ondelete="CASCADE"`를 모두 설정했고, SQLite는 연결마다 `PRAGMA foreign_keys=ON`을 켜야 외래 키를 검사합니다(`database.py`).

| 다른 정책 | 결과 |
| --- | --- |
| 할 일이 있으면 삭제 거부 | 실수로 지우는 일은 줄지만 할 일을 하나씩 지워야 함 |
| `project_id`를 NULL로 | 할 일은 남지만 소유자를 알 수 없는 행이 됨. 별도 보관함과 `owner_id`가 필요 |
| 삭제 표시만 (soft delete) | 복구할 수 있지만 모든 조회에 조건 추가 |
| cascade 설정 없음 | ORM이 자식의 `project_id`를 NULL로 바꾸려다 NOT NULL 제약 오류 |

## 상태 변경

```text
대기(todo) ⇄ 진행중(doing) ⇄ 완료(done)
대기 ↔ 완료 직접 이동은 거부
```

규칙은 `services/task_service.py`의 `TRANSITIONS`에 있고 `change_status`가 검사합니다. 거부하면 `InvalidTransition`이 409 화면이 되며 DB 값은 그대로입니다.

- 화면에는 갈 수 있는 상태의 버튼만 보이지만, 요청은 직접 만들어 보낼 수 있으므로 서버 검사가 꼭 필요합니다.
- 서비스에 둔 이유: 라우터에 두면 다른 경로(예: API 추가)에서 같은 규칙을 다시 써야 하고, 저장소는 저장 방법만 알아야 합니다.
- 일반 수정 폼에는 상태가 없어 규칙을 우회할 수 없습니다.
- 규칙을 바꾸려면 `TRANSITIONS`만 고치면 버튼과 서버 검사가 함께 바뀝니다. 상태를 새로 추가하면 `TaskStatus`, `STATUS_LABELS`, 배지 CSS도 추가합니다.
- 바뀐 결과는 배지의 글자와 색, "상태를 '대기'에서 '진행중'(으)로 바꿨습니다" 안내로 구분합니다.

## 전역 예외 처리

`errors.py`의 `AppError`를 상속한 `NotFound`(404), `InvalidTransition`(409)은 `main.py`의 `handle_app_error` 한 곳에서 화면이 됩니다. 서비스는 HTTP를 몰라도 되고 라우터에 `try`가 반복되지 않습니다. 입력 검증 실패(`InvalidForm`)만은 입력값을 채운 폼을 다시 보여 줘야 해서 라우터에서 잡아 400으로 응답합니다. `LoginRequired`는 리다이렉트로, 없는 주소의 404는 같은 안내 화면으로 처리합니다. 예상하지 못한 오류(500)의 화면은 따로 만들지 않았습니다.

## N+1 문제

목록 N건을 한 번에 조회한 뒤, 각 건의 연관 객체를 읽을 때마다 쿼리가 하나씩 더 나가는 문제입니다. 관계의 기본 로딩 방식(lazy)에서 생깁니다.

| 화면 | 해결 | 코드 |
| --- | --- | --- |
| 내 정보 (프로젝트마다 할 일 수) | `selectinload(Project.tasks)`: 할 일을 `IN` 조회 한 번으로 | `ProjectRepository.find_all` |
| 전체 할 일 (할 일마다 프로젝트 이름) | 조인과 `contains_eager(Task.project)`: 한 번에 | `TaskRepository._owned` |

프로젝트 10개, 각 할 일 1개인 임시 DB에서 SQL 실행 횟수를 세어 보았습니다.

| 조회 | 지연 로딩 | 현재 방식 |
| --- | --- | --- |
| 프로젝트와 할 일 수 | 11 | 2 (`selectinload`) |
| 할 일과 프로젝트 이름 | 11 | 1 (`contains_eager`) |

`joinedload`로 일대다를 가져오면 부모 행이 자식 수만큼 중복되어 `selectinload`를 썼습니다. 지금의 `task_count`는 개수만 필요한데 할 일 객체를 모두 읽습니다. 할 일이 많아지면 `GROUP BY`와 `count`로 바꾸는 편이 낫습니다.

## 실행 기록

Linux 시험 환경에서 빈 DB로 서버를 켜고 `curl`로 요청한 결과입니다. 상태 줄과 `location`만 남겼습니다. `demo.txt`, `guest.txt`는 각 회원의 쿠키 파일입니다.

```text
$ curl -s -i http://localhost:8000/app
HTTP/1.1 303 See Other
location: /login?next=%2Fapp
$ curl -s -i -d username=demo -d password=wrong http://localhost:8000/login
HTTP/1.1 401 Unauthorized
$ curl -s -i -c demo.txt -d username=demo -d password=demo1234 -d next=//evil.example http://localhost:8000/login
HTTP/1.1 303 See Other
location: /app
$ curl -s -i -b demo.txt -c demo.txt --data-urlencode 'name=발표 준비' http://localhost:8000/app/projects
HTTP/1.1 303 See Other
location: /app/projects/1
$ curl -s -i -b demo.txt -c demo.txt --data-urlencode 'title=자료 조사' http://localhost:8000/app/projects/1/tasks
HTTP/1.1 303 See Other
location: /app/tasks/1
$ curl -s -i -b demo.txt -c demo.txt -d status=done http://localhost:8000/app/tasks/1/status
HTTP/1.1 409 Conflict
$ curl -s -i -b demo.txt -c demo.txt -d status=doing http://localhost:8000/app/tasks/1/status
HTTP/1.1 303 See Other
location: /app/tasks/1
$ curl -s -i -d username=guest -d password=guest-pass-1 -d password_confirm=guest-pass-1 http://localhost:8000/signup
HTTP/1.1 303 See Other
location: /login
$ curl -s -i -c guest.txt -d username=guest -d password=guest-pass-1 http://localhost:8000/login
HTTP/1.1 303 See Other
location: /app
$ curl -s -i -b guest.txt http://localhost:8000/app/tasks/1
HTTP/1.1 404 Not Found
$ curl -s -i -b guest.txt -d status=done http://localhost:8000/app/tasks/1/status
HTTP/1.1 404 Not Found
$ curl -s -i -b demo.txt -c demo.txt -X POST http://localhost:8000/logout
HTTP/1.1 303 See Other
location: /login
$ curl -s -i -b demo.txt http://localhost:8000/app
HTTP/1.1 303 See Other
location: /login?next=%2Fapp
```

같은 실행의 서버 로그입니다.

```text
INFO:     Started server process [29463]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     127.0.0.1:39528 - "GET /app HTTP/1.1" 303 See Other
INFO:     127.0.0.1:39542 - "POST /login HTTP/1.1" 401 Unauthorized
INFO:     127.0.0.1:39558 - "POST /login HTTP/1.1" 303 See Other
INFO:     127.0.0.1:39568 - "POST /app/projects HTTP/1.1" 303 See Other
INFO:     127.0.0.1:39570 - "POST /app/projects/1/tasks HTTP/1.1" 303 See Other
INFO:     127.0.0.1:39586 - "POST /app/tasks/1/status HTTP/1.1" 409 Conflict
INFO:     127.0.0.1:39598 - "POST /app/tasks/1/status HTTP/1.1" 303 See Other
INFO:     127.0.0.1:39608 - "POST /signup HTTP/1.1" 303 See Other
INFO:     127.0.0.1:39610 - "POST /login HTTP/1.1" 303 See Other
INFO:     127.0.0.1:39622 - "GET /app/tasks/1 HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:39632 - "POST /app/tasks/1/status HTTP/1.1" 404 Not Found
INFO:     127.0.0.1:39642 - "POST /logout HTTP/1.1" 303 See Other
INFO:     127.0.0.1:39652 - "GET /app HTTP/1.1" 303 See Other
```

요청을 마친 뒤 `database.db`를 `sqlite3` 모듈로 직접 읽은 결과입니다. 비밀번호는 해시의 앞부분만 출력했습니다.

```text
users:    [(1, 'demo', '$2b$12$...'), (2, 'guest', '$2b$12$...')]
projects: [(1, '발표 준비', 1)]
tasks:    [(1, '자료 조사', 'doing', 1)]
```

### 로그인 전후와 상태 변경 전후 화면

Linux의 Chromium에서 `demo`로 로그인해 찍은 화면입니다.

| 구분 | 로그인 전 (`/`) | 로그인 후 (`/app`) |
| --- | --- | --- |
| 머리글 | 회원가입, 로그인 버튼 | 내 정보, 전체 할 일, "demo님 환영합니다", 로그아웃 버튼 |
| 본문 | 서비스 설명과 로그인 안내 | 아이디와 내 프로젝트 목록 (`발표 준비`, 할 일 2개) |

| 로그인 전 | 로그인 후: 회원의 프로젝트 목록 |
| --- | --- |
| ![로그인 버튼이 있는 홈 화면](docs/images/1-before-login.png) | ![환영 문구와 프로젝트 목록이 있는 내 정보 화면](docs/images/5-me.png) |

| 상태 변경 전 (대기) | 상태 변경 후 (진행중) |
| --- | --- |
| ![대기 배지가 있는 할 일 상세](docs/images/2-status-before.png) | ![진행중 배지와 변경 안내가 있는 할 일 상세](docs/images/3-status-after.png) |

프로젝트 상세에는 그 프로젝트의 할 일 목록이 함께 나옵니다.

![프로젝트 상세와 할 일 목록](docs/images/4-project.png)

## 구조를 바꾼다면

### 관리자 같은 새 역할을 추가한다면

지금은 로그인 여부와 데이터의 주인만 구분합니다. 모든 회원의 프로젝트를 볼 수 있는 관리자를 추가한다고 가정합니다.

| 고칠 곳 | 할 일 |
| --- | --- |
| `models/user.py` | `role` 칼럼 추가. 기본값은 권한이 가장 적은 `"member"`. 기존 DB에는 `ALTER TABLE`이나 Alembic이 필요 |
| `auth/dependencies.py` | `CurrentUser`에 `role`을 넣고, `require_user`를 이어받는 `require_role` 추가 |
| `errors.py` | 권한 부족을 뜻하는 `Forbidden`(403) 추가. `AppError`를 상속하면 `main.py`는 그대로 |
| `routers/` | `/admin` 라우터를 새로 만들고 라우터 단위로 `Depends(require_role("admin"))` 적용 |
| `services/`, `repositories/` | 기존 함수의 `owner_id` 조건은 유지하고, 관리자용 조회 함수를 따로 추가 |
| `templates/base.html` | 관리자에게만 메뉴 표시. 화면에서 숨기는 것은 편의일 뿐이고 차단은 서버가 함 |
| `services/auth_service.py` | 회원가입 폼으로 `role`을 받지 않음. 받으면 누구나 관리자가 될 수 있음 |
| `tests/` | 역할과 경로의 조합마다 허용과 거부를 시험 |

```python
# auth/dependencies.py 에 추가하는 예
def require_role(role: str):
    def check(user: CurrentUser = Depends(require_user)) -> CurrentUser:
        if user.role != role:
            raise Forbidden("접근 권한이 없습니다.")
        return user
    return check
```

역할은 세션에 담지 않고 `require_user`처럼 요청마다 DB에서 읽습니다. 쿠키에 담으면 권한을 빼앗아도 쿠키가 만료될 때까지 남습니다. 비로그인은 로그인 화면으로 보내면 해결되지만, 로그인한 회원의 권한 부족은 다시 로그인해도 소용이 없으므로 403으로 구분합니다. 역할이 늘어 `if role == ...`이 여러 곳에 생기면 역할과 허용 동작을 표로 두고 동작 단위로 검사하는 편이 낫습니다.

### SSR을 REST API와 프런트엔드로 나눈다면

모델, 저장소와 서비스의 업무 규칙(소유권 확인, `TRANSITIONS`)은 그대로 쓰고, 라우터와 인증 응답이 바뀝니다.

| 부분 | 지금 (SSR) | REST API와 분리된 프런트엔드 |
| --- | --- | --- |
| 응답 | HTML, 저장 후 303 | JSON, 200 / 201 / 204 |
| 입력 | `Form()` | JSON 본문을 Pydantic 모델로 |
| 비로그인 | `/login`으로 303 | 401 JSON. 로그인 화면으로 옮기는 일은 프런트엔드가 함 |
| 오류 | `error.html` | `handle_app_error`가 상태 코드와 `{"message": ...}`를 돌려줌 |
| 안내 문구 | 세션의 `flash` | 응답 JSON을 보고 프런트엔드가 표시 |
| 템플릿 | `templates/` | 제거 |

두 부분의 주소가 `https://app.example.com`과 `https://api.example.com`처럼 다르면 출처(origin)가 달라져, 브라우저가 다른 출처의 응답을 스크립트에 넘기지 않습니다. 서버가 CORS로 허용해야 합니다.

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.example.com"],  # 쿠키를 쓰면 "*"는 사용할 수 없음
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)
```

| 인증 방식 | 바뀌는 점 |
| --- | --- |
| 세션 쿠키 유지 | 프런트엔드가 `fetch(url, {credentials: "include"})`로 보내야 쿠키가 실림. 위 예처럼 같은 상위 도메인이면 `SameSite=lax`로도 전송됨. 도메인이 아예 다르면 `SameSite=None; Secure`가 필요하고, 이때는 `lax`가 막아 주던 CSRF를 토큰으로 직접 막아야 함. 브라우저의 제3자 쿠키 차단에 걸릴 수도 있음 |
| JWT로 변경 | `Authorization: Bearer` 헤더로 보내므로 `allow_headers`에 `Authorization`을 추가하고, `require_user`가 세션 대신 헤더의 토큰을 검증함. CSRF 위험은 줄지만 토큰을 스크립트가 읽을 수 있는 곳에 두면 XSS에 취약함. 짧은 만료 시간과 재발급이 필요 |

CORS는 브라우저가 지키는 규칙이라 `curl` 같은 도구는 막지 못합니다. 권한 검사는 계속 서버의 `require_user`와 `owner_id` 조건이 맡습니다. 가장 단순한 방법은 프런트엔드와 API를 같은 도메인 아래(`/`와 `/api`)에 두는 것입니다. 출처가 같아 CORS 설정 없이 지금의 세션 쿠키를 그대로 쓸 수 있습니다.

## 규모가 커질 때의 한계

| 병목 | 이유 | 개선 |
| --- | --- | --- |
| SQLite 동시 쓰기 | 한 번에 한 쓰기만 가능하고 파일이 한 컴퓨터에 있음 | WAL 모드, 그다음 PostgreSQL |
| 목록 | 전부 읽어 한 화면에 표시 | 페이지 나누기 |
| 검색 | `LIKE '%말%'`는 일반 인덱스를 못 씀 | 전문 검색(FTS5 등) |
| 상태 필터 | 할 일이 많으면 `status`를 훑어야 함 | `(project_id, status)` 복합 인덱스 |
| 로그인 | bcrypt는 일부러 느려 로그인이 몰리면 CPU를 씀. 시도 횟수 제한도 없음 | 요청 제한, 작업 시간 측정 후 비용 조정 |
| 여러 서버 | 서버마다 `SECRET_KEY`가 다르면 로그인이 풀림 | 같은 키를 환경 변수로 주입 |
| 세션 | 강제 로그아웃 불가, 쿠키 크기 약 4KB 제한 | Redis 같은 서버 세션 저장소 |
| 동시 상태 변경 | 확인과 저장 사이에 다른 요청이 바꾸면 규칙이 어긋날 수 있음 | `UPDATE ... WHERE status = 이전값`으로 조건부 갱신 |
| 테이블 변경 | `create_all`은 기존 테이블을 바꾸지 않음 | Alembic |

## 그 밖의 한계

- 비밀번호 변경, 회원 탈퇴 화면은 없습니다.
- 가입 화면은 아이디가 이미 있는지 알려 줍니다.
- 6-2의 `database.db`는 모델이 달라 가져다 쓸 수 없습니다. 이 폴더에서 새로 만듭니다.
- 배포와 소셜 로그인은 하지 않았습니다.
