from functools import lru_cache

from sqlalchemy import Engine, create_engine

from workers.settings import get_settings


@lru_cache
def get_engine() -> Engine:
    url = get_settings().database_url
    if url is None:
        raise RuntimeError("DATABASE_URL is not set in .env")
    return create_engine(url.get_secret_value(), pool_pre_ping=True, hide_parameters=True)
