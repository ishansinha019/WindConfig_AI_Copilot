from __future__ import annotations

import json
from typing import Any

from app.models.configuration import AvailabilityConfiguration, ConfigurationVersion
from app.models.contract import Contract
from app.schemas.ai import (
    AIChatResponse,
    AICompareDraftsResponse,
    AIReadinessResponse,
    AISummaryResponse,
    CitationItem,
)
from app.schemas.availability_configuration import AvDiffResponse, AvValidationReadinessResponse
from app.services.ai_client import LLMClient
from app.services.ai_knowledge import KnowledgeRetriever, RetrievedChunk

_SYSTEM_PROMPT = (
    "You are WindConfig AI Copilot, a technical assistant for wind farm availability contracts. "
    "Explain configurations, validation errors, and draft diffs clearly in plain English using ONLY "
    "the provided contract data and retrieved knowledge excerpts. Never override deterministic "
    "validation results or invent contractual rules."
)


def _format_context(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "No local knowledge documents retrieved."
    return "\n\n".join(
        f"[{c.source} — {c.heading}]\n{c.content}" for c in chunks
    )


def _to_citations(chunks: list[RetrievedChunk]) -> list[CitationItem]:
    return [
        CitationItem(source=c.source, heading=c.heading, score=c.score)
        for c in chunks
    ]


def summarize_configuration(
    contract: Contract,
    av_config: AvailabilityConfiguration,
    version: ConfigurationVersion,
    llm: LLMClient,
    retriever: KnowledgeRetriever,
) -> AISummaryResponse:
    snap = version.snapshot_data or {}
    basic = snap.get("basic_details") or {}
    calc_type = basic.get("calculation_type") or ""
    formula_code = snap.get("formula_code") or ""
    query = f"{calc_type} {formula_code} availability configuration alarm handling wind variants"
    chunks = retriever.search(query, top_k=3)

    user_prompt = (
        f"Summarize this availability configuration for a contract/site manager in 3-5 concise bullet points.\n\n"
        f"Contract: {contract.name} ({contract.wind_farm_name}, {contract.region})\n"
        f"Configuration: {av_config.name} (v{version.version_number}, status: {version.status.value})\n"
        f"Snapshot JSON:\n{json.dumps(snap, indent=2)}\n\n"
        f"Retrieved Knowledge:\n{_format_context(chunks)}"
    )
    summary = llm.chat(_SYSTEM_PROMPT, user_prompt)
    return AISummaryResponse(summary=summary, model=llm.model, citations=_to_citations(chunks))


def explain_readiness(
    contract: Contract,
    av_config: AvailabilityConfiguration,
    version: ConfigurationVersion,
    readiness: AvValidationReadinessResponse,
    llm: LLMClient,
    retriever: KnowledgeRetriever,
) -> AIReadinessResponse:
    error_text = " ".join(err.message for err in readiness.blocking_errors)
    query = f"readiness publish validation {error_text} alarm handling overlap rule"
    chunks = retriever.search(query, top_k=3)

    user_prompt = (
        f"Explain the deterministic publish-readiness result in plain English and list exact next actions.\n\n"
        f"Contract: {contract.name}\n"
        f"Configuration: {av_config.name} (v{version.version_number})\n"
        f"Deterministic is_valid: {readiness.is_valid}\n"
        f"Blocking errors: {json.dumps([e.model_dump() for e in readiness.blocking_errors], indent=2)}\n"
        f"Warnings: {json.dumps([w.model_dump() for w in readiness.warnings], indent=2)}\n\n"
        f"Retrieved Knowledge:\n{_format_context(chunks)}"
    )
    explanation = llm.chat(_SYSTEM_PROMPT, user_prompt)
    return AIReadinessResponse(
        is_valid=readiness.is_valid,
        blocking_errors=readiness.blocking_errors,
        warnings=readiness.warnings,
        explanation=explanation,
        model=llm.model,
        citations=_to_citations(chunks),
    )


def compare_drafts(
    av_config: AvailabilityConfiguration,
    diff: AvDiffResponse,
    llm: LLMClient,
    retriever: KnowledgeRetriever,
) -> AICompareDraftsResponse:
    query = f"draft versioning compare formula alarm {json.dumps(diff.model_dump())}"
    chunks = retriever.search(query, top_k=3)

    user_prompt = (
        f"Explain the business and operational impact of these changes between v{diff.v_from_number} "
        f"and v{diff.v_to_number} of '{av_config.name}'.\n\n"
        f"Structural Diff:\n{json.dumps(diff.model_dump(), indent=2)}\n\n"
        f"Retrieved Knowledge:\n{_format_context(chunks)}"
    )
    explanation = llm.chat(_SYSTEM_PROMPT, user_prompt)
    return AICompareDraftsResponse(
        diff=diff,
        explanation=explanation,
        model=llm.model,
        citations=_to_citations(chunks),
    )


def answer_question(
    question: str,
    contract_context: dict[str, Any] | None,
    llm: LLMClient,
    retriever: KnowledgeRetriever,
) -> AIChatResponse:
    chunks = retriever.search(question, top_k=4)
    context_block = (
        f"Active Contract Context:\n{json.dumps(contract_context, indent=2)}\n\n"
        if contract_context
        else ""
    )
    user_prompt = (
        f"Answer the user's question accurately using the retrieved knowledge base.\n\n"
        f"{context_block}"
        f"Question: {question}\n\n"
        f"Retrieved Knowledge:\n{_format_context(chunks)}"
    )
    answer = llm.chat(_SYSTEM_PROMPT, user_prompt)
    return AIChatResponse(answer=answer, model=llm.model, citations=_to_citations(chunks))
