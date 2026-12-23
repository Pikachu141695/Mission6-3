# 서비스가 던지는 예외. 화면과 상태 코드는 main.py의 전역 처리기가 정합니다.
class AppError(Exception):
    status_code = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFound(AppError):
    """없는 데이터이거나 다른 회원의 데이터"""

    status_code = 404

    def __init__(self):
        super().__init__("해당 데이터를 찾을 수 없습니다")


class InvalidTransition(AppError):
    """허용하지 않는 상태 변경"""

    status_code = 409


class InvalidForm(AppError):
    """입력값 검증 실패. errors는 {필드 이름: 안내 문구}입니다."""

    def __init__(self, errors: dict[str, str]):
        super().__init__("입력값을 확인해 주세요.")
        self.errors = errors
