import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import URL, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


LAB_DIR = Path(__file__).resolve().parent
DEFAULT_DATABASE = LAB_DIR / "library.db"

BOOKS = (
    ("Александр Пушкин", "Капитанская дочка", 1836),
    ("Александр Пушкин", "Дубровский", 1841),
    ("Николай Гоголь", "Мёртвые души", 1842),
)


class Base(DeclarativeBase):
    pass


class Author(Base):
    """Модель SQLAlchemy для одной таблицы authors."""

    __tablename__ = "authors"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), unique=True)


def migration_config(database_path: Path) -> Config:
    config = Config(str(LAB_DIR / "alembic.ini"))
    config.attributes["database_path"] = database_path.resolve()
    return config


def insert_sample_data(database_path: Path) -> int:
    """Добавляет авторов и книги, возвращает число новых книг."""
    with closing(sqlite3.connect(database_path)) as connection, connection:
        connection.execute("PRAGMA foreign_keys = ON")
        inserted_books = 0
        for author, title, year in BOOKS:
            connection.execute(
                "INSERT INTO authors (name) VALUES (?) ON CONFLICT(name) DO NOTHING",
                (author,),
            )
            cursor = connection.execute(
                """
                INSERT INTO books (author_id, title, publication_year)
                SELECT id, ?, ? FROM authors WHERE name = ?
                ON CONFLICT(author_id, title) DO NOTHING
                """,
                (title, year, author),
            )
            inserted_books += cursor.rowcount
        return inserted_books


def select_books_with_authors(database_path: Path) -> list[tuple[str, str, int | None]]:
    with closing(sqlite3.connect(database_path)) as connection:
        return connection.execute(
            """
            SELECT books.title, authors.name, books.publication_year
            FROM books
            JOIN authors ON authors.id = books.author_id
            ORDER BY books.id
            """
        ).fetchall()


def select_authors_orm(database_path: Path) -> list[str]:
    engine = create_engine(URL.create("sqlite", database=str(database_path.resolve())))
    try:
        with Session(engine) as session:
            authors = session.scalars(select(Author).order_by(Author.name))
            return [author.name for author in authors]
    finally:
        engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Лабораторная работа № 7, вариант 10")
    parser.add_argument("--db", type=Path, default=DEFAULT_DATABASE, help="Путь к файлу SQLite")
    database_path = parser.parse_args().db

    command.upgrade(migration_config(database_path), "head")
    print(f"Добавлено книг: {insert_sample_data(database_path)}")

    print("\nКниги и авторы (JOIN):")
    for title, author, year in select_books_with_authors(database_path):
        year_label = year if year is not None else "год не указан"
        print(f"{title} — {author}, {year_label}")

    print("\nАвторы (SQLAlchemy ORM):")
    for author in select_authors_orm(database_path):
        print(author)


if __name__ == "__main__":
    main()
