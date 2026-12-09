import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from alembic import command

from main import (
    insert_sample_data,
    migration_config,
    select_authors_orm,
    select_books_with_authors,
)


class DatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database_path = Path(directory.name) / "test.db"
        self.config = migration_config(self.database_path)
        command.upgrade(self.config, "head")

    def test_insert_does_not_duplicate_rows(self) -> None:
        self.assertEqual(insert_sample_data(self.database_path), 3)
        self.assertEqual(insert_sample_data(self.database_path), 0)
        with closing(sqlite3.connect(self.database_path)) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM books").fetchone(), (3,))
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM authors").fetchone(), (2,))

    def test_join_returns_titles_authors_and_years(self) -> None:
        insert_sample_data(self.database_path)
        self.assertEqual(
            select_books_with_authors(self.database_path),
            [
                ("Капитанская дочка", "Александр Пушкин", 1836),
                ("Дубровский", "Александр Пушкин", 1841),
                ("Мёртвые души", "Николай Гоголь", 1842),
            ],
        )

    def test_orm_reads_authors(self) -> None:
        insert_sample_data(self.database_path)
        self.assertEqual(
            select_authors_orm(self.database_path),
            ["Александр Пушкин", "Николай Гоголь"],
        )

    def test_downgrade_and_upgrade_preserve_books(self) -> None:
        insert_sample_data(self.database_path)
        command.downgrade(self.config, "0001")

        with closing(sqlite3.connect(self.database_path)) as connection:
            columns = connection.execute("PRAGMA table_info(books)").fetchall()
            self.assertEqual([column[1] for column in columns], ["id", "author_id", "title"])
            version = connection.execute("SELECT version_num FROM alembic_version").fetchone()
            self.assertEqual(version, ("0001",))

        command.upgrade(self.config, "head")
        self.assertEqual(
            select_books_with_authors(self.database_path),
            [
                ("Капитанская дочка", "Александр Пушкин", None),
                ("Дубровский", "Александр Пушкин", None),
                ("Мёртвые души", "Николай Гоголь", None),
            ],
        )


if __name__ == "__main__":
    unittest.main()
