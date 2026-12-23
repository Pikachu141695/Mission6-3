# Pydantic 검증 오류를 화면에 보여 주기 쉬운 형태로 바꿉니다.
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from errors import InvalidForm

# SQLite 정수의 최댓값. 이보다 큰 번호를 조회하면 오류가 나므로 미리 거릅니다.
MAX_ID = 2**63 - 1

Form = TypeVar("Form", bound=BaseModel)


def validate(schema: type[Form], data: dict) -> Form:
    try:
        return schema.model_validate(data)
    except ValidationError as error:
        raise InvalidForm(
            {
                str(item["loc"][0]): item["msg"].removeprefix("Value error, ")
                for item in error.errors()
            }
        ) from None
