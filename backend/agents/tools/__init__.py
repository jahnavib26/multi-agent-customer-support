"""
Tools the CrewAI agents can call during a task.

Each tool is a `crewai.tools.BaseTool` with a Pydantic `args_schema`, so the
agent invokes it with validated, structured arguments.
"""

from .knowledge_base_tool import KnowledgeBaseSearchTool
from .ticket_history_tool import TicketHistorySearchTool

__all__ = ["KnowledgeBaseSearchTool", "TicketHistorySearchTool"]
