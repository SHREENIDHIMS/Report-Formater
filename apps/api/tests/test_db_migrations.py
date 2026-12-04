from alembic import command
from db_support import alembic_config


def test_migrations_reverse_and_reapply_cleanly(migrated_url: str) -> None:
    config = alembic_config(migrated_url)
    command.downgrade(config, "base")
    command.upgrade(config, "head")


def test_models_match_migrations(migrated_url: str) -> None:
    # Raises if autogenerate would emit any operation.
    command.check(alembic_config(migrated_url))
