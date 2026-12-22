"""Upgrade the service schema before accepting requests."""
from pathlib import Path

from alembic import command
from alembic.config import Config


def upgrade(engine):
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    with engine.begin() as connection:
        if engine.dialect.name == "postgresql":
            connection.exec_driver_sql("SELECT pg_advisory_xact_lock(719018145)")
        elif engine.dialect.name == "sqlite":
            # Obtain the writer lock before Alembic reads the current revision.
            connection.exec_driver_sql("CREATE TABLE IF NOT EXISTS alembic_version "
                                       "(version_num VARCHAR(32) NOT NULL PRIMARY KEY)")
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
