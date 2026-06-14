"""
Multi-Agent Collaboration Framework.

Architecture: Orchestrator + Specialized Workers

    User Task
       │
       ▼
    Orchestrator ── Decompose task ── Route to workers
       │               ▲
       │               │  Collect & synthesize
       ▼               │
    ┌────────────┬─────┴──────┬───────────┐
    │            │            │           │
    ▼            ▼            ▼           ▼
Researcher   Analyst      Coder      Reviewer
"""

from .base import BaseAgent, AgentMessage, Task, AgentResult
from .orchestrator import Orchestrator
from .researcher import ResearcherAgent
from .analyst import AnalystAgent
from .coder import CoderAgent
from .reviewer import ReviewerAgent

__all__ = [
    "BaseAgent",
    "AgentMessage",
    "Task",
    "AgentResult",
    "Orchestrator",
    "ResearcherAgent",
    "AnalystAgent",
    "CoderAgent",
    "ReviewerAgent",
]
