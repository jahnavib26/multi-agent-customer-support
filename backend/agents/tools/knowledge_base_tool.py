"""
Knowledge base search tool.

Gives an agent read access to the curated troubleshooting articles in
`backend/data/knowledge_base.json`, so technical answers can be grounded in
documented resolutions instead of recalled from the model's parameters.
"""

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

KB_PATH = Path(__file__).resolve().parents[2] / "data" / "knowledge_base.json"

# Words too common to carry signal when scoring a match.
_STOPWORDS = frozenset(
    {
        "the",
        "a",
        "an",
        "is",
        "are",
        "was",
        "were",
        "to",
        "of",
        "and",
        "or",
        "in",
        "on",
        "at",
        "it",
        "my",
        "i",
        "we",
        "you",
        "for",
        "with",
        "this",
        "that",
        "have",
        "has",
        "not",
        "but",
        "be",
        "can",
        "cannot",
        "do",
        "does",
        "did",
        "when",
        "why",
        "how",
        "what",
        "get",
        "getting",
    }
)


@lru_cache(maxsize=1)
def _load_articles() -> tuple[dict[str, Any], ...]:
    """Load and cache the knowledge base. Returns empty on a missing/bad file."""
    try:
        with open(KB_PATH, encoding="utf-8") as f:
            return tuple(json.load(f))
    except (OSError, json.JSONDecodeError):
        return ()


def _tokenize(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOPWORDS}


def _score(article: dict[str, Any], terms: set[str]) -> int:
    """Score an article against query terms. Tags weigh most, body least."""
    tags = {t.lower() for t in article.get("tags", [])}
    title = _tokenize(article.get("title", ""))
    body = _tokenize(f"{article.get('symptoms', '')} {article.get('resolution', '')}")

    return 3 * len(terms & tags) + 2 * len(terms & title) + len(terms & body)


class KnowledgeBaseSearchInput(BaseModel):
    """Input schema for the knowledge base search tool."""

    query: str = Field(
        ...,
        description=(
            "The technical problem to look up, in the customer's own words. "
            "Include error codes and symptoms, e.g. 'API returns 429 on bulk import'."
        ),
    )
    limit: int = Field(
        default=3, ge=1, le=10, description="Maximum number of articles to return."
    )


class KnowledgeBaseSearchTool(BaseTool):
    """Searches curated troubleshooting articles."""

    name: str = "search_knowledge_base"
    description: str = (
        "Search the internal troubleshooting knowledge base for documented causes "
        "and resolutions. Use this FIRST for any technical issue, before proposing "
        "a solution from memory. Returns matching articles with symptoms and the "
        "documented fix."
    )
    args_schema: type[BaseModel] = KnowledgeBaseSearchInput

    def _run(self, query: str, limit: int = 3) -> str:
        terms = _tokenize(query)
        if not terms:
            return "No searchable terms in the query."

        articles = _load_articles()
        if not articles:
            return "The knowledge base is unavailable."

        ranked = sorted(
            ((_score(a, terms), a) for a in articles),
            key=lambda pair: pair[0],
            reverse=True,
        )
        hits = [article for score, article in ranked if score > 0][:limit]

        if not hits:
            return (
                f"No knowledge base articles matched '{query}'. "
                "Diagnose from first principles and say so in the response."
            )

        return "\n\n".join(
            f"[{a['id']}] {a['title']}\n"
            f"Symptoms: {a['symptoms']}\n"
            f"Resolution: {a['resolution']}"
            for a in hits
        )
