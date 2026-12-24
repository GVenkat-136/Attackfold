from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from app.core.settings import get_settings


@lru_cache
def get_engine() -> Engine:
    url = get_settings().database_url
    if url is None:
        raise RuntimeError("DATABASE_URL is not set in .env")
    # hide_parameters keeps emails and token hashes out of error messages.
    return create_engine(url.get_secret_value(), pool_pre_ping=True, hide_parameters=True)


def get_db() -> Iterator[Session]:
    with Session(get_engine(), expire_on_commit=False) as db:
        yield db
