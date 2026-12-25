from pydantic import BaseModel, Field


class BranchRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


class Branches(BaseModel):
    branches: list[str]
    # False until the list has been read at least once.
    listed: bool
    is_listing: bool
    error: str | None
