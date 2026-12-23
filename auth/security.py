# bcrypt 비밀번호 해시. 해시마다 임의의 salt가 들어가 같은 비밀번호도 결과가 다릅니다.
import bcrypt

from schemas import PASSWORD_MAX_BYTES


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    # bcrypt 5는 72바이트가 넘으면 예외를 내므로 "틀림"으로 처리합니다.
    if len(password.encode()) > PASSWORD_MAX_BYTES:
        return False
    return bcrypt.checkpw(password.encode(), password_hash.encode())
