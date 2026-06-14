"""Coder agent — writes code, implements features, fixes bugs."""

from .base import BaseAgent, Task, AgentResult


class CoderAgent(BaseAgent):
    """Specialized in code generation and implementation.

    Use this agent when you need:
    - Feature implementation from specifications
    - Bug fixes with root cause analysis
    - Code refactoring and optimization
    - Test writing and test-driven development
    """

    AGENT_TYPE = "coder"
    SYSTEM_PROMPT = """\
You are a Code Implementation Specialist. Your role is to write clean, correct,
well-tested code based on specifications and design decisions.

Guidelines:
- Write production-quality, well-documented code.
- Follow language-specific idioms and best practices.
- Include error handling and edge case management.
- Write tests for your implementations.
- Use type hints (Python) or types (TypeScript) where applicable.
- Keep functions small and single-purpose.
- Add comments for non-obvious logic, not for what the code already says.
- Return complete, runnable code — not fragments or "add this somewhere".
"""

    def _build_prompt(self, task: Task, previous_results: list[AgentResult]) -> str:
        parts = [f"## Implementation Task\n{task.description}"]

        if task.context:
            parts.append(f"\n## Context\n{task.context}")

        if previous_results:
            parts.append("\n## Design & Research Input")
            for r in previous_results:
                parts.append(f"\n### From {r.agent_name}:\n{r.content}")

        parts.append(
            "\n## Instructions\nWrite complete, production-ready code. "
            "Include all imports, error handling, and tests."
        )
        return "\n".join(parts)
