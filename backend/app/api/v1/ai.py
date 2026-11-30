from __future__ import annotations

import time
from collections import defaultdict, deque
from collections.abc import Callable
from typing import TypeVar
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.auth import TokenPayload, get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.schemas.ai import (
    AIChatRequest,
    AIChatResponse,
    AICompareDraftsResponse,
    AIReadinessResponse,
    AIStatusResponse,
    AISummaryResponse,
    CompareDraftsRequest,
)
from app.services.ai_assistant import (
    answer_question,
    compare_drafts,
    explain_readiness,
    summarize_configuration,
)
from app.services.ai_client import AIRateLimitError, AIUnavailableError, get_llm_client
from app.services.ai_knowledge import get_knowledge_retriever
from app.services.availability_configurations import (
    _load_av_config,
    _load_contract_with_assets,
    compute_av_diff,
    get_av_version,
    validate_av_readiness,
)
from app.services.contracts import get_contract

router = APIRouter(tags=["ai"])

_T = TypeVar("_T")
_RATE_WINDOW_SECONDS = 60.0
_ip_request_times: dict[str, deque[float]] = defaultdict(deque)


def reset_rate_limiter() -> None:
    _ip_request_times.clear()


def enforce_ai_rate_limit(request: Request) -> None:
    forwarded = request.headers.get("x-forwarded-for")
    client_ip = (
        forwarded.split(",")[0].strip()
        if forwarded
        else (request.client.host if request.client else "unknown")
    )
    now = time.monotonic()
    window = _ip_request_times[client_ip]
    cutoff = now - _RATE_WINDOW_SECONDS
    while window and window[0] < cutoff:
        window.popleft()

    if len(window) >= settings.ai_rate_limit_per_minute:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"AI rate limit reached ({settings.ai_rate_limit_per_minute} requests/min). "
                "Please wait a few seconds and try again."
            ),
        )
    window.append(now)


def _run_ai_call(fn: Callable[[], _T]) -> _T:
    try:
        return fn()
    except AIRateLimitError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc
    except AIUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc


@router.get("/ai/status", response_model=AIStatusResponse)
def ai_status_endpoint() -> AIStatusResponse:
    llm = get_llm_client()
    retriever = get_knowledge_retriever()
    available, detail = llm.is_available()
    return AIStatusResponse(
        available=available,
        model=llm.model,
        knowledge_chunks=len(retriever.chunks),
        detail=detail,
    )


@router.post("/ai/chat", response_model=AIChatResponse)
def ai_chat_endpoint(
    payload: AIChatRequest,
    _user: TokenPayload = Depends(get_current_user),
    _: None = Depends(enforce_ai_rate_limit),
    db: Session = Depends(get_db),
) -> AIChatResponse:
    contract_context = None
    if payload.contract_id is not None:
        detail = get_contract(db, payload.contract_id)
        if detail is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contract not found.")
        contract_context = {
            "name": detail.name,
            "wind_farm_name": detail.wind_farm_name,
            "region": detail.region,
            "target_availability": detail.target_availability,
            "turbine_count": detail.turbine_count,
            "availability_configurations": [
                {"name": c.name, "status": c.status, "calculation_type": c.calculation_type}
                for c in detail.availability_configurations
            ],
        }

    llm = get_llm_client()
    retriever = get_knowledge_retriever()
    return _run_ai_call(lambda: answer_question(payload.question, contract_context, llm, retriever))


@router.post(
    "/contracts/{contract_id}/availability-configurations/{acid}/versions/{vid}/ai/summary",
    response_model=AISummaryResponse,
)
def ai_summary_endpoint(
    contract_id: UUID,
    acid: UUID,
    vid: UUID,
    _user: TokenPayload = Depends(get_current_user),
    _: None = Depends(enforce_ai_rate_limit),
    db: Session = Depends(get_db),
) -> AISummaryResponse:
    contract = _load_contract_with_assets(db, contract_id)
    av_config = _load_av_config(db, contract_id, acid)
    version = get_av_version(db, contract_id, acid, vid)
    llm = get_llm_client()
    retriever = get_knowledge_retriever()
    return _run_ai_call(lambda: summarize_configuration(contract, av_config, version, llm, retriever))


@router.post(
    "/contracts/{contract_id}/availability-configurations/{acid}/versions/{vid}/ai/readiness",
    response_model=AIReadinessResponse,
)
def ai_readiness_endpoint(
    contract_id: UUID,
    acid: UUID,
    vid: UUID,
    _user: TokenPayload = Depends(get_current_user),
    _: None = Depends(enforce_ai_rate_limit),
    db: Session = Depends(get_db),
) -> AIReadinessResponse:
    contract = _load_contract_with_assets(db, contract_id)
    av_config = _load_av_config(db, contract_id, acid)
    version = get_av_version(db, contract_id, acid, vid)
    readiness = validate_av_readiness(contract, av_config, version)
    llm = get_llm_client()
    retriever = get_knowledge_retriever()
    return _run_ai_call(
        lambda: explain_readiness(contract, av_config, version, readiness, llm, retriever)
    )


@router.post(
    "/contracts/{contract_id}/availability-configurations/{acid}/ai/compare-drafts",
    response_model=AICompareDraftsResponse,
)
def ai_compare_drafts_endpoint(
    contract_id: UUID,
    acid: UUID,
    payload: CompareDraftsRequest,
    _user: TokenPayload = Depends(get_current_user),
    _: None = Depends(enforce_ai_rate_limit),
    db: Session = Depends(get_db),
) -> AICompareDraftsResponse:
    av_config = _load_av_config(db, contract_id, acid)
    v_from = get_av_version(db, contract_id, acid, payload.v_from)
    v_to = get_av_version(db, contract_id, acid, payload.v_to)
    diff = compute_av_diff(v_from, v_to)
    llm = get_llm_client()
    retriever = get_knowledge_retriever()
    return _run_ai_call(lambda: compare_drafts(av_config, diff, llm, retriever))
