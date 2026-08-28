# aiforesightreflex/database.py

import os

from dotenv import load_dotenv
from sqlmodel import SQLModel, create_engine


load_dotenv()


def get_database_url() -> str:
    """
    Get the database URL from the environment.

    For local development:
        sqlite:///reflex.db

    For Supabase/PostgreSQL:
        postgresql://...
    """

    return os.getenv(
        "DATABASE_URL",
        "sqlite:///reflex.db",
    )


DATABASE_URL = get_database_url()


def create_database_engine():
    """
    Create the SQLAlchemy/SQLModel engine.

    This engine is useful for database initialization and
    direct database operations outside Reflex's rx.session().
    """

    connect_args = {}

    # SQLite requires this for Reflex/SQLModel development.
    if DATABASE_URL.startswith("sqlite"):
        connect_args = {"check_same_thread": False}

    return create_engine(
        DATABASE_URL,
        echo=False,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


engine = create_database_engine()


def create_db_and_tables() -> None:
    """
    Create all SQLModel tables if they don't already exist.

    This is mainly useful during local development.
    """

    SQLModel.metadata.create_all(engine)