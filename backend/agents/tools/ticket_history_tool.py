"""
Resolved-ticket search tool.

Lets an agent look up how similar issues were resolved previously, grounding
answers in this deployment's own support history rather than generic advice.
"""

from typing import Any

from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from sqlalchemy import or_

from ...database.database import SessionLocal
from ...models.ticket import TicketDB, TicketStatus
from .knowledge_base_tool import _tokenize

# Terms shorter than this produce too many spurious LIKE matches.
_MIN_TERM_LENGTH = 3


class TicketHistorySearchInput(BaseModel):
    """Input schema for the resolved-ticket search tool."""

    query: str = Field(
        ...,
        description=(
            "Keywords describing the issue, e.g. 'export empty csv'. "
            "Matched against past ticket subjects, descriptions and resolutions."
        ),
    )
    limit: int = Field(
        default=3, ge=1, le=10, description="Maximum number of tickets to return."
    )


class TicketHistorySearchTool(BaseTool):
    """Searches previously resolved tickets for comparable issues."""

    name: str = "search_resolved_tickets"
    description: str = (
        "Search past RESOLVED support tickets for issues similar to the current "
        "one, and see how they were fixed. Use this to check whether a problem is "
        "recurring and reuse a proven resolution. Returns each ticket's subject, "
        "description and recorded resolution."
    )
    args_schema: type[BaseModel] = TicketHistorySearchInput

    # Injectable for tests; falls back to the app session factory.
    session_factory: Any = None

    def _run(self, query: str, limit: int = 3) -> str:
        terms = [t for t in _tokenize(query) if len(t) >= _MIN_TERM_LENGTH]
        if not terms:
            return "No searchable terms in the query."

        factory = self.session_factory or SessionLocal
        db = factory()
        try:
            conditions = []
            for term in terms:
                pattern = f"%{term}%"
                conditions.extend(
                    [
                        TicketDB.subject.ilike(pattern),
                        TicketDB.description.ilike(pattern),
                        TicketDB.resolution.ilike(pattern),
                    ]
                )

            tickets = (
                db.query(TicketDB)
                .filter(TicketDB.status == TicketStatus.RESOLVED.value)
                .filter(or_(*conditions))
                .order_by(TicketDB.resolved_at.desc(), TicketDB.id.desc())
                .limit(limit)
                .all()
            )

            if not tickets:
                return (
                    f"No resolved tickets matched '{query}'. "
                    "This may be a new issue; treat it as such."
                )

            return "\n\n".join(
                f"[ticket #{t.id}] {t.subject} (priority: {t.priority})\n"
                f"Reported: {t.description}\n"
                f"Resolution: {t.resolution or 'none recorded'}"
                for t in tickets
            )
        finally:
            db.close()
