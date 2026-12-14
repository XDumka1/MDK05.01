import os
import sqlite3

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash

DEMO_USERS = (
    ("Администратор", "manager", "manager123", 1),
    ("Иванова Ольга", "cashier", "cashier123", 2),
    ("Петров Сергей", "cook", "cook123", 3),
)


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf-8"))

    db.executemany(
        "INSERT INTO users (full_name, login, password_hash, role_id) "
        "VALUES (?, ?, ?, ?)",
        [(name, login, generate_password_hash(password), role_id)
         for name, login, password, role_id in DEMO_USERS],
    )

    with current_app.open_resource("seed.sql") as f:
        db.executescript(f.read().decode("utf-8"))

    db.commit()


def ensure_db():
    """Создаёт и наполняет базу, если файла ещё нет."""
    if not os.path.exists(current_app.config["DATABASE"]):
        init_db()


@click.command("init-db")
def init_db_command():
    """Пересоздать базу данных с демонстрационными данными."""
    init_db()
    click.echo("База данных создана и заполнена демонстрационными данными.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    with app.app_context():
        ensure_db()
