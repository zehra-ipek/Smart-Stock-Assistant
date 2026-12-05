import os


class Config:
    SECRET_KEY = os.getenv("STOKITO_SECRET_KEY", "stokito-v2-dev-secret-key")
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "stokito_v2")
    TESTING = False


class TestConfig(Config):
    TESTING = True
