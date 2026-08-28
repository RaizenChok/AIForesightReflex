# rxconfig.py

import os

import reflex as rx
from dotenv import load_dotenv


load_dotenv()


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///reflex.db",
)


config = rx.Config(
    app_name="aiforesightreflex",
    db_url=DATABASE_URL,
)