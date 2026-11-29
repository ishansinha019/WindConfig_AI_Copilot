from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from app.core.config import settings

_TOKEN_RE = re.compile(r"[a-z0-9_]+")


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


@dataclass(frozen=True)
class KnowledgeChunk:
    source: str
    heading: str
    content: str


@dataclass(frozen=True)
class RetrievedChunk:
    source: str
    heading: str
    content: str
    score: float


def resolve_knowledge_dir() -> Path | None:
    candidates: list[Path] = []
    if settings.knowledge_dir:
        candidates.append(Path(settings.knowledge_dir))
    # Repo root: backend/app/services/ai_knowledge.py -> parents[3]
    candidates.append(Path(__file__).resolve().parents[3] / "docs" / "knowledge")
    candidates.append(Path("/app/docs/knowledge"))

    for path in candidates:
        if path.is_dir():
            return path
    return None


def _chunk_markdown(source: str, raw_text: str) -> list[KnowledgeChunk]:
    chunks: list[KnowledgeChunk] = []
    current_heading = source
    buffer: list[str] = []

    for line in raw_text.splitlines():
        if line.startswith("#"):
            text = "\n".join(buffer).strip()
            if text:
                chunks.append(KnowledgeChunk(source=source, heading=current_heading, content=text))
            current_heading = line.lstrip("#").strip() or source
            buffer = [line]
        else:
            buffer.append(line)

    tail = "\n".join(buffer).strip()
    if tail:
        chunks.append(KnowledgeChunk(source=source, heading=current_heading, content=tail))

    return chunks


class KnowledgeRetriever:
    """Lightweight pure-Python TF-IDF retriever over docs/knowledge/*.md."""

    def __init__(self, knowledge_dir: Path | None = None) -> None:
        self.knowledge_dir = knowledge_dir or resolve_knowledge_dir()
        self.chunks: list[KnowledgeChunk] = []
        self._doc_freqs: Counter[str] = Counter()
        self._chunk_tokens: list[Counter[str]] = []
        self._load()

    def _load(self) -> None:
        if self.knowledge_dir is None or not self.knowledge_dir.is_dir():
            return

        for md_file in sorted(self.knowledge_dir.glob("*.md")):
            raw = md_file.read_text(encoding="utf-8")
            for chunk in _chunk_markdown(md_file.name, raw):
                self.chunks.append(chunk)
                # Weight source filename and heading tokens higher
                tokens = (
                    _tokenize(chunk.source.replace("-", " ").replace(".md", "")) * 2
                    + _tokenize(chunk.heading) * 2
                    + _tokenize(chunk.content)
                )
                counts = Counter(tokens)
                self._chunk_tokens.append(counts)
                for term in counts:
                    self._doc_freqs[term] += 1

    def search(self, query: str, top_k: int = 4) -> list[RetrievedChunk]:
        if not self.chunks:
            return []

        query_terms = _tokenize(query)
        if not query_terms:
            return [
                RetrievedChunk(
                    source=c.source,
                    heading=c.heading,
                    content=c.content,
                    score=0.0,
                )
                for c in self.chunks[:top_k]
            ]

        total_docs = len(self.chunks)
        scored: list[RetrievedChunk] = []
        for chunk, counts in zip(self.chunks, self._chunk_tokens, strict=True):
            doc_len = max(sum(counts.values()), 1)
            score = 0.0
            for term in query_terms:
                tf = counts.get(term, 0)
                if tf == 0:
                    continue
                df = self._doc_freqs.get(term, 1)
                idf = math.log(1.0 + (total_docs - df + 0.5) / (df + 0.5))
                score += (tf / doc_len) * idf
            if score > 0:
                scored.append(
                    RetrievedChunk(
                        source=chunk.source,
                        heading=chunk.heading,
                        content=chunk.content,
                        score=round(score, 4),
                    )
                )

        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]


_default_retriever: KnowledgeRetriever | None = None


def get_knowledge_retriever() -> KnowledgeRetriever:
    global _default_retriever
    if _default_retriever is None:
        _default_retriever = KnowledgeRetriever()
    return _default_retriever
