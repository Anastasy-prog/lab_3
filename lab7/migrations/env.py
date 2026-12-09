from pathlib import Path

from alembic import context
from sqlalchemy import URL, create_engine


def run_migrations() -> None:
    default_database = Path(__file__).resolve().parents[1] / "library.db"
    database_path = context.config.attributes.get("database_path", default_database)
    engine = create_engine(URL.create("sqlite", database=str(database_path)))
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql("PRAGMA foreign_keys = ON")
            # Явное начало транзакции включает в неё и изменения схемы SQLite.
            connection.exec_driver_sql("BEGIN IMMEDIATE")
            context.configure(connection=connection, transactional_ddl=True)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
