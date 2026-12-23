# DB 연결 설정: 엔진, 세션, ORM 기본 클래스
import os
from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# 어느 폴더에서 실행해도 DB 파일은 프로젝트 폴더에 생깁니다.
# 테스트는 환경 변수 DATABASE_URL로 임시 DB를 지정합니다.
BASE_DIR = Path(__file__).resolve().parent
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'database.db'}")

# SQLite 연결은 기본적으로 만든 스레드에서만 쓸 수 있습니다.
# FastAPI는 요청 하나를 여러 작업 스레드에 나눠 실행할 수 있어 이 검사를 끕니다.
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


# SQLite는 연결할 때마다 켜 주지 않으면 외래 키 제약을 검사하지 않습니다.
@event.listens_for(engine, "connect")
def enable_foreign_keys(connection, record):
    connection.execute("PRAGMA foreign_keys=ON")


class Base(DeclarativeBase):
    pass


# 요청마다 세션을 하나 열고, 응답이 끝나면 닫습니다. 라우터 쪽에서 Depends로 주입받습니다.
def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session
