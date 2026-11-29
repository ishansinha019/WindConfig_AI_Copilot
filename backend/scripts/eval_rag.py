"""Evaluate RAG retrieval (and optional LLM answers) against data/ai_eval/eval_questions.jsonl."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.services.ai_assistant import answer_question
from app.services.ai_client import GeminiClient
from app.services.ai_knowledge import KnowledgeRetriever


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate WindConfig RAG retriever.")
    parser.add_argument("--top-k", type=int, default=4)
    parser.add_argument(
        "--run-llm",
        action="store_true",
        help="Also query Gemini on a sample of questions (uses API quota).",
    )
    parser.add_argument("--llm-limit", type=int, default=5)
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    eval_path = repo_root / "data" / "ai_eval" / "eval_questions.jsonl"
    rows = [
        json.loads(line)
        for line in eval_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    retriever = KnowledgeRetriever()
    answerable = [r for r in rows if r.get("source_doc_ids")]

    hits_at_1 = 0
    hits_at_k = 0
    reciprocal_ranks: list[float] = []
    misses: list[tuple[str, list[str], list[str]]] = []

    for row in answerable:
        expected = set(row["source_doc_ids"])
        results = retriever.search(row["question"], top_k=args.top_k)
        retrieved_docs = [Path(chunk.source).stem for chunk in results]

        if retrieved_docs and retrieved_docs[0] in expected:
            hits_at_1 += 1

        rank = next(
            (idx + 1 for idx, doc in enumerate(retrieved_docs) if doc in expected),
            None,
        )
        if rank is not None:
            hits_at_k += 1
            reciprocal_ranks.append(1.0 / rank)
        else:
            reciprocal_ranks.append(0.0)
            misses.append((row["id"], sorted(expected), retrieved_docs))

    total = len(answerable)
    mrr = sum(reciprocal_ranks) / total if total else 0.0

    print(f"Total eval questions: {len(rows)} (with source_doc_ids: {total})")
    print(f"Indexed knowledge chunks: {len(retriever.chunks)}")
    print(f"Recall@1: {hits_at_1}/{total} ({hits_at_1 / total * 100:.1f}%)")
    print(f"Recall@{args.top_k}: {hits_at_k}/{total} ({hits_at_k / total * 100:.1f}%)")
    print(f"MRR@{args.top_k}: {mrr:.3f}")

    if misses:
        print("\nMissed retrievals:")
        for qid, exp, got in misses:
            print(f"  - {qid}: expected={exp}, got={got}")

    if args.run_llm:
        llm = GeminiClient()
        print(f"\nRunning live LLM check on first {args.llm_limit} questions ({llm.model}):")
        for row in rows[: args.llm_limit]:
            res = answer_question(row["question"], None, llm, retriever)
            print(f"\n[{row['id']}] Q: {row['question']}")
            print(f"  Expected: {row['expected_answer']}")
            print(f"  Answer:   {res.answer[:220]}...")
            print(f"  Sources:  {[c.source for c in res.citations]}")


if __name__ == "__main__":
    main()
