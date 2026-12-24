# Mission 6-3 · 로그인이 있는 프로젝트 할 일 관리

[Mission 6-2](https://github.com/Pikachu141695/Mission6-2)의 할 일 게시판을 넓혀, 로그인한 회원이 프로젝트를 만들고 그 안의 할 일을 대기, 진행중, 완료로 관리하는 웹 서비스입니다. 다른 회원의 데이터는 볼 수도 바꿀 수도 없어, 여러 사람이 써도 서로의 할 일이 섞이지 않습니다.

## 한눈에 보기

| 항목 | 내용 |
| --- | --- |
| 만든 것 | 회원(User), 프로젝트(Project), 할 일(Task) 세 모델의 할 일 관리. 로그인해야 씁니다. |
| 사용 기술 | FastAPI, SQLAlchemy, SQLite, Jinja2의 서버 사이드 렌더링(SSR), 서명된 세션 쿠키 |
| 확인한 환경 | Linux의 Python 3.10, 3.11, 3.12, 3.13 (필요한 버전은 3.10 이상) |
| 필수 요구사항 | 필수 30개와 선택 1개를 모두 충족 (인증, 접근 제어, 연관관계, 상태 변경, 저장, 구조) |
| 보너스 과제 | 5개 중 3개: 전역 예외 처리, 검색과 필터, 해싱과 회원가입. 소셜 로그인과 외부 배포는 하지 않음 |
| 자동 시험 | 13개 모두 통과 |
| 저장소 | <https://github.com/Pikachu141695/Mission6-3> |

## 둘러보는 순서

위에서부터 차례로 누르면 화면, 접근 제어, 상태 변경, 데이터 관계, 구조 순서로 설명이 이어집니다.

| # | 볼 것 | 핵심 |
| --- | --- | --- |
| 1 | [로그인 전후 화면](#로그인-전후와-상태-변경-전후-화면) | 로그인하면 위쪽에 이름과 로그아웃이 나오고, 내 프로젝트 목록이 보입니다. |
| 2 | [로그인 없이 접근](#2-로그인-없이-접근하기) | 보호 주소를 열면 로그인 화면으로 보내고 이유를 알려 줍니다. 서버가 막습니다. |
| 3 | [상태 변경](#5-상태-변경-전과-후) | 대기에서 바로 완료는 409로 거절합니다. 화면에 버튼이 없어도 요청은 보낼 수 있어서입니다. |
| 4 | [남의 데이터](#6-다른-회원의-데이터-접근) | 다른 회원으로 로그인해도 남의 할 일은 404입니다. 로그인과 권한은 다릅니다. |
| 5 | [모델과 관계](#모델과-연관관계) | 회원, 프로젝트, 할 일이 1:N으로 이어집니다. 프로젝트를 지우면 할 일도 지워집니다. |
| 6 | [요청의 흐름](#전체-구조) | 요청은 인증, 라우터, 서비스, 저장소를 지납니다. DB를 조회하고 저장하는 코드는 저장소에만 있습니다. |
| 7 | [쿠키와 만료](#10-로그아웃-쿠키-만료) | 바꾼 쿠키는 거절되지만, 복사한 쿠키는 만료 전까지 쓸 수 있습니다. 이 방식의 한계입니다. |

### 짧은 시연

[실행 방법](#실행-방법)대로 가상환경을 만들어 켠 상태에서 시작합니다. `database.db`가 없는 처음 상태라면 할 일 번호가 1부터 나옵니다.

```bash
python -m pip install -r requirements.txt
python -m uvicorn main:app
```

브라우저에서 순서대로 합니다.

| 순서 | 할 일 | 보여야 하는 것 |
| --- | --- | --- |
| 1 | <http://localhost:8000> 열기 | 위쪽에 `회원가입`과 `로그인`만 있음 |
| 2 | 주소 끝에 `/app`을 붙여 열기 | `로그인이 필요한 화면입니다. 먼저 로그인해 주세요.` |
| 3 | `demo`와 틀린 비밀번호로 로그인 | `로그인 실패: 아이디 또는 비밀번호가 올바르지 않습니다.` |
| 4 | `demo` / `demo1234`로 로그인 | `demo님 환영합니다`와 `로그아웃` 버튼 |
| 5 | `새 프로젝트`를 눌러 이름을 적고 저장한 뒤, `새 할 일`을 눌러 제목을 적고 저장 | 상태 `대기`, 버튼은 `진행중(으)로` 하나 |
| 6 | `진행중(으)로` 누르기 | 배지가 `진행중`으로 바뀌고 안내 문구가 나옴 |
| 7 | 로그아웃, `guest`로 가입해 로그인한 뒤 `/app/tasks/1` 열기 | `해당 데이터를 찾을 수 없습니다` |

`guest`의 비밀번호는 8자 이상이면 됩니다. 서버를 끄고 시험을 실행합니다.

```bash
python -m unittest -v
```

`Ran 13 tests`와 `OK`가 나오면 성공입니다. 시험은 임시 DB를 쓰므로 방금 만든 데이터는 바뀌지 않습니다.

## 요구사항 달성표

과제에 적힌 요구사항을 옮기고, 실제 출력과 확인할 곳을 붙였습니다. O는 충족, △는 일부 충족, X는 하지 않은 것입니다.

### 인증

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| 사용자 로그인 | O | `location: /app`과 `set-cookie: session=...` | [기록](#3-로그인-실패와-성공), [코드](routers/auth_router.py#L30-L47) |
| 로그인 성공과 실패가 명확히 드러남 | O | `로그인 실패: 아이디 또는 비밀번호가 올바르지 않습니다.`, `로그인했습니다.` | [기록](#3-로그인-실패와-성공), [코드](templates/auth/login.html#L5) |
| 사용자 로그아웃 | O | `location: /login`, 그 뒤 `/app`은 `303` | [기록](#10-로그아웃-쿠키-만료), [코드](routers/auth_router.py#L73-L78) |
| `Depends`로 인증, 검사는 `auth/` 모듈로 분리 | O | `APIRouter(prefix="/app", dependencies=[Depends(require_user)])` | [설명](#depends가-차단하는-위치), [코드](auth/dependencies.py#L22-L30) |
| 인증 방식 선택(세션)과 선택 사유 | O | `set-cookie: session=...; path=/; Max-Age=28800; httponly; samesite=lax` | [사유](#세션을-고른-이유), [코드](main.py#L38-L41) |
| 테스트 계정(DB 저장)의 ID/PW 명시 | O | `demo` / `demo1234`, DB에는 `$2b$12$` 해시 | [계정](#테스트-계정), [기록](#13-비밀번호-해시), [코드](services/auth_service.py#L44-L46) |

### 접근 제어와 화면 변화

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| 비로그인은 핵심 기능 화면에 접근 불가 | O | `GET /app/tasks/1`은 `303`, 비로그인 POST 뒤 프로젝트 0개 | [기록](#2-로그인-없이-접근하기), [코드](routers/task_router.py#L14) |
| 비로그인 접근은 로그인 화면으로 이동, 안내 | O | `location: /login?next=%2Fapp%2Ftasks%2F1`과 안내 문구 | [기록](#2-로그인-없이-접근하기), [코드](main.py#L65-L75) |
| 공개와 보호 페이지 구분, 정책 표 | O | `/`, `/login`, `/signup`은 `200`, `/app/...`은 `303` | [표](#공개-보호-정책), [기록](#2-로그인-없이-접근하기) |
| 로그인 상태에 따라 화면과 기능이 달라짐 | O | 전에는 `회원가입`, `로그인`, 후에는 `demo님 환영합니다`, `로그아웃` | [화면](#로그인-전후와-상태-변경-전후-화면), [코드](templates/base.html#L13-L23) |

### 모델, 연관관계, 상태 변경

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| SQLAlchemy ORM 모델 3개 이상 | O | `User`, `Project`, `Task` | [설명](#모델과-연관관계), [코드](models/__init__.py) |
| 1:N 또는 N:1 관계 2개 이상 (N:M 없음) | O | User와 Project, Project와 Task | [프로젝트](models/project.py#L18-L27), [할 일](models/task.py#L28-L32) |
| 양방향 관계(`relationship` + `back_populates`) | O | `back_populates` 두 쌍(회원과 프로젝트, 프로젝트와 할 일) | [회원 쪽](models/user.py#L19-L23), [프로젝트 쪽](models/project.py#L20-L27), [할 일 쪽](models/task.py#L32) |
| 연관관계 데이터를 화면에 출력 | O | 내 정보에 할 일 수 2, 프로젝트 상세에 할 일 목록 | [기록](#4-프로젝트와-할-일-관계-데이터), [코드](templates/projects/me.html#L7-L22) |
| 부모 삭제 시 자식 처리 정책과 이유 주석 | O | `할 일 2개도 함께 삭제`, 삭제 뒤 그 행이 없음 | [기록](#9-부모를-지우면-자식은), [주석](models/project.py#L22-L27) |
| 상태가 바뀌는 핵심 기능 1개 이상 | O | 대기, 진행중, 완료. 허용하지 않은 변경은 `409` | [설명](#상태-변경), [코드](services/task_service.py#L52-L64) |
| 상태 변경 전과 후가 화면에서 구분 | O | `<span class="badge todo">대기</span>`가 `<span class="badge doing">진행중</span>`으로 | [기록](#5-상태-변경-전과-후), [화면](#로그인-전후와-상태-변경-전후-화면) |

### 저장, 화면 흐름, 코드 구조

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| ORM과 SQLite에 저장, 관계도 DB에서 조회 | O | 서버를 다시 켜도 `발표 준비`와 할 일 2개가 남음 | [기록](#12-서버를-껐다-켜기), [코드](database.py#L11-L17) |
| 모든 주요 화면은 Jinja2 SSR | O | 화면 템플릿 12개를 서버가 `TemplateResponse`로 그림 | [기록](#15-구조-확인), [코드](routers/task_router.py#L30-L41) |
| 로그인, 진입, 생성과 조회, 상태 변경, 확인이 이어짐 | O | 로그인부터 상태 변경까지 이어서 요청해 확인. 화면은 5장으로 남김 | [기록](#17-8000번-포트의-요청과-서버-로그), [화면](#로그인-전후와-상태-변경-전후-화면), [시연](#짧은-시연) |
| `auth/`, `routers/`, `services/`, `repositories/` 등 분리 | O | `models/`, `templates/`까지 있고 `select(`는 저장소에만 | [기록](#15-구조-확인), [설명](#전체-구조) |
| 한 파일이나 한 계층에 몰리지 않음 | O | 앱 코드에서 가장 큰 `routers/task_router.py`가 175줄 | [기록](#15-구조-확인) |
| 이전 미션의 웹 애플리케이션을 기반으로 확장 | O | 6-2 할 일 게시판의 등록, 조회, 수정, 삭제에 회원, 프로젝트, 3단계 상태를 더함 | [6-2 저장소](https://github.com/Pikachu141695/Mission6-2), [구조](#전체-구조) |

### 제출물과 제약 사항

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| 전체 소스 코드(GitHub)와 README | O | 저장소 링크 | [저장소](https://github.com/Pikachu141695/Mission6-3) |
| Python 버전과 주요 패키지 버전 | O | Python 3.10 이상, 패키지 8개의 버전 | [버전](#python-버전과-패키지) |
| 가상환경 생성, 패키지 설치, 서버 실행 방법 | O | `Successfully installed` 뒤 `Uvicorn running on` | [방법](#실행-방법), [기록](#1-설치와-서버-시작) |
| 주요 기능 경로 목록 | O | 메서드, 경로, 하는 일 표 | [경로](#주요-경로) |
| (선택) 주요 화면 스크린샷 | O | 화면 5장 | [화면](#로그인-전후와-상태-변경-전후-화면) |
| 허용한 패키지 범위만 사용 | O | `requirements.txt` 8개. `pydantic`은 FastAPI와 함께 설치 | [코드](requirements.txt), [설치](#1-설치와-서버-시작) |
| Python 3.10 이상 | O | 3.10, 3.11, 3.12, 3.13에서 `Ran 13 tests` 통과 | [기록](#16-자동-시험) |
| 다단계 역할 권한 없이 로그인 구분이면 충분 | O | 역할은 없고, 추가로 본인 데이터만 보이게 함 | [설명](#인증과-인가) |

### 보너스 과제

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| 전역 예외 처리 | O | 404, 409, 로그인 필요를 `main.py`에서 처리 | [설명](#전역-예외-처리), [코드](main.py#L65-L89) |
| 검색과 필터 | O | `status=doing`은 `자료 조사`, `q=발표`는 `발표 자료 만들기` | [기록](#8-상태-필터와-제목-검색), [코드](repositories/task_repository.py#L21-L33) |
| OAuth2 소셜 로그인 | X | 하지 않았습니다. 관련 코드가 없음 | [기록](#15-구조-확인) |
| 비밀번호 해싱과 회원가입 | O | `/signup`으로 가입, DB에는 `$2b$12$` 해시 | [기록](#13-비밀번호-해시), [코드](auth/security.py#L7-L15) |
| 외부 배포 | X | 하지 않았습니다. 외부에서 접속할 URL이 없음 | [한계](#그-밖의-한계) |

## 과제 목표별 설명

| 과제 목표 | 한 문장 답 | 자세히 |
| --- | --- | --- |
| `Depends` 기반 인증과 인가의 처리 흐름 | `require_user`가 쿠키의 회원 번호로 누구인지 확인해 넘기면, 저장소가 그 회원의 데이터만 꺼냅니다. | [흐름](#인증-흐름), [인가](#인증과-인가) |
| 로그인하지 않은 요청이 왜, 어디에서 차단되는지 | 쿠키에 회원 번호가 없으면 `require_user`가 함수 실행 전에 막고, `main.py`가 로그인 화면으로 보냅니다. | [위치](#depends가-차단하는-위치) |
| 연관관계를 객체 관점에서, 왜 그렇게 매핑했는지 | `project.tasks`와 `task.project`로 서로 오가며, 할 일은 프로젝트의 일부라 함께 지워지게 했습니다. | [관계](#모델과-연관관계), [삭제](#부모-삭제-정책) |
| 상태 변경 로직이 왜 중요하고 어디에 두었는지 | 아무 값이나 저장하면 시작 안 한 일이 완료가 되므로, 허용 규칙을 서비스에 두고 서버가 검사합니다. | [상태](#상태-변경) |
| 전체 구조를 사용자와 개발자 관점에서 | 사용자는 로그인해 만들고 상태를 바꾸며, 요청은 인증, 라우터, 서비스, 저장소를 거쳐 화면이 됩니다. | [구조](#전체-구조) |

## 자주 묻는 질문

### 로그인한 뒤 남의 할 일 주소를 직접 입력하면 어떻게 되나요?

404와 `해당 데이터를 찾을 수 없습니다`가 나오고 DB는 바뀌지 않습니다. `require_user`는 누구인지(인증)만 확인하고, 그 데이터의 주인인지(인가)는 저장소의 `owner_id` 조회 조건이 확인합니다. 403 대신 404를 쓴 것은 그 번호의 데이터가 있다는 사실도 알려 주지 않기 위해서입니다. ([기록](#6-다른-회원의-데이터-접근), [코드](repositories/task_repository.py#L12-L19))

### 버튼을 안 보이게 했는데 왜 서버에서도 검사하나요?

화면의 버튼은 편의일 뿐이고, 요청은 `curl` 같은 도구로 얼마든지 보낼 수 있습니다. 대기 상태에는 `완료(으)로` 버튼이 없지만 `status=done`을 보내면 서비스가 409로 거절합니다. 로그인하지 않고 보낸 POST와 남의 데이터에 보낸 POST도 서버가 막습니다. ([기록](#5-상태-변경-전과-후), [코드](services/task_service.py#L52-L64))

### 비밀번호는 왜 해시로 저장하고, salt는 무엇인가요?

DB가 새어 나가도 원래 비밀번호가 바로 보이지 않게, 되돌릴 수 없는 계산 결과(해시)만 저장합니다. salt는 해시할 때 섞는 임의의 값이라 같은 비밀번호도 결과가 달라지며, 해시 문자열 안에 함께 저장됩니다. 로그인할 때는 `bcrypt.checkpw`가 그 salt로 다시 계산해 비교하고, bcrypt는 일부러 느려서 대량으로 맞혀 보기가 어렵습니다. ([기록](#13-비밀번호-해시), [코드](auth/security.py#L7-L15))

### 쿠키를 도둑맞거나 만료되면 어떻게 되나요?

로그인 상태가 서명된 쿠키에 있어서, 쿠키를 복사한 사람은 비밀번호 없이 그 회원이 됩니다. 로그아웃해도 복사본은 계속 쓸 수 있고, 그 쿠키로 데이터를 바꾸면 새 쿠키가 나와 8시간이 다시 시작됩니다. 만료는 서버가 서명 시각으로 검사하므로 시간이 지난 쿠키는 다시 보내도 거절합니다. 막으려면 HTTPS와 `Secure` 쿠키를 쓰고, 세션을 서버에 저장해 지울 수 있게 해야 합니다. ([기록](#10-로그아웃-쿠키-만료))

### CSRF, 곧 다른 사이트가 내 이름으로 요청을 보내는 공격은 막혀 있나요?

일부만 막혀 있습니다. 쿠키의 `SameSite=lax` 때문에 다른 사이트의 POST에는 쿠키가 실리지 않지만, CSRF 토큰(폼마다 넣어 확인하는 임의의 값)이 없어 같은 컴퓨터의 다른 포트처럼 같은 사이트로 취급되는 요청은 통과합니다. 또 다른 사이트의 POST는 데이터를 못 바꿔도, 차단 안내를 담은 새 쿠키가 로그인 쿠키를 덮어써 로그아웃시킵니다. 막으려면 모든 POST에서 토큰을 확인하고, 거절하는 요청에는 새 세션 쿠키를 주지 않아야 합니다. ([기록](#11-다른-주소에서-보낸-요청), [코드](main.py#L65-L75))

### N+1 문제는 어떻게 피했나요?

N+1은 목록을 한 번 읽은 뒤 항목마다 연관 데이터를 또 조회해 쿼리가 N번 늘어나는 문제입니다. 프로젝트 10개에 할 일이 1개씩 있을 때, 프로젝트의 할 일 수는 `selectinload`로 2번, 할 일의 프로젝트 이름은 `contains_eager`로 1번에 읽었습니다. 기본 지연 로딩이면 각각 11번이었습니다. 다만 페이지 나누기가 없어 목록 자체는 전부 읽습니다. ([기록](#14-n1-쿼리-수), [설명](#n1-문제))

### 모바일 앱용 API로 바꾸면 무엇이 달라지나요?

화면 대신 JSON을 돌려주고, 로그인이 필요하면 303 대신 401을 보내도록 라우터와 `require_user`를 고칩니다. 앱은 보통 토큰을 `Authorization` 헤더에 붙이는데, 자동으로 실리는 쿠키가 아니라 CSRF 걱정이 줄고 브라우저 규칙인 CORS도 해당하지 않습니다. 대신 토큰의 보관, 만료, 폐기를 설계해야 하며, 서비스의 상태 규칙과 저장소의 주인 확인은 그대로 씁니다. ([설명](#ssr을-rest-api와-프런트엔드로-나눈다면))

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

### Python 버전과 패키지

- Python: 3.10 이상 (Linux의 3.10, 3.11, 3.12, 3.13에서 시험 통과)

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
| `/app`과 그 아래의 화면 | 보호 | `/login?next=...`로 303, 로그인 화면에 "로그인이 필요한 화면입니다" 안내. 없는 주소는 404 |
| `/docs`, `/redoc`, `/openapi.json` | 공개 | FastAPI가 기본으로 만드는 API 문서가 표시됨 |

API 문서는 이 서비스의 화면이 아닙니다. 배포한다면 `FastAPI(docs_url=None, redoc_url=None, openapi_url=None)`로 끄는 편이 안전합니다.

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

`routers/project_router.py`와 `task_router.py`는 `APIRouter(prefix="/app", dependencies=[Depends(require_user)])`로 선언했습니다. 그 라우터의 모든 경로는 함수 본문이 실행되기 전에 `require_user`를 거칩니다. 세션에 회원 번호가 없거나 DB에 그 회원이 없으면 `LoginRequired`를 던지고, `main.py`의 `handle_login_required`가 로그인 화면으로 303 응답합니다. 로그인 화면에는 "로그인이 필요한 화면입니다. 먼저 로그인해 주세요."라는 안내가 나옵니다. 업무 서비스와 프로젝트, 할 일 저장소는 호출되지 않습니다.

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

화면을 서버가 그리는 서비스라 세션 쿠키가 단순합니다. 다만 서버에 세션 목록이 없으므로, 로그아웃은 그 브라우저의 쿠키를 지울 뿐입니다. 로그아웃 전에 복사해 둔 쿠키는 만료 전까지 쓸 수 있습니다([기록 10번](#10-로그아웃-쿠키-만료)에서 확인했습니다). 이를 막으려면 세션을 DB나 Redis에 저장하고 쿠키에는 임의의 ID만 두거나, `users`에 세션 버전 칼럼을 두고 로그아웃할 때 올립니다.

쿠키 설정은 `HttpOnly`, `SameSite=lax`, 유효 기간 8시간입니다. 기간은 세션 내용이 마지막으로 바뀐 때(로그인, 안내 문구 표시)부터 셉니다. `lax`는 다른 사이트에서 보낸 POST에 쿠키를 싣지 않아 CSRF를 대부분 막습니다. 별도의 CSRF 토큰은 없어서, 같은 사이트로 취급되는 곳(다른 하위 도메인, localhost의 다른 포트)에서 온 요청은 막지 못합니다. 실제 배포에는 토큰과 HTTPS(`https_only=True`)가 필요합니다.

위의 두 한계는 브라우저와 `curl`로 확인했습니다. 복사한 쿠키는 [10번 기록](#10-로그아웃-쿠키-만료), 다른 주소에서 보낸 요청은 [11번 기록](#11-다른-주소에서-보낸-요청)에 있습니다. 복사한 쿠키로 데이터를 바꾸면 8시간이 다시 시작되고, 다른 사이트의 POST는 데이터를 바꾸지 못해도 로그인을 풉니다.

## 인증과 인가

- 인증: "누구인가"를 확인합니다. 로그인과 `require_user`가 담당합니다.
- 인가: "이 사람이 이 데이터에 손댈 수 있는가"를 확인합니다. 저장소의 `owner_id` 조건이 담당합니다.

`guest`라는 회원은 로그인에 성공했으므로 인증은 통과합니다. 그래도 `demo`의 할 일 주소 `/app/tasks/1`을 열거나 상태 변경을 POST하면 `TaskRepository._owned`의 `Project.owner_id == 로그인한 회원` 조건에 걸려 결과가 없고, 서비스가 `NotFound`를 던져 404가 됩니다. 남의 프로젝트에 할 일을 넣는 요청은 `create_task`가 먼저 프로젝트 소유권을 확인해 막습니다.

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
| 직렬화의 무한 순환 | ORM 객체를 관계까지 따라가며 JSON으로 바꾸면 끝나지 않아 재귀 오류가 남 | ORM 객체를 밖으로 내보내지 않음. `schemas.py`의 `ProjectSummary`, `TaskRead`에는 상대 객체 대신 `task_count`, `project_name` 같은 값만 있음 |
| 스키마끼리의 순환 | `ProjectRead`가 `TaskRead` 목록을, `TaskRead`가 다시 `ProjectRead`를 담으면 같은 문제가 되풀이됨 | 이 앱의 스키마는 서로를 담지 않음. API를 만든다면 할 일 목록은 프로젝트 쪽 스키마에만 넣고, 할 일에는 `project_id`만 넣음 |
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

`GET /logout`처럼 메서드가 맞지 않는 요청(405)은 따로 처리하지 않아 FastAPI의 기본 JSON이 나갑니다([7번 기록](#7-입력-검증과-오류-화면)).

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

세어 본 출력은 [14번 기록](#14-n1-쿼리-수)에 있습니다.

## 실행 기록

번호가 붙은 기록 가운데 17번을 뺀 나머지는 2026-12-24에 Ubuntu 24.04.5 LTS, Python 3.13.18에서 저장소의 코드를 복사해 만들었고, 서버는 8163 포트로 켰습니다. 16번은 3.10, 3.11, 3.12에서도 실행했습니다. 긴 출력은 명령에 적은 `grep`, `sed`, `tail`, `cut`으로 필요한 줄만 남겼습니다. `demo.txt`, `guest.txt`는 각 회원의 쿠키 파일이고, 출력의 쿠키 값은 명령의 `sed`로 `...`로 바꿨습니다.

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

### 1. 설치와 서버 시작

가상환경을 만들어 `requirements.txt`를 설치하고 서버를 켭니다. 켜기 전에는 DB 파일이 없고, 켠 뒤에는 `database.db`가 생깁니다.

```text
$ python3 -m venv .venv
$ source .venv/bin/activate
(.venv) $ python -m pip install -r requirements.txt | tail -n 1
Successfully installed MarkupSafe-3.0.4 annotated-doc-0.0.7 annotated-types-0.8.0 anyio-4.16.0 bcrypt-5.1.0 click-8.5.1 fastapi-0.168.4 h11-0.16.0 idna-3.22 itsdangerous-2.2.0 jinja2-3.1.6 opentelemetry-api-1.46.2 pydantic-2.14.4 pydantic-core-2.50.5 python-multipart-0.0.37 sqlalchemy-2.1.10 starlette-1.11.2 typing-extensions-4.16.0 typing-inspection-0.4.5 uvicorn-0.58.0
(.venv) $ export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
(.venv) $ ls *.db
ls: cannot access '*.db': No such file or directory
(.venv) $ python -m uvicorn main:app --port 8163 > server.log 2>&1 &
[1] 13699
(.venv) $ SERVER=$!; sleep 3
(.venv) $ cat server.log
INFO:     Started server process [13699]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8163 (Press CTRL+C to quit)
(.venv) $ ls *.db
database.db
```

### 2. 로그인 없이 접근하기

비로그인 머리글에는 회원가입과 로그인만 있고, 공개 경로와 API 문서는 200입니다. 보호 주소는 303으로 로그인 화면에 보내며 원래 주소를 `next`에 담습니다. 비로그인 POST도 막혀 프로젝트는 0개이고, 이때 나오는 쿠키에는 안내 문구만 들어 있습니다.

```text
$ curl -s http://localhost:8163/ | sed -n '/<nav>/,/<\/nav>/p' | grep -v '^ *$'
    <nav>
        <a href="/signup">회원가입</a>
        <a class="button" href="/login">로그인</a>
    </nav>
$ for p in / /login /signup /static/style.css /docs /redoc /openapi.json; do curl -s -o /dev/null -w "%{http_code} $p\n" http://localhost:8163$p; done
200 /
200 /login
200 /signup
200 /static/style.css
200 /docs
200 /redoc
200 /openapi.json
$ curl -s -i http://localhost:8163/app/tasks/1 | grep -iE '^(HTTP|location)'
HTTP/1.1 303 See Other
location: /login?next=%2Fapp%2Ftasks%2F1
$ curl -s -L -c anon.txt http://localhost:8163/app/projects/new | grep -E 'class="notice"|<h1>|name="next"'
    <p class="notice">로그인이 필요한 화면입니다. 먼저 로그인해 주세요.</p>
<h1>로그인</h1>
  <input type="hidden" name="next" value="/app/projects/new">
$ curl -s -i --data-urlencode 'name=몰래 만들기' http://localhost:8163/app/projects | grep -iE '^(HTTP|location|set-cookie)' | sed 's/session=[^;]*/session=.../'
HTTP/1.1 303 See Other
location: /login?next=%2Fapp
set-cookie: session=...; path=/; Max-Age=28800; httponly; samesite=lax
$ python -c "import sqlite3; print(sqlite3.connect('database.db').execute('select count(*) from projects').fetchone()[0])"
0
```

### 3. 로그인 실패와 성공

틀린 비밀번호와 없는 아이디는 같은 문구의 401입니다. 성공하면 303과 함께 세션 쿠키가 나오고, 머리글에 이름과 로그아웃 버튼이 생깁니다.

```text
$ curl -s -w '\n%{http_code}\n' -d username=demo -d password=wrong http://localhost:8163/login | grep -E 'class="error"|^[0-9]{3}$'
<p class="error" role="alert">로그인 실패: 아이디 또는 비밀번호가 올바르지 않습니다.</p>
401
$ curl -s -w '\n%{http_code}\n' -d username=nobody -d password=demo1234 http://localhost:8163/login | grep -E 'class="error"|^[0-9]{3}$'
<p class="error" role="alert">로그인 실패: 아이디 또는 비밀번호가 올바르지 않습니다.</p>
401
$ curl -s -i -c demo.txt -d username=demo -d password=demo1234 http://localhost:8163/login | grep -iE '^(HTTP|location|set-cookie)' | sed 's/session=[^;]*/session=.../'
HTTP/1.1 303 See Other
location: /app
set-cookie: session=...; path=/; Max-Age=28800; httponly; samesite=lax
$ curl -s -b demo.txt -c demo.txt http://localhost:8163/app | grep -E '<a |<span|<button|class="notice"|<p>'
    <a class="brand" href="/">프로젝트 할 일 관리</a>
        <a href="/app">내 정보</a>
        <a href="/app/tasks">전체 할 일</a>
        <span>demo님 환영합니다</span>
        <form method="post" action="/logout"><button class="secondary" type="submit">로그아웃</button></form>
    <p class="notice">로그인했습니다.</p>
<p>아이디: <strong>demo</strong></p>
<p>아직 프로젝트가 없습니다. 프로젝트를 만든 뒤 할 일을 추가해 주세요.</p>
<p class="actions"><a class="button" href="/app/projects/new">새 프로젝트</a></p>
```

### 4. 프로젝트와 할 일, 관계 데이터

프로젝트 하나에 할 일 두 개를 넣었습니다. 프로젝트 상세에는 그 할 일 목록이, 내 정보에는 할 일 수 2가, 전체 할 일에는 할 일마다 프로젝트 이름이 함께 나옵니다.

```text
$ curl -s -i -b demo.txt -c demo.txt --data-urlencode 'name=발표 준비' http://localhost:8163/app/projects | grep -iE '^(HTTP|location)'
HTTP/1.1 303 See Other
location: /app/projects/1
$ curl -s -i -b demo.txt -c demo.txt --data-urlencode 'title=자료 조사' -d due_date=2026-12-30 http://localhost:8163/app/projects/1/tasks | grep -iE '^(HTTP|location)'
HTTP/1.1 303 See Other
location: /app/tasks/1
$ curl -s -i -b demo.txt -c demo.txt --data-urlencode 'title=발표 자료 만들기' http://localhost:8163/app/projects/1/tasks | grep -iE '^(HTTP|location)'
HTTP/1.1 303 See Other
location: /app/tasks/2
$ curl -s -b demo.txt -c demo.txt http://localhost:8163/app/projects/1 | grep -E '<h1>|href="/app/tasks/[0-9]+"'
<h1>발표 준비</h1>
      <td><a href="/app/tasks/2">발표 자료 만들기</a></td>
      <td><a href="/app/tasks/1">자료 조사</a></td>
$ curl -s -b demo.txt -c demo.txt http://localhost:8163/app | grep -A1 'href="/app/projects/1"'
      <td><a href="/app/projects/1">발표 준비</a></td>
      <td>2</td>
$ curl -s -b demo.txt -c demo.txt http://localhost:8163/app/tasks | grep -E 'href="/app/(tasks|projects)/[0-9]+"'
      <td><a href="/app/tasks/2">발표 자료 만들기</a></td>
      <td><a href="/app/projects/1">발표 준비</a></td>
      <td><a href="/app/tasks/1">자료 조사</a></td>
      <td><a href="/app/projects/1">발표 준비</a></td>
```

### 5. 상태 변경 전과 후

대기에서는 `진행중(으)로` 버튼만 있습니다. 직접 `status=done`을 보내면 409이고, `doing`은 303입니다. 그 뒤 화면에서 배지, 안내 문구, 버튼이 바뀝니다. `sed`는 HTML의 작은따옴표 표기 `&#39;`를 읽기 쉽게 바꾼 것입니다.

```text
$ curl -s -b demo.txt -c demo.txt http://localhost:8163/app/tasks/1 | grep -E 'class="badge|name="status"'
  <dt>상태</dt><dd><span class="badge todo">대기</span></dd>
  <button type="submit" name="status" value="doing">진행중(으)로</button>
$ curl -s -b demo.txt -c demo.txt -w '\n%{http_code}\n' -d status=done http://localhost:8163/app/tasks/1/status | grep -E '<h1>|<p>상태|^[0-9]{3}$' | sed "s/&#39;/'/g"
<h1>'대기'에서 '완료'(으)로는 바꿀 수 없습니다.</h1>
<p>상태는 바뀌지 않았습니다. 화면을 새로고침한 뒤 다시 시도해 주세요.</p>
409
$ curl -s -i -b demo.txt -c demo.txt -d status=doing http://localhost:8163/app/tasks/1/status | grep -iE '^(HTTP|location)'
HTTP/1.1 303 See Other
location: /app/tasks/1
$ curl -s -b demo.txt -c demo.txt http://localhost:8163/app/tasks/1 | grep -E 'class="notice"|class="badge|name="status"' | sed "s/&#39;/'/g"
    <p class="notice">상태를 '대기'에서 '진행중'(으)로 바꿨습니다.</p>
  <dt>상태</dt><dd><span class="badge doing">진행중</span></dd>
  <button type="submit" name="status" value="done">완료(으)로</button>
  <button type="submit" name="status" value="todo">대기(으)로</button>
$ python -c "import sqlite3; print(sqlite3.connect('database.db').execute('select id, title, status from tasks order by id').fetchall())"
[(1, '자료 조사', 'doing'), (2, '발표 자료 만들기', 'todo')]
```

### 6. 다른 회원의 데이터 접근

`guest`를 만들어 로그인한 뒤 `demo`의 프로젝트 1번과 할 일 1번을 요청합니다. 화면 요청과 POST가 모두 404이고, DB의 이름과 상태는 그대로입니다.

```text
$ curl -s -i -d username=guest -d password=guest-pass-1 -d password_confirm=guest-pass-1 http://localhost:8163/signup | grep -iE '^(HTTP|location)'
HTTP/1.1 303 See Other
location: /login
$ curl -s -i -c guest.txt -d username=guest -d password=guest-pass-1 http://localhost:8163/login | grep -iE '^(HTTP|location)'
HTTP/1.1 303 See Other
location: /app
$ curl -s -b guest.txt -c guest.txt -w '\n%{http_code}\n' http://localhost:8163/app/tasks/1 | grep -E '<h1>|^[0-9]{3}$'
<h1>해당 데이터를 찾을 수 없습니다</h1>
404
$ for p in /app/projects/1 /app/projects/1/edit /app/projects/1/delete /app/projects/1/tasks/new /app/tasks/1/edit /app/tasks/1/delete; do curl -s -b guest.txt -o /dev/null -w "%{http_code} GET  $p\n" http://localhost:8163$p; done
404 GET  /app/projects/1
404 GET  /app/projects/1/edit
404 GET  /app/projects/1/delete
404 GET  /app/projects/1/tasks/new
404 GET  /app/tasks/1/edit
404 GET  /app/tasks/1/delete
$ for p in /app/projects/1/edit /app/projects/1/delete /app/projects/1/tasks /app/tasks/1/edit /app/tasks/1/status /app/tasks/1/delete; do curl -s -b guest.txt -o /dev/null -w "%{http_code} POST $p\n" -d name=x -d title=x -d status=done http://localhost:8163$p; done
404 POST /app/projects/1/edit
404 POST /app/projects/1/delete
404 POST /app/projects/1/tasks
404 POST /app/tasks/1/edit
404 POST /app/tasks/1/status
404 POST /app/tasks/1/delete
$ python -c "import sqlite3; c = sqlite3.connect('database.db'); print(c.execute('select name from projects').fetchall()); print(c.execute('select title, status from tasks order by id').fetchall())"
[('발표 준비',)]
[('자료 조사', 'doing'), ('발표 자료 만들기', 'todo')]
```

### 7. 입력 검증과 오류 화면

빈 제목, 없는 날짜(2월 30일), 규칙에 안 맞는 아이디와 짧은 비밀번호, 이미 있는 아이디는 400이고 저장하지 않습니다(할 일 2개, 회원 2명 그대로). 적은 값은 폼에 남습니다.

```text
$ curl -s -b demo.txt -c demo.txt -w '\n%{http_code}\n' --data-urlencode 'title=   ' -d content=memo http://localhost:8163/app/projects/1/tasks | grep -E 'class="error"|name="content"|^[0-9]{3}$'
<p class="error">입력값을 확인해 주세요. 아직 저장하지 않았습니다.</p>
  <p class="error">제목을 입력해 주세요.</p>
  <textarea id="content" name="content" rows="6">memo</textarea>
400
$ curl -s -b demo.txt -c demo.txt -w '\n%{http_code}\n' -d title=report -d due_date=2026-02-30 http://localhost:8163/app/projects/1/tasks | grep -E 'class="error"|name="due_date"|^[0-9]{3}$'
<p class="error">입력값을 확인해 주세요. 아직 저장하지 않았습니다.</p>
  <input id="due_date" name="due_date" type="text" value="2026-02-30">
  <p class="error">마감일은 2026-12-31 같은 형식의 실제 날짜여야 합니다.</p>
400
$ curl -s -w '\n%{http_code}\n' -d username=a -d password=short -d password_confirm=short http://localhost:8163/signup | grep -E 'class="error"|^[0-9]{3}$'
  <p class="error">아이디는 영문, 숫자, _ 로 3~20자여야 합니다.</p>
  <p class="error">비밀번호는 8자 이상이어야 합니다.</p>
400
$ curl -s -w '\n%{http_code}\n' -d username=demo -d password=another-pass-1 -d password_confirm=another-pass-1 http://localhost:8163/signup | grep -E 'class="error"|^[0-9]{3}$'
  <p class="error">이미 사용 중인 아이디입니다.</p>
400
$ python -c "import sqlite3; c = sqlite3.connect('database.db'); print(c.execute('select count(*) from tasks').fetchone()[0], c.execute('select count(*) from users').fetchone()[0])"
2 2
```

없는 번호와 주소는 모두 같은 404 화면이고, `GET /logout`은 기본 JSON 405입니다.

```text
$ for p in /app/tasks/999 /app/tasks/abc /nothing; do curl -s -b demo.txt -w "\n%{http_code} $p\n" http://localhost:8163$p | grep -E '<h1>|^[0-9]{3} '; done
<h1>해당 데이터를 찾을 수 없습니다</h1>
404 /app/tasks/999
<h1>해당 데이터를 찾을 수 없습니다</h1>
404 /app/tasks/abc
<h1>해당 데이터를 찾을 수 없습니다</h1>
404 /nothing
$ curl -s -w '\n%{http_code}\n' http://localhost:8163/logout
{"detail":"Method Not Allowed"}
405
```

### 8. 상태 필터와 제목 검색

`status`와 `q`는 주소의 쿼리 값입니다. 진행중만 고르면 1건, `발표`를 검색하면 1건이고, 완료인 할 일은 없습니다.

```text
$ curl -s -b demo.txt -c demo.txt 'http://localhost:8163/app/tasks?status=doing' | grep -o '<a href="/app/tasks/[0-9]*">[^<]*</a>'
<a href="/app/tasks/1">자료 조사</a>
$ curl -s -b demo.txt -c demo.txt -G --data-urlencode 'q=발표' http://localhost:8163/app/projects/1 | grep -o '<a href="/app/tasks/[0-9]*">[^<]*</a>'
<a href="/app/tasks/2">발표 자료 만들기</a>
$ curl -s -b demo.txt -c demo.txt 'http://localhost:8163/app/tasks?status=done' | grep '<p>'
  <p>조건에 맞는 할 일이 없습니다.</p>
```

### 9. 부모를 지우면 자식은

할 일 두 개가 든 프로젝트를 지우면 할 일 3번과 4번도 사라집니다.

```text
$ curl -s -i -b demo.txt -c demo.txt --data-urlencode 'name=지울 것' http://localhost:8163/app/projects | grep -iE '^(HTTP|location)'
HTTP/1.1 303 See Other
location: /app/projects/2
$ for t in a b; do curl -s -i -b demo.txt -c demo.txt -d title=$t http://localhost:8163/app/projects/2/tasks | grep -i '^location'; done
location: /app/tasks/3
location: /app/tasks/4
$ curl -s -b demo.txt -c demo.txt http://localhost:8163/app/projects/2/delete | grep '삭제할까요'
<p><strong>지울 것</strong> 프로젝트를 삭제할까요? 안에 있는 할 일 2개도 함께 삭제되며 되돌릴 수 없습니다.</p>
$ python -c "import sqlite3; print(sqlite3.connect('database.db').execute('select id, project_id, title from tasks order by id').fetchall())"
[(1, 1, '자료 조사'), (2, 1, '발표 자료 만들기'), (3, 2, 'a'), (4, 2, 'b')]
$ curl -s -i -b demo.txt -c demo.txt -X POST http://localhost:8163/app/projects/2/delete | grep -iE '^(HTTP|location)'
HTTP/1.1 303 See Other
location: /app
$ python -c "import sqlite3; print(sqlite3.connect('database.db').execute('select id, project_id, title from tasks order by id').fetchall())"
[(1, 1, '자료 조사'), (2, 1, '발표 자료 만들기')]
```

화면에는 회원 삭제 기능이 없어, 임시 DB에서 따로 확인했습니다. ORM으로 회원을 지울 때와 SQL로 프로젝트를 직접 지울 때 모두 자식이 함께 지워집니다.

```text
처음 (회원, 프로젝트, 할 일): (2, 2, 4)
ORM으로 회원 one 삭제 뒤: (1, 1, 2)
SQL로 프로젝트를 직접 삭제 뒤: (1, 0, 0)
```

### 10. 로그아웃, 쿠키, 만료

쿠키의 앞부분은 서명만 되어 있어 읽을 수 있고, 회원 번호를 2로 바꿔 넣으면 서명이 맞지 않아 303입니다. 로그아웃한 브라우저는 303이지만, 로그아웃 전에 복사한 `copied.txt`는 200이고 상태까지 바꾸며 새 쿠키를 받습니다.

```text
$ curl -s -b demo.txt -c demo.txt -o /dev/null http://localhost:8163/app
$ cp demo.txt copied.txt
$ awk '$6 == "session" {print $7}' copied.txt | cut -d. -f1 | base64 -d; echo
{"user_id": 1, "username": "demo"}
$ FAKE=$(python -c 'import base64, sys; body, rest = sys.argv[1].split(".", 1); data = base64.b64decode(body).replace(b"\"user_id\": 1", b"\"user_id\": 2"); print(base64.b64encode(data).decode() + "." + rest)' "$(awk '$6 == "session" {print $7}' copied.txt)")
$ curl -s -o /dev/null -w '%{http_code}\n' -H "Cookie: session=$FAKE" http://localhost:8163/app
303
$ curl -s -i -b demo.txt -c demo.txt -X POST http://localhost:8163/logout | grep -iE '^(HTTP|location)'
HTTP/1.1 303 See Other
location: /login
$ curl -s -b demo.txt -c demo.txt -o /dev/null -w '%{http_code}\n' http://localhost:8163/app
303
$ curl -s -b copied.txt -o /dev/null -w '%{http_code}\n' http://localhost:8163/app
200
$ curl -s -i -b copied.txt -d status=todo http://localhost:8163/app/tasks/1/status | grep -iE '^(HTTP|location|set-cookie)' | sed 's/session=[^;]*/session=.../'
HTTP/1.1 303 See Other
location: /app/tasks/1
set-cookie: session=...; path=/; Max-Age=28800; httponly; samesite=lax
```

만료는 8시간을 기다리는 대신, 코드를 따로 복사해 `max_age`를 3초로 바꿔 확인했습니다(저장소 코드는 그대로입니다). 6초 뒤에는 같은 쿠키를 직접 실어 보내도 로그인 화면으로 보냅니다.

```text
$ grep -n 'max_age' main.py
40:    SessionMiddleware, secret_key=SECRET_KEY, same_site="lax", max_age=8 * 60 * 60
$ sed -i 's/max_age=8 \* 60 \* 60/max_age=3/' main.py
$ grep -n 'max_age' main.py
40:    SessionMiddleware, secret_key=SECRET_KEY, same_site="lax", max_age=3
$ python -m uvicorn main:app --port 8163 > server.log 2>&1 &
[1] 15256
$ SERVER=$!; sleep 3
$ curl -s -i -c demo.txt -d username=demo -d password=demo1234 http://localhost:8163/login | grep -iE '^(HTTP|set-cookie)' | sed 's/session=[^;]*/session=.../'
HTTP/1.1 303 See Other
set-cookie: session=...; path=/; Max-Age=3; httponly; samesite=lax
$ COOKIE=$(awk '$6 == "session" {print $7}' demo.txt)
$ curl -s -o /dev/null -w '%{http_code}\n' -H "Cookie: session=$COOKIE" http://localhost:8163/app
200
$ sleep 6
$ curl -s -i -H "Cookie: session=$COOKIE" http://localhost:8163/app | grep -iE '^(HTTP|location)'
HTTP/1.1 303 See Other
location: /login?next=%2Fapp
$ kill $SERVER; sleep 2
[1]+  Terminated              python -m uvicorn main:app --port 8163 > server.log 2>&1
```

### 11. 다른 주소에서 보낸 요청

창 없이 실행한 Chrome에서 로그인한 뒤, 다른 주소의 페이지가 상태 변경 폼을 자동으로 보내게 했습니다. 8199 포트에는 서버가 없고, 브라우저 자동화 도구 Playwright가 그 페이지를 만들어 주었습니다. Playwright는 확인에만 썼고 앱의 의존성이 아닙니다.

```text
브라우저: Chrome 159.0.8154.112
다른 사이트 http://127.0.0.1:8199: 도착 /login?next=%2Fapp, 상태 전 todo, 후 todo, 로그인 풀림
같은 사이트의 다른 포트 http://localhost:8199: 도착 /app/tasks/1, 상태 전 todo, 후 doing, 로그인 유지됨
```

다른 사이트의 요청에는 쿠키가 실리지 않아 상태는 그대로지만 로그인이 풀렸습니다. 다른 포트는 같은 사이트로 취급되어 쿠키가 실렸고 상태가 바뀌었습니다.

### 12. 서버를 껐다 켜기

서버를 끄면 응답이 없습니다(`000`). 같은 `SECRET_KEY`로 다시 켜면 데이터와 로그인이 유지되고, 키를 새로 만들어 켜면 로그인이 풀립니다(303).

```text
$ export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
$ python -m uvicorn main:app --port 8163 > server.log 2>&1 &
[1] 15023
$ SERVER=$!; sleep 3
$ curl -s -i -c demo.txt -d username=demo -d password=demo1234 http://localhost:8163/login | grep -iE '^(HTTP|location)'
HTTP/1.1 303 See Other
location: /app
$ kill $SERVER; sleep 2
[1]+  Terminated              python -m uvicorn main:app --port 8163 > server.log 2>&1
$ curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8163/app
000
$ python -m uvicorn main:app --port 8163 > server.log 2>&1 &
[1] 15106
$ SERVER=$!; sleep 3
$ curl -s -b demo.txt -w '\n%{http_code}\n' http://localhost:8163/app/projects/1 | grep -E '<h1>|href="/app/tasks/[0-9]+"|^[0-9]{3}$'
<h1>발표 준비</h1>
      <td><a href="/app/tasks/2">발표 자료 만들기</a></td>
      <td><a href="/app/tasks/1">자료 조사</a></td>
200
$ kill $SERVER; sleep 2
[1]+  Terminated              python -m uvicorn main:app --port 8163 > server.log 2>&1
$ export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
$ python -m uvicorn main:app --port 8163 > server.log 2>&1 &
[1] 15156
$ SERVER=$!; sleep 3
$ curl -s -b demo.txt -o /dev/null -w '%{http_code}\n' http://localhost:8163/app
303
$ kill $SERVER; sleep 2
[1]+  Terminated              python -m uvicorn main:app --port 8163 > server.log 2>&1
```

### 13. 비밀번호 해시

DB에는 원문 대신 해시가 있습니다. 앞 29자(방식, 비용, salt)만 출력했습니다. 같은 비밀번호를 두 번 해시하면 값이 다르지만 둘 다 확인에 성공합니다. 마지막 줄은 순서대로 두 값이 같은지, 첫째 확인, 둘째 확인, 틀린 비밀번호 확인입니다.

```text
$ python -c "import sqlite3; [print(row) for row in sqlite3.connect('database.db').execute('select username, substr(password_hash, 1, 29) from users')]"
('demo', '$2b$12$OYVfz2mFUM8h/uTsvc1Tre')
('guest', '$2b$12$q9bBdxW4z77e2SqvmloJcu')
$ python -c "from auth.security import hash_password as h, verify_password as v; a, b = h('same-pass-1'), h('same-pass-1'); print(a[:29]); print(b[:29]); print(a == b, v('same-pass-1', a), v('same-pass-1', b), v('wrong-pass', a))"
$2b$12$xH68mLWiu2nYvGgbDd/sWu
$2b$12$DP0/5mSuMd4GTBJBOioDHO
False True True False
```

### 14. N+1 쿼리 수

프로젝트 10개에 할 일이 1개씩 든 임시 DB에서 SQL 실행 횟수를 셌습니다. 들여 쓴 두 줄은 `selectinload`가 보낸 두 쿼리의 `FROM` 뒤 부분입니다.

```text
할 일 수, 지연 로딩: 10건, SQL 11번
할 일 수, selectinload: 10건, SQL 2번
    projects WHERE projects.owner_id = ? ORDER BY projects.id DESC
    tasks WHERE tasks.project_id IN (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
프로젝트 이름, 지연 로딩: 10건, SQL 11번
프로젝트 이름, contains_eager: 10건, SQL 1번
```

### 15. 구조 확인

역할별 폴더, 큰 파일의 줄 수, 보호 라우터, DB 코드의 위치를 확인합니다. `exit=1`은 검색에 걸린 것이 없다는 뜻입니다. 마지막 검색은 소셜 로그인(`OAuth`)과 N:M 중간 테이블(`secondary=`)이 없음을 보여 줍니다.

```text
$ ls -d */ | grep -v __pycache__ | paste -sd' '
auth/ docs/ models/ repositories/ routers/ services/ static/ templates/ tests/
$ wc -l auth/*.py routers/*.py services/*.py repositories/*.py models/*.py | sort -n | tail -n 5
   76 services/task_service.py
   78 routers/auth_router.py
  138 routers/project_router.py
  175 routers/task_router.py
  877 total
$ grep -n 'APIRouter(' routers/*.py
routers/auth_router.py:12:router = APIRouter()
routers/home_router.py:7:router = APIRouter()
routers/project_router.py:15:router = APIRouter(prefix="/app", dependencies=[Depends(require_user)])
routers/task_router.py:14:router = APIRouter(prefix="/app", dependencies=[Depends(require_user)])
$ grep -rnE '\bdb\.|select\(' --include=*.py routers services auth; echo "exit=$?"
exit=1
$ grep -rlE '\bdb\.|select\(' --include=*.py repositories
repositories/project_repository.py
repositories/task_repository.py
repositories/user_repository.py
$ grep -rnE '^(from|import) (fastapi|starlette)' --include=*.py services repositories models; echo "exit=$?"
exit=1
$ grep -rhoE '"[a-z_/]+\.html"' main.py routers | sort -u | paste -sd' '
"auth/login.html" "auth/signup.html" "error.html" "home.html" "projects/delete.html" "projects/detail.html" "projects/form.html" "projects/me.html" "tasks/delete.html" "tasks/detail.html" "tasks/form.html" "tasks/list.html"
$ grep -rnE 'secondary=|oauth|OAuth' --include=*.py .  --exclude-dir='.venv*'; echo "exit=$?"
exit=1
```

### 16. 자동 시험

시험은 임시 DB로 실제 서버를 띄우고 HTTP 요청을 보냅니다. 코드는 [tests/test_app.py](tests/test_app.py)에 있습니다.

| 시험 | 확인하는 것 |
| --- | --- |
| `test_public_and_protected` | 공개 경로 200, 보호 경로 303, 비로그인 POST는 저장 안 함 |
| `test_login_failure_success_and_logout` | 실패 401, 성공 303, 쿠키 속성, 로그아웃 |
| `test_next_allows_only_internal_paths` | `next`에 외부 주소를 넣으면 `/app` |
| `test_signup_and_password_hash` | 가입 검증, 중복 아이디 거절, 해시 저장 |
| `test_project_and_task_crud` | 등록, 조회, 관계 출력, 수정, 삭제 |
| `test_validation_does_not_save` | 잘못된 입력은 400, 저장 안 함 |
| `test_status_transitions` | 허용과 거절 전이, DB의 값 |
| `test_filters_and_search` | 상태 필터, `%`와 `_`를 글자로 검색 |
| `test_other_users_data_is_404` | 남의 데이터는 404, DB 그대로 |
| `test_project_delete_cascades` | 삭제 전 개수 안내, 할 일 함께 삭제 |
| `test_missing_pages` | 없는 번호와 주소는 404 |
| `test_tampered_cookie_is_rejected` | 바꾼 쿠키는 거절 |
| `test_restart` | 재시작 뒤 데이터 유지, 키에 따른 로그인 유지 |

시험 이름 13줄은 빼고 결과 부분을 옮겼습니다.

```text
$ python -m unittest -v
----------------------------------------------------------------------
Ran 13 tests in 29.443s

OK
$ for v in 3.10 3.11 3.12; do python$v -m venv .venv$v && .venv$v/bin/python -m pip install -q -r requirements.txt && .venv$v/bin/python --version && .venv$v/bin/python -m unittest 2>&1 | tail -n 3; done
Python 3.10.20
Ran 13 tests in 31.212s

OK
Python 3.11.18
Ran 13 tests in 32.036s

OK
Python 3.12.3
Ran 13 tests in 32.441s

OK
```

### 17. 8000번 포트의 요청과 서버 로그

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
    allow_origins=["https://app.example.com"],  # 허용할 주소를 직접 적음. "*"는 모든 사이트에 열림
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

Starlette는 `"*"`와 `allow_credentials=True`를 함께 쓰면 요청한 출처를 그대로 허용합니다. 오류 없이 모든 사이트에 열리므로 허용할 주소를 직접 적어야 합니다.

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
- CSRF 토큰이 없습니다. 다른 사이트의 POST는 로그인을 풀 수 있고, 같은 사이트의 요청은 데이터를 바꿀 수 있습니다.
- 로그아웃 전에 복사된 쿠키 하나만 골라 끊을 수 없습니다. 모두 끊으려면 `SECRET_KEY`를 바꿔야 합니다.
