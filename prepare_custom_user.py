"""Подготовить существующую SQLite-базу к модели users.User."""
import os
import sqlite3
from pathlib import Path


def main():
    database = Path(os.environ.get("PLANTLY_DB_PATH", "db.sqlite3"))
    if not database.exists():
        print("База отсутствует: Django создаст новую при migrate.")
        return
    with sqlite3.connect(database) as connection:
        tables = {row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )}
        if not {"auth_user", "django_migrations"}.issubset(tables):
            print("Старая таблица пользователей не найдена; "
                  "подготовка не нужна.")
            return
        applied = connection.execute(
            "SELECT 1 FROM django_migrations WHERE app=? AND name=?",
            ("users", "0001_initial"),
        ).fetchone()
        if applied:
            print("База уже подготовлена.")
            return
        required = connection.execute(
            "SELECT 1 FROM django_migrations WHERE app=? AND name=?",
            ("auth", "0012_alter_user_first_name_max_length"),
        ).fetchone()
        if not required:
            raise RuntimeError("Сначала примените прежние миграции auth.")
        old = connection.execute(
            "SELECT id FROM django_content_type WHERE app_label=? AND model=?",
            ("auth", "user"),
        ).fetchone()
        new = connection.execute(
            "SELECT id FROM django_content_type WHERE app_label=? AND model=?",
            ("users", "user"),
        ).fetchone()
        if old and new:
            raise RuntimeError(
                "Найдены оба типа пользователей: требуется проверка базы."
            )
        backup = database.with_name(
            database.stem + "_before_custom_user.sqlite3"
        )
        if backup.exists():
            raise RuntimeError(f"Резервная копия уже существует: {backup}")
        with sqlite3.connect(backup) as backup_connection:
            connection.backup(backup_connection)
        with connection:
            if old:
                connection.execute(
                    "UPDATE django_content_type SET app_label=? WHERE id=?",
                    ("users", old[0]),
                )
            connection.execute(
                "INSERT INTO django_migrations (app, name, applied) "
                "VALUES (?, ?, datetime('now'))",
                ("users", "0001_initial"),
            )
        print(f"База подготовлена. Резервная копия: {backup}")


if __name__ == "__main__":
    main()
