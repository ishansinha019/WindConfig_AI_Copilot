import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import settings

_is_serverless = bool(os.getenv("VERCEL")) or settings.environment != "local"

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    **({"poolclass": NullPool} if _is_serverless else {}),
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
