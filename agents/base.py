"""
Base agent class and shared data structures.

All specialized agents inherit from BaseAgent, which provides:
- Anthropic SDK client initialization (routed to DeepSeek via env vars)
- Common message building and API calling patterns
- Structured output parsing
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Optional

import anthropic


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class AgentMessage:
    """A message exchanged between agents."""

    role: str  # "user" | "assistant" | "agent"
    content: str
    sender: str  # agent name
    receiver: str  # agent name or "orchestrator"


@dataclass
class Task:
    """A unit of work assigned to a specialized agent."""

    id: str
    description: str
    agent_type: str  # "researcher" | "analyst" | "coder" | "reviewer"
    context: str  # background information the agent needs
    depends_on: list[str] = field(default_factory=list)  # task IDs this depends on


@dataclass
class AgentResult:
    """Result returned by a specialized agent after completing a task."""

    task_id: str
    agent_name: str
    success: bool
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Base agent
# ---------------------------------------------------------------------------


class BaseAgent:
    """Base class for all specialized agents.

    Uses the Anthropic SDK which is routed to DeepSeek via the
    ANTHROPIC_BASE_URL environment variable configured in .vscode/settings.json.
    """

    # Override in subclasses
    AGENT_TYPE: str = "base"
    SYSTEM_PROMPT: str = "You are a helpful AI assistant."

    def __init__(self, name: str | None = None, model: str | None = None):
        self.name = name or self.AGENT_TYPE
        self.model = model or os.getenv("ANTHROPIC_MODEL", "deepseek-v4-pro")
        self.client = anthropic.Anthropic(
            api_key=os.getenv("ANTHROPIC_AUTH_TOKEN", ""),
            base_url=os.getenv("ANTHROPIC_BASE_URL", "https://api.deepseek.com/anthropic"),
        )

    # ---- Public API -------------------------------------------------------

    def execute(self, task: Task, previous_results: list[AgentResult] | None = None) -> AgentResult:
        """Execute a task and return the result.

        Subclasses override _build_prompt to customize the prompt.
        """
        prompt = self._build_prompt(task, previous_results or [])
        raw = self._call_api(prompt)
        return AgentResult(
            task_id=task.id,
            agent_name=self.name,
            success=True,
            content=raw,
            metadata={"agent_type": self.AGENT_TYPE, "model": self.model},
        )

    def _build_prompt(self, task: Task, previous_results: list[AgentResult]) -> str:
        """Build the prompt for this task. Override in subclasses."""
        parts = [task.description]
        if task.context:
            parts.append(f"\nContext:\n{task.context}")
        if previous_results:
            parts.append("\nResults from previous steps:")
            for r in previous_results:
                parts.append(f"- [{r.agent_name}]: {r.content}")
        return "\n".join(parts)

    # ---- API helpers ------------------------------------------------------

    def _call_api(self, prompt: str) -> str:
        """Call the LLM and return the text response."""
        response = self.client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=self.SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text

    def _call_api_with_json(self, prompt: str) -> dict[str, Any]:
        """Call the LLM and parse the response as JSON."""
        full_prompt = f"{prompt}\n\nRespond with valid JSON only, no other text."
        text = self._call_api(full_prompt)
        return self._extract_json(text)

    @staticmethod
    def _extract_json(text: str) -> dict[str, Any]:
        """Robust JSON extraction from LLM output (handles markdown fences)."""
        text = text.strip()
        if text.startswith("```"):
            # Remove opening fence ```json or ```
            idx = text.find("\n")
            if idx != -1:
                text = text[idx + 1 :]
            if text.endswith("```"):
                text = text[: -3]
        return json.loads(text.strip())
