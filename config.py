import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "pizzeria-mdk-dev-secret-key")
    DATABASE = os.environ.get("PIZZERIA_DB", os.path.join(BASE_DIR, "pizzeria.db"))
