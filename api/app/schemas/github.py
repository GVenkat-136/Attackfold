import uuid
from datetime import datetime

from pydantic import BaseModel


class ConnectRequest(BaseModel):
    # True to add the app to another account, not one that already has it.
    install: bool = False


class Redirect(BaseModel):
    url: str


class Connection(BaseModel):
    id: uuid.UUID
    account: str
    repository_count: int
    updated_at: datetime


class GitHubStatus(BaseModel):
    configured: bool
    connections: list[Connection]


class AccountChoice(BaseModel):
    installation_id: int
    account: str
    repository_count: int


class Choice(BaseModel):
    installation_id: int


class RepositoryOption(BaseModel):
    name: str
    private: bool
    url: str
