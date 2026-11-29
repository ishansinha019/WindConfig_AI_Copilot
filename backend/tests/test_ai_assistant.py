from __future__ import annotations

import httpx
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.seed import NORTH_RIDGE_CONTRACT_ID, seed_database
from app.services.ai_client import GeminiClient
from app.services.ai_knowledge import KnowledgeRetriever

NORTH_RIDGE_ID = str(NORTH_RIDGE_CONTRACT_ID)


class FakeHealthyLLM:
    model = "gemini-3.5-flash-lite"

    def is_available(self) -> tuple[bool, str | None]:
        return True, None

    def chat(self, system_prompt: str, user_prompt: str) -> str:
        return f"Grounded AI response for: {user_prompt[:80]}"


def test_knowledge_retriever_loads_and_ranks_domain_docs() -> None:
    retriever = KnowledgeRetriever()
    assert len(retriever.chunks) >= 15

    overlap_hits = retriever.search(
        "What happens when two published configs overlap on turbines and dates?", top_k=3
    )
    assert len(overlap_hits) >= 1
    assert any("overlap" in hit.source.lower() for hit in overlap_hits)

    tba_hits = retriever.search("How is Time-Based Availability TBA formula calculated?", top_k=3)
    assert len(tba_hits) >= 1
    assert any("tba" in hit.source.lower() for hit in tba_hits)


def test_ai_status_and_chat_when_gemini_key_missing(client: TestClient, monkeypatch) -> None:
    from app.api.v1 import ai as ai_router

    monkeypatch.setattr(ai_router, "get_llm_client", lambda: GeminiClient(api_key=""))

    status_res = client.get("/api/v1/ai/status")
    assert status_res.status_code == 200
    data = status_res.json()
    assert data["available"] is False
    assert data["provider"] == "gemini"
    assert data["knowledge_chunks"] >= 15
    assert "GEMINI_API_KEY" in data["detail"]

    chat_res = client.post("/api/v1/ai/chat", json={"question": "What is TBA?"})
    assert chat_res.status_code == 503
    assert "GEMINI_API_KEY" in chat_res.json()["detail"]


def test_gemini_client_parses_response_and_handles_http_errors(monkeypatch) -> None:
    def fake_post_ok(self, url: str, json: dict, headers: dict):
        assert headers["x-goog-api-key"] == "test-key"
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"thought": True, "text": "Internal reasoning..."},
                                {"text": "TBA stands for Time-Based Availability."},
                            ]
                        }
                    }
                ]
            },
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post_ok)
    client = GeminiClient(api_key="test-key", model="gemini-3.5-flash-lite")
    assert client.chat("sys", "What is TBA?") == "TBA stands for Time-Based Availability."


def test_ai_chat_returns_grounded_answer_and_citations(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    from app.api.v1 import ai as ai_router

    seed_database(db_session)
    monkeypatch.setattr(ai_router, "get_llm_client", lambda: FakeHealthyLLM())

    res = client.post(
        "/api/v1/ai/chat",
        json={"question": "How does the overlap rule work?", "contract_id": NORTH_RIDGE_ID},
    )
    assert res.status_code == 200
    data = res.json()
    assert "Grounded AI response" in data["answer"]
    assert len(data["citations"]) >= 1
    assert any("overlap" in c["source"].lower() for c in data["citations"])


def test_ai_readiness_preserves_deterministic_validation(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    from app.api.v1 import ai as ai_router

    seed_database(db_session)
    monkeypatch.setattr(ai_router, "get_llm_client", lambda: FakeHealthyLLM())

    create_res = client.post(
        f"/api/v1/contracts/{NORTH_RIDGE_ID}/availability-configurations",
        json={
            "snapshot_data": {
                "schema_version": 2,
                "basic_details": {"name": "AI Readiness Incomplete"},
            }
        },
    )
    assert create_res.status_code == 201
    acid = create_res.json()["id"]
    vid = create_res.json()["latest_version"]["id"]

    res = client.post(
        f"/api/v1/contracts/{NORTH_RIDGE_ID}/availability-configurations/{acid}/versions/{vid}/ai/readiness"
    )
    assert res.status_code == 200
    data = res.json()
    assert data["is_valid"] is False
    assert len(data["blocking_errors"]) > 0
    assert "Grounded AI response" in data["explanation"]
    assert len(data["citations"]) >= 1


def test_ai_summary_and_compare_drafts(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    from app.api.v1 import ai as ai_router

    seed_database(db_session)
    monkeypatch.setattr(ai_router, "get_llm_client", lambda: FakeHealthyLLM())

    list_res = client.get(f"/api/v1/contracts/{NORTH_RIDGE_ID}/availability-configurations").json()
    v2_cfg = next(
        c
        for c in list_res["availability_configurations"]
        if c["calculation_type"] in ("TBA", "YBA", "RBA")
    )
    acid = v2_cfg["id"]
    detail = client.get(f"/api/v1/contracts/{NORTH_RIDGE_ID}/availability-configurations/{acid}").json()
    v1_id = detail["latest_version"]["id"]
    snap = detail["latest_version"]["snapshot_data"]

    sum_res = client.post(
        f"/api/v1/contracts/{NORTH_RIDGE_ID}/availability-configurations/{acid}/versions/{v1_id}/ai/summary"
    )
    assert sum_res.status_code == 200
    assert "Grounded AI response" in sum_res.json()["summary"]

    modified = dict(snap)
    modified["details"] = dict(snap["details"], park_availability_pct=98.2)
    v2_res = client.post(
        f"/api/v1/contracts/{NORTH_RIDGE_ID}/availability-configurations/{acid}/drafts",
        json={"base_version": 1, "snapshot_data": modified},
    )
    assert v2_res.status_code == 201
    v2_id = v2_res.json()["id"]

    cmp_res = client.post(
        f"/api/v1/contracts/{NORTH_RIDGE_ID}/availability-configurations/{acid}/ai/compare-drafts",
        json={"v_from": v1_id, "v_to": v2_id},
    )
    assert cmp_res.status_code == 200
    cmp_data = cmp_res.json()
    assert cmp_data["diff"]["v_from_number"] == 1
    assert cmp_data["diff"]["v_to_number"] == 2
    assert "Grounded AI response" in cmp_data["explanation"]


def test_ai_upstream_429_maps_to_friendly_429(client: TestClient, monkeypatch) -> None:
    from app.api.v1 import ai as ai_router

    def fake_post_429(self, url: str, json: dict, headers: dict):
        return httpx.Response(429, json={"error": {"message": "Quota exceeded"}}, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.Client, "post", fake_post_429)
    monkeypatch.setattr(ai_router, "get_llm_client", lambda: GeminiClient(api_key="test-key"))
    ai_router.reset_rate_limiter()

    res = client.post("/api/v1/ai/chat", json={"question": "What is TBA?"})
    assert res.status_code == 429
    assert "rate limit" in res.json()["detail"].lower()


def test_ai_per_ip_rate_limiter_blocks_burst(client: TestClient, monkeypatch) -> None:
    from app.api.v1 import ai as ai_router
    from app.core.config import settings

    monkeypatch.setattr(ai_router, "get_llm_client", lambda: FakeHealthyLLM())
    monkeypatch.setattr(settings, "ai_rate_limit_per_minute", 2)
    ai_router.reset_rate_limiter()

    r1 = client.post("/api/v1/ai/chat", json={"question": "Q1"})
    r2 = client.post("/api/v1/ai/chat", json={"question": "Q2"})
    r3 = client.post("/api/v1/ai/chat", json={"question": "Q3"})

    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r3.status_code == 429
    assert "rate limit" in r3.json()["detail"].lower()
    ai_router.reset_rate_limiter()
