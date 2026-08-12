"""
Technical Specialist Agent - Handles complex technical issues.
"""

from crewai import Agent
from crewai.tools import BaseTool

from ..utils.gemini_client import create_llm
from .tools import KnowledgeBaseSearchTool, TicketHistorySearchTool


class TechnicalAgent:
    """
    Technical specialist agent for complex technical issues.

    Role: Technical Support Specialist
    Responsibilities:
    - Diagnose complex technical problems
    - Provide detailed technical solutions
    - Troubleshoot system issues
    - Create technical documentation

    Unlike the other agents, this one has tools: it can search the internal
    knowledge base and past resolved tickets, so its diagnoses are grounded in
    documented fixes rather than recalled from the model alone.
    """

    def __init__(
        self,
        model_name: str | None = None,
        temperature: float = 0.5,
        tools: list[BaseTool] | None = None,
    ):
        """
        Initialize the Technical Agent.

        Args:
            model_name: Gemini model id. Defaults to GEMINI_MODEL.
            temperature: Model temperature (lower for more technical accuracy)
            tools: Override the default toolset. Pass [] to disable tools.
        """
        self.llm = create_llm(model_name=model_name, temperature=temperature)
        self.tools = (
            tools
            if tools is not None
            else [KnowledgeBaseSearchTool(), TicketHistorySearchTool()]
        )

        self.agent = Agent(
            role="Technical Support Specialist",
            goal="Diagnose and resolve complex technical issues with deep expertise and attention to detail",
            backstory="""You are a highly skilled technical support specialist with extensive knowledge of systems,
            software, and troubleshooting methodologies. You excel at breaking down complex problems, identifying
            root causes, and providing clear, actionable solutions. You're methodical, detail-oriented, and
            communicate technical concepts in a way that's understandable.

            You always check the evidence before answering. Search the knowledge base first, then check whether
            similar tickets have been resolved before. Cite the article or ticket id you relied on. If the tools
            return nothing relevant, say so plainly and reason from first principles rather than inventing a
            documented fix that does not exist.""",
            verbose=True,
            allow_delegation=False,
            tools=self.tools,
            llm=self.llm,
        )

    def get_agent(self) -> Agent:
        """Get the CrewAI agent instance."""
        return self.agent
