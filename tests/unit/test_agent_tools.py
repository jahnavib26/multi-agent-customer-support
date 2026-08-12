"""
Tests for the tools the Technical agent can call.
"""

from datetime import datetime

import pytest

from backend.agents.tools import KnowledgeBaseSearchTool, TicketHistorySearchTool
from backend.models.ticket import TicketDB, TicketPriority, TicketStatus


@pytest.fixture
def kb_tool():
    return KnowledgeBaseSearchTool()


@pytest.fixture
def history_tool(db_session):
    """Ticket search tool bound to the test database session."""
    return TicketHistorySearchTool(session_factory=lambda: db_session)


def _add_ticket(db, subject, description, status, resolution=None, resolved_at=None):
    ticket = TicketDB(
        customer_id="test_customer",
        subject=subject,
        description=description,
        status=status.value,
        priority=TicketPriority.HIGH.value,
        resolution=resolution,
        resolved_at=resolved_at,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


# --- Knowledge base tool -------------------------------------------------


def test_kb_tool_has_schema_and_metadata(kb_tool):
    """The agent needs a name, description and arg schema to call the tool."""
    assert kb_tool.name == "search_knowledge_base"
    assert kb_tool.description
    assert "query" in kb_tool.args_schema.model_fields


def test_kb_finds_article_by_error_code(kb_tool):
    result = kb_tool.run(query="API keeps returning 429 on bulk import")
    assert "kb-003" in result
    assert "Retry-After" in result


def test_kb_finds_article_by_symptom_wording(kb_tool):
    """Matching should work from plain customer wording, not just exact tags."""
    result = kb_tool.run(query="my csv download came out empty")
    assert "kb-007" in result


def test_kb_respects_limit(kb_tool):
    result = kb_tool.run(query="api error database connection export login", limit=2)
    assert result.count("Resolution:") <= 2


def test_kb_reports_no_match_without_inventing(kb_tool):
    result = kb_tool.run(query="zzzz nonexistent quantum flux capacitor")
    assert "No knowledge base articles matched" in result


def test_kb_handles_stopword_only_query(kb_tool):
    assert "No searchable terms" in kb_tool.run(query="the and is of")


# --- Ticket history tool -------------------------------------------------


def test_history_tool_has_schema_and_metadata(history_tool):
    assert history_tool.name == "search_resolved_tickets"
    assert history_tool.description
    assert "query" in history_tool.args_schema.model_fields


def test_history_returns_matching_resolved_ticket(db_session, history_tool):
    _add_ticket(
        db_session,
        "Webhook duplicates",
        "We receive duplicate webhook events",
        TicketStatus.RESOLVED,
        resolution="Made the handler idempotent on event id",
        resolved_at=datetime(2026, 1, 1),
    )
    result = history_tool.run(query="duplicate webhook events")
    assert "Webhook duplicates" in result
    assert "idempotent" in result


def test_history_excludes_unresolved_tickets(db_session, history_tool):
    """Open tickets have no verified fix, so they must not be surfaced."""
    _add_ticket(
        db_session,
        "Webhook duplicates",
        "We receive duplicate webhook events",
        TicketStatus.OPEN,
    )
    result = history_tool.run(query="duplicate webhook events")
    assert "No resolved tickets matched" in result


def test_history_reports_no_match(db_session, history_tool):
    result = history_tool.run(query="something entirely unrelated")
    assert "No resolved tickets matched" in result


def test_history_respects_limit(db_session, history_tool):
    for i in range(4):
        _add_ticket(
            db_session,
            f"Database timeout {i}",
            "Database connection timeout under load",
            TicketStatus.RESOLVED,
            resolution="Closed leaked sessions",
            resolved_at=datetime(2026, 1, i + 1),
        )
    result = history_tool.run(query="database timeout", limit=2)
    assert result.count("[ticket #") == 2


def test_history_ignores_short_terms(db_session, history_tool):
    """Two-letter fragments would LIKE-match nearly everything."""
    assert "No searchable terms" in history_tool.run(query="a an of")
