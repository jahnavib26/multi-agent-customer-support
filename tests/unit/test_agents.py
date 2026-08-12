"""
Tests that the agents and their LLM actually construct.

These are deliberately construction-only: building an Agent validates the llm
and tools against CrewAI's schema, which is where a misconfigured client shows
up. No agent is executed, so no Gemini call is made.
"""

import pytest

from backend.agents.crew_manager import CrewManager
from backend.agents.escalation_agent import EscalationAgent
from backend.agents.qa_agent import QAAgent
from backend.agents.support_agent import SupportAgent
from backend.agents.technical_agent import TechnicalAgent
from backend.utils.gemini_client import DEFAULT_MODEL, create_llm

ALL_AGENTS = [SupportAgent, TechnicalAgent, EscalationAgent, QAAgent]


@pytest.mark.parametrize("agent_cls", ALL_AGENTS)
def test_agent_constructs(agent_cls):
    """CrewAI validates llm and tools at construction time."""
    agent = agent_cls().get_agent()
    assert agent.role
    assert agent.goal
    assert agent.backstory


def test_crew_manager_builds_every_agent():
    manager = CrewManager()
    assert manager.support_agent.get_agent()
    assert manager.technical_agent.get_agent()
    assert manager.escalation_agent.get_agent()
    assert manager.qa_agent.get_agent()


def test_delegation_settings_match_intended_roles():
    """Support and Escalation route work onward; Technical and QA terminate."""
    assert SupportAgent().get_agent().allow_delegation is True
    assert EscalationAgent().get_agent().allow_delegation is True
    assert TechnicalAgent().get_agent().allow_delegation is False
    assert QAAgent().get_agent().allow_delegation is False


def test_only_technical_agent_has_tools():
    assert len(TechnicalAgent().get_agent().tools) == 2
    for agent_cls in (SupportAgent, EscalationAgent, QAAgent):
        assert agent_cls().get_agent().tools == []


def test_technical_agent_tools_can_be_overridden():
    assert TechnicalAgent(tools=[]).get_agent().tools == []


# --- LLM factory ---------------------------------------------------------


def test_create_llm_defaults_to_configured_model():
    assert create_llm().model == DEFAULT_MODEL


def test_create_llm_applies_temperature():
    assert create_llm(temperature=0.25).temperature == 0.25


def test_create_llm_accepts_explicit_model():
    assert create_llm(model_name="gemini-2.0-flash").model == "gemini-2.0-flash"


def test_create_llm_preserves_an_existing_provider_prefix():
    """A model id that already carries a provider must not be double-prefixed."""
    assert create_llm(model_name="gemini/gemini-2.0-flash").model == "gemini-2.0-flash"


def test_create_llm_requires_an_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        create_llm()
