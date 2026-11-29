from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from app.core.config import settings

_TOKEN_RE = re.compile(r"[a-z0-9_]+")
_STOP_WORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
    "for", "from", "how", "i", "if", "in", "is", "it", "its", "my", "of",
    "on", "or", "the", "this", "to", "what", "when", "which", "who", "why",
    "with",
})


def _tokenize(text: str) -> list[str]:
    return [tok for tok in _TOKEN_RE.findall(text.lower()) if tok not in _STOP_WORDS]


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
    """Pure-Python Okapi BM25 retriever over docs/knowledge/*.md."""

    def __init__(self, knowledge_dir: Path | None = None) -> None:
        self.knowledge_dir = knowledge_dir or resolve_knowledge_dir()
        self.chunks: list[KnowledgeChunk] = []
        self._doc_freqs: Counter[str] = Counter()
        self._chunk_tokens: list[Counter[str]] = []
        self._chunk_lens: list[int] = []
        self._avg_doc_len: float = 1.0
        self._load()

    def _load(self) -> None:
        if self.knowledge_dir is None or not self.knowledge_dir.is_dir():
            return

        for md_file in sorted(self.knowledge_dir.glob("*.md")):
            raw = md_file.read_text(encoding="utf-8")
            for chunk in _chunk_markdown(md_file.name, raw):
                self.chunks.append(chunk)
                tokens = (
                    _tokenize(chunk.source.replace("-", " ").replace(".md", "")) * 2
                    + _tokenize(chunk.heading) * 2
                    + _tokenize(chunk.content)
                )
                counts = Counter(tokens)
                self._chunk_tokens.append(counts)
                self._chunk_lens.append(sum(counts.values()))
                for term in counts:
                    self._doc_freqs[term] += 1

        if self._chunk_lens:
            self._avg_doc_len = max(sum(self._chunk_lens) / len(self._chunk_lens), 1.0)

    def search(self, query: str, top_k: int = 4, max_per_source: int = 2) -> list[RetrievedChunk]:
        if not self.chunks:
            return []

        query_terms = list(dict.fromkeys(_tokenize(query)))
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
        k1 = 1.5
        b = 0.75
        scored: list[RetrievedChunk] = []

        for chunk, counts, doc_len in zip(
            self.chunks, self._chunk_tokens, self._chunk_lens, strict=True
        ):
            score = 0.0
            for term in query_terms:
                tf = counts.get(term, 0)
                if tf == 0:
                    continue
                df = self._doc_freqs.get(term, 1)
                idf = math.log(1.0 + (total_docs - df + 0.5) / (df + 0.5))
                denom = tf + k1 * (1.0 - b + b * (doc_len / self._avg_doc_len))
                score += idf * ((tf * (k1 + 1.0)) / denom)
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
        selected: list[RetrievedChunk] = []
        per_source: Counter[str] = Counter()
        for item in scored:
            if per_source[item.source] >= max_per_source:
                continue
            selected.append(item)
            per_source[item.source] += 1
            if len(selected) >= top_k:
                break
        return selected


_default_retriever: KnowledgeRetriever | None = None


def get_knowledge_retriever() -> KnowledgeRetriever:
    global _default_retriever
    if _default_retriever is None:
        _default_retriever = KnowledgeRetriever()
    return _default_retriever
