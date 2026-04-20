import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "secret123")
    SQLALCHEMY_DATABASE_URI = "postgresql://postgres:123456@localhost:5433/sentiment_db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False