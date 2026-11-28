import os

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.health import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(status="ok", service="windconfig-ai-backend")


@router.get("/health/db")
def db_health_check(db: Session = Depends(get_db)) -> dict[str, object]:
    if os.getenv("DATABASE_URL"):
        env_source = "DATABASE_URL"
    elif os.getenv("POSTGRES_URL"):
        env_source = "POSTGRES_URL"
    else:
        env_source = "default_localhost"

    try:
        db.execute(text("SELECT 1"))
        count = db.scalar(text("SELECT count(*) FROM contracts"))
        return {"db": "ok", "env_source": env_source, "contracts_count": count}
    except Exception as exc:
        return {
            "db": "error",
            "env_source": env_source,
            "error_type": type(exc).__name__,
            "error_detail": str(exc).split("@")[-1] if "@" in str(exc) else str(exc),
        }
