# 실제 uvicorn 서버를 띄우고 표준 라이브러리로 요청을 보내는 시험
import http.cookiejar
import os
import re
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOT_FOUND = "해당 데이터를 찾을 수 없습니다"
PASSWORD = "practice-pass-1"


# 리다이렉트를 따라가지 않아야 303 응답 자체를 확인할 수 있습니다.
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


# 브라우저 한 개에 해당합니다. 쿠키를 따로 보관합니다.
class Client:
    def __init__(self, base):
        self.base = base
        self.jar = http.cookiejar.CookieJar()
        # 시스템 프록시 설정을 무시하고 로컬 서버에 직접 접속합니다.
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            urllib.request.HTTPCookieProcessor(self.jar),
            NoRedirect,
        )

    # (상태 코드, 본문, 헤더)를 돌려줍니다. data를 주면 POST입니다.
    def request(self, path, data=None):
        body = urllib.parse.urlencode(data).encode() if data is not None else None
        try:
            with self.opener.open(self.base + path, data=body, timeout=15) as response:
                return response.status, response.read().decode(), response.headers
        except urllib.error.HTTPError as error:
            with error:
                return error.code, error.read().decode(), error.headers

    def get(self, path):
        return self.request(path)[1]


class ServerTest(unittest.TestCase):
    # 임시 DB를 쓰므로 내 database.db는 건드리지 않습니다.
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.db_path = Path(self.folder.name) / "test.db"
        self.start_server()
        self.addCleanup(self.stop_server)

    def start_server(self, secret=None):
        port = free_port()
        self.base = f"http://127.0.0.1:{port}"
        env = {**os.environ, "DATABASE_URL": f"sqlite:///{self.db_path}"}
        env.pop("SECRET_KEY", None)
        if secret:
            env["SECRET_KEY"] = secret
        self.server = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--port", str(port), "--log-level", "warning"],
            cwd=ROOT,
            env=env,
        )
        for _ in range(150):
            try:
                Client(self.base).request("/")
                return
            except urllib.error.URLError:
                time.sleep(0.1)
        self.stop_server()
        self.fail("서버가 시작되지 않았습니다.")

    def stop_server(self):
        self.server.terminate()
        self.server.wait(timeout=10)

    def query(self, sql):
        connection = sqlite3.connect(self.db_path)
        try:
            return connection.execute(sql).fetchall()
        finally:
            connection.close()

    # 303 응답인지 확인하고 이동할 주소를 돌려줍니다.
    def post_redirect(self, client, path, data):
        status, _, headers = client.request(path, data)
        self.assertEqual(status, 303, path)
        return headers["Location"]

    def login(self, username="demo", password="demo1234"):
        client = Client(self.base)
        self.post_redirect(client, "/login", {"username": username, "password": password})
        return client

    def new_user(self, username):
        client = Client(self.base)
        self.post_redirect(
            client,
            "/signup",
            {"username": username, "password": PASSWORD, "password_confirm": PASSWORD},
        )
        return self.login(username, PASSWORD)

    def new_project(self, client, name="발표 준비"):
        return self.post_redirect(client, "/app/projects", {"name": name})

    def new_task(self, client, project, title="자료 조사", **fields):
        return self.post_redirect(client, project + "/tasks", {"title": title, **fields})

    def test_public_and_protected(self):
        anonymous = Client(self.base)
        for path in ("/", "/login", "/signup", "/static/style.css"):
            self.assertEqual(anonymous.request(path)[0], 200, path)
        self.assertIn('href="/login">로그인</a>', anonymous.get("/"))

        protected = ("/app", "/app/tasks", "/app/projects/new", "/app/projects/1", "/app/tasks/1")
        for path in protected:
            status, _, headers = anonymous.request(path)
            self.assertEqual(status, 303, path)
            self.assertEqual(headers["Location"], "/login?next=" + urllib.parse.quote(path, safe=""))
        # POST는 다시 GET으로 열 수 없으므로 next를 /app으로 둡니다.
        for path in ("/app/projects", "/app/tasks/1/status", "/app/projects/1/delete"):
            self.assertEqual(
                self.post_redirect(anonymous, path, {"name": "x"}), "/login?next=%2Fapp", path
            )
        self.assertEqual(self.query("SELECT count(*) FROM projects"), [(0,)])
        # 차단된 이유를 로그인 화면에서 알려 줍니다.
        self.assertIn("로그인이 필요한 화면입니다", anonymous.get("/login"))

    def test_login_failure_success_and_logout(self):
        client = Client(self.base)
        for username, password in (("demo", "wrong"), ("nobody", "demo1234"), ("demo", "a" * 200)):
            status, body, _ = client.request("/login", {"username": username, "password": password})
            self.assertEqual(status, 401)
            self.assertIn("로그인 실패", body)
        self.assertEqual(client.request("/app")[0], 303)

        status, _, headers = client.request("/login", {"username": "demo", "password": "demo1234"})
        self.assertEqual((status, headers["Location"]), (303, "/app"))
        cookie = headers["Set-Cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertIn("samesite=lax", cookie)

        status, body, headers = client.request("/app")
        self.assertEqual(status, 200)
        self.assertIn("demo님 환영합니다", body)
        self.assertIn("로그인했습니다", body)
        self.assertNotIn("로그인했습니다", client.get("/app"))  # 안내는 한 번만
        self.assertEqual(headers["Cache-Control"], "no-store")

        self.assertEqual(client.request("/logout")[0], 405)  # GET 링크로는 로그아웃되지 않음
        self.assertEqual(self.post_redirect(client, "/logout", {}), "/login")
        self.assertIn("로그아웃했습니다", client.get("/login"))
        self.assertEqual(client.request("/app")[0], 303)

    def test_next_allows_only_internal_paths(self):
        cases = {
            "/app/tasks?status=done": "/app/tasks?status=done",
            "https://evil.example": "/app",
            "//evil.example": "/app",
            "/\\evil.example": "/app",
            "\\\\evil.example": "/app",
            "javascript:alert(1)": "/app",
            "/\t/evil.example": "/app",
            "evil.example": "/app",
            "": "/app",
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                data = {"username": "demo", "password": "demo1234", "next": value}
                self.assertEqual(self.post_redirect(Client(self.base), "/login", data), expected)
        body = Client(self.base).get("/login?next=//evil.example")
        self.assertIn('name="next" value="/app"', body)

    def test_signup_and_password_hash(self):
        client = Client(self.base)

        def signup(username, password, confirm=None):
            data = {"username": username, "password": password, "password_confirm": confirm or password}
            return client.request("/signup", data)

        for args, message in (
            (("a", PASSWORD), "3~20자"),
            (("tester", "short"), "8자 이상"),
            (("tester", "가" * 30), "너무 깁니다"),
            (("tester", PASSWORD, "different-pass"), "일치하지 않습니다"),
            (("Demo", PASSWORD), "이미 사용 중"),
        ):
            with self.subTest(message=message):
                status, body, _ = signup(*args)
                self.assertEqual(status, 400)
                self.assertIn(message, body)
        self.assertEqual(self.query("SELECT count(*) FROM users"), [(1,)])

        self.assertEqual(signup("tester", PASSWORD)[0], 303)
        hashes = [row[0] for row in self.query("SELECT password_hash FROM users")]
        for value in hashes:
            self.assertTrue(value.startswith("$2b$"))
            self.assertNotIn(PASSWORD, value)

    def test_project_and_task_crud(self):
        client = self.login()
        project = self.new_project(client)
        self.assertRegex(project, r"^/app/projects/\d+$")
        task = self.new_task(client, project, content="1장\r\n2장", due_date="2026-12-31")
        body = client.get(task)
        for text in ("할 일을 등록했습니다", "자료 조사", "1장\n2장", "2026-12-31", "대기", "발표 준비"):
            self.assertIn(text, body)
        self.assertIn("자료 조사", client.get(project))
        self.assertIn('<a href="/app/projects/1">발표 준비</a>', client.get("/app/tasks"))
        self.assertIn("<td>1</td>", client.get("/app"))  # 할 일 수

        self.assertIn('value="자료 조사"', client.get(task + "/edit"))
        self.assertEqual(self.post_redirect(client, task + "/edit", {"title": "새 제목"}), task)
        self.assertIn("새 제목", client.get(task))
        self.assertEqual(self.post_redirect(client, project + "/edit", {"name": "새 이름"}), project)
        self.assertIn("새 이름", client.get(project))

        self.assertEqual(client.request(task + "/delete")[0], 200)
        self.assertEqual(self.post_redirect(client, task + "/delete", {}), project)
        self.assertEqual(client.request(task)[0], 404)

    def test_validation_does_not_save(self):
        client = self.login()
        for path, data in (
            ("/app/projects", {"name": "  "}),
            ("/app/projects", {"name": "n", "description": "a" * 2001}),
        ):
            self.assertEqual(client.request(path, data)[0], 400)
        self.assertEqual(self.query("SELECT count(*) FROM projects"), [(0,)])
        project = self.new_project(client)
        for data in ({"title": "", "content": "남는 내용"}, {"title": "t", "due_date": "2026-02-30"}):
            status, body, _ = client.request(project + "/tasks", data)
            self.assertEqual(status, 400)
            self.assertIn(data.get("content") or 'value="2026-02-30"', body)
        self.assertEqual(self.query("SELECT count(*) FROM tasks"), [(0,)])

    def test_status_transitions(self):
        client = self.login()
        task = self.new_task(client, self.new_project(client))

        def change(value):
            return client.request(task + "/status", {"status": value})[0]

        def stored():
            return self.query("SELECT status FROM tasks")[0][0]

        for value in ("done", "todo", "nonsense", ""):  # 대기에서 거부되는 값
            self.assertEqual(change(value), 409, value)
            self.assertEqual(stored(), "todo")
        for value in ("doing", "todo", "doing", "done", "doing"):
            self.assertEqual(change(value), 303, value)
            self.assertEqual(stored(), value)
        self.assertIn("상태를 &#39;완료&#39;에서 &#39;진행중&#39;", client.get(task))
        change("done")
        self.assertEqual(change("todo"), 409)  # 완료에서 대기로 바로 갈 수 없음

    def test_filters_and_search(self):
        client = self.login()
        project = self.new_project(client)
        for title in ("할인 50% 확인", "file_name 정리", "그냥 메모"):
            self.new_task(client, project, title)
        client.request("/app/tasks/3/status", {"status": "doing"})

        def titles(base, **params):
            body = client.get(base + "?" + urllib.parse.urlencode(params))
            return set(re.findall(r'<a href="/app/tasks/\d+">(.*?)</a>', body))

        for base in (project, "/app/tasks"):
            self.assertEqual(titles(base, q="%"), {"할인 50% 확인"})
            self.assertEqual(titles(base, q="_"), {"file_name 정리"})
            self.assertEqual(titles(base, status="doing"), {"그냥 메모"})
            self.assertEqual(titles(base, status="doing", q="file"), set())
            self.assertEqual(len(titles(base, status="wrong")), 3)

    def test_other_users_data_is_404(self):
        owner = self.login()
        project = self.new_project(owner, "비밀 프로젝트")
        task = self.new_task(owner, project, "비밀 할 일")
        other = self.new_user("intruder")

        for path in (project, project + "/edit", project + "/delete", project + "/tasks/new",
                     task, task + "/edit", task + "/delete"):
            status, body, _ = other.request(path)
            self.assertEqual(status, 404, path)
            self.assertIn(NOT_FOUND, body)
            self.assertNotIn("비밀", body)
        for path, data in (
            (project + "/edit", {"name": "바뀜"}),
            (project + "/delete", {}),
            (project + "/tasks", {"title": "끼워 넣기"}),
            (task + "/edit", {"title": "바뀜"}),
            (task + "/status", {"status": "doing"}),
            (task + "/delete", {}),
        ):
            self.assertEqual(other.request(path, data)[0], 404, path)
        self.assertNotIn("비밀", other.get("/app"))
        self.assertNotIn("비밀", other.get("/app/tasks"))
        self.assertEqual(self.query("SELECT name FROM projects"), [("비밀 프로젝트",)])
        self.assertEqual(self.query("SELECT title, status FROM tasks"), [("비밀 할 일", "todo")])

    def test_project_delete_cascades(self):
        client = self.login()
        first = self.new_project(client, "지울 것")
        second = self.new_project(client, "남길 것")
        self.new_task(client, first, "a")
        self.new_task(client, first, "b")
        self.new_task(client, second, "c")
        self.assertIn("할 일 2개", client.get(first + "/delete"))
        self.assertEqual(self.post_redirect(client, first + "/delete", {}), "/app")
        self.assertEqual(self.query("SELECT title FROM tasks"), [("c",)])
        self.assertEqual(client.request("/app/tasks/1")[0], 404)

    def test_missing_pages(self):
        client = self.login()
        for path in ("/app/projects/999", "/app/tasks/999", "/app/tasks/0", "/app/tasks/abc",
                     "/app/tasks/99999999999999999999", "/nothing"):
            status, body, _ = client.request(path)
            self.assertEqual(status, 404, path)
            self.assertIn(NOT_FOUND, body)

    def test_tampered_cookie_is_rejected(self):
        client = self.login()
        cookie = next(iter(client.jar))
        cookie.value = ("A" if cookie.value[0] != "A" else "B") + cookie.value[1:]
        self.assertEqual(client.request("/app")[0], 303)

    # 데이터는 남고, 로그인 유지는 SECRET_KEY를 고정했는지에 따라 달라집니다.
    def test_restart(self):
        for secret, expected in ((None, 303), ("test-only-fixed-key", 200)):
            with self.subTest(secret=secret):
                self.stop_server()
                self.start_server(secret)
                client = self.login()
                self.new_project(client, "남는 프로젝트")
                cookies = list(client.jar)
                self.stop_server()
                self.start_server(secret)
                again = Client(self.base)
                for cookie in cookies:
                    again.jar.set_cookie(cookie)
                self.assertEqual(again.request("/app")[0], expected)
                self.assertIn("남는 프로젝트", self.login().get("/app"))


if __name__ == "__main__":
    unittest.main()
