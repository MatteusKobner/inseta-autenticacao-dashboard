import sqlite3
from pathlib import Path

import click
from flask import current_app, g
from flask.cli import with_appcontext


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    database = g.pop("db", None)
    if database is not None:
        database.close()


def init_db():
    schema = Path(current_app.root_path).parent / "schema.sql"
    database = get_db()
    database.executescript(schema.read_text(encoding="utf-8"))
    # Migração aditiva para bancos das primeiras versões da Arena.
    with database:
        columns = {row["name"] for row in database.execute("PRAGMA table_info(battles)")}
        if "charge" not in columns:
            database.execute("ALTER TABLE battles ADD COLUMN charge INTEGER NOT NULL DEFAULT 0 CHECK (charge BETWEEN 0 AND 3)")
        if "guard_streak" not in columns:
            database.execute("ALTER TABLE battles ADD COLUMN guard_streak INTEGER NOT NULL DEFAULT 0 CHECK (guard_streak >= 0)")


@click.command("init-db")
@with_appcontext
def init_db_command():
    """Cria as tabelas que faltam, preservando os usuários existentes."""
    init_db()
    click.echo("Banco de dados inicializado. Os dados existentes foram preservados.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    with app.app_context():
        init_db()
