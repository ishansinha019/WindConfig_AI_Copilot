from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.availability_configuration import AvDiffResponse, ReadinessIssue


class CitationItem(BaseModel):
    source: str
    heading: str
    score: float


class AIStatusResponse(BaseModel):
    available: bool
    provider: str = "gemini"
    model: str
    knowledge_chunks: int
    detail: str | None = None


class AISummaryResponse(BaseModel):
    summary: str
    model: str
    citations: list[CitationItem] = Field(default_factory=list)


class AIReadinessResponse(BaseModel):
    is_valid: bool
    blocking_errors: list[ReadinessIssue] = Field(default_factory=list)
    warnings: list[ReadinessIssue] = Field(default_factory=list)
    explanation: str
    model: str
    citations: list[CitationItem] = Field(default_factory=list)


class CompareDraftsRequest(BaseModel):
    v_from: UUID
    v_to: UUID


class AICompareDraftsResponse(BaseModel):
    diff: AvDiffResponse
    explanation: str
    model: str
    citations: list[CitationItem] = Field(default_factory=list)


class AIChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    contract_id: UUID | None = None


class AIChatResponse(BaseModel):
    answer: str
    model: str
    citations: list[CitationItem] = Field(default_factory=list)
