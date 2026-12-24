from alembic import command
from sqlalchemy import Engine, inspect

from conftest import alembic_config


def test_migrations_apply_roll_back_and_apply_again(engine: Engine, database_url: str) -> None:
    config = alembic_config(database_url)
    engine.dispose()
    command.downgrade(config, "base")
    assert inspect(engine).get_table_names() == ["alembic_version"]
    command.upgrade(config, "head")
    assert "users" in inspect(engine).get_table_names()
    # Fails if a model changed without a migration.
    command.check(config)
