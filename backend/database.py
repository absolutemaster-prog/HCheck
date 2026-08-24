import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
database_url_file = os.getenv("DATABASE_URL_FILE", "").strip()
if database_url_file:
    try:
        with open(database_url_file, "r", encoding="utf-8") as secret_file:
            DATABASE_URL = secret_file.read().strip()
    except OSError as exc:
        raise RuntimeError("Unable to read DATABASE_URL_FILE") from exc
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is required")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
