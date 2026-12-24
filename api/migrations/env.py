from alembic import context
from sqlalchemy import create_engine

from app.core.settings import get_settings
from app.models import Base


def database_url() -> str:
    override = context.config.attributes.get("database_url")
    if override:
        return str(override)
    url = get_settings().database_url
    if url is None:
        raise RuntimeError("DATABASE_URL is not set in .env")
    return url.get_secret_value()


engine = create_engine(database_url())
with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
