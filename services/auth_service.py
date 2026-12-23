# 서비스: 회원가입, 로그인 확인, 연습용 계정 생성
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from auth.security import hash_password, verify_password
from errors import InvalidForm
from models import User
from repositories.user_repository import UserRepository
from schemas import SignupForm
from services.validation import validate

# 연습용 계정입니다. 실제 서비스에서는 이런 고정 계정을 두면 안 됩니다.
DEMO_USERNAME = "demo"
DEMO_PASSWORD = "demo1234"

# 없는 아이디일 때도 같은 시간의 해시 계산을 해서, 응답 시간으로 아이디를 알아내기 어렵게 합니다.
DUMMY_HASH = hash_password("dummy-password")
DUPLICATE_MESSAGE = "이미 사용 중인 아이디입니다."


class AuthService:
    def __init__(self, db: Session):
        self.users = UserRepository(db)

    def authenticate(self, username: str, password: str) -> User | None:
        user = self.users.find_by_username(username.strip().lower())
        matched = verify_password(password, user.password_hash if user else DUMMY_HASH)
        return user if user and matched else None

    def signup(self, username: str, password: str, password_confirm: str) -> User:
        form = validate(SignupForm, {"username": username, "password": password})
        if password != password_confirm:
            raise InvalidForm({"password_confirm": "비밀번호 확인이 일치하지 않습니다."})
        if self.users.find_by_username(form.username):
            raise InvalidForm({"username": DUPLICATE_MESSAGE})
        try:
            return self.users.add(
                User(username=form.username, password_hash=hash_password(form.password))
            )
        except IntegrityError:
            # 위의 확인과 저장 사이에 같은 아이디가 가입한 경우. DB의 unique 제약이 막아 줍니다.
            raise InvalidForm({"username": DUPLICATE_MESSAGE}) from None

    def ensure_demo_user(self) -> None:
        if not self.users.find_by_username(DEMO_USERNAME):
            self.signup(DEMO_USERNAME, DEMO_PASSWORD, DEMO_PASSWORD)
