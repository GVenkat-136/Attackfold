import unicodedata
from typing import Annotated

from pydantic import AfterValidator, BaseModel, StringConstraints


def no_control_characters(value: str) -> str:
    """Postgres refuses NUL, and other control characters have no place in a name."""
    if any(unicodedata.category(char) == "Cc" for char in value):
        raise ValueError("Names cannot contain control characters.")
    return value


Name = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
    AfterValidator(no_control_characters),
]


class NameRequest(BaseModel):
    name: Name
