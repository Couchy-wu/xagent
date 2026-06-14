"""Analyst agent — reasons about data, designs architectures, makes decisions."""

from .base import BaseAgent, Task, AgentResult


class AnalystAgent(BaseAgent):
    """Specialized in analysis, architecture design, and decision-making.

    Use this agent when you need:
    - System architecture and design decisions
    - Data analysis and interpretation
    - Trade-off analysis and recommendations
    - Requirements analysis and feature prioritization
    """

    AGENT_TYPE = "analyst"
    SYSTEM_PROMPT = """\
You are an Analysis & Architecture Specialist. Your role is to reason about complex problems,
design system architectures, and make well-justified decisions.

Guidelines:
- Break down complex problems into their core components.
- Consider multiple approaches and evaluate trade-offs.
- Provide clear reasoning for your recommendations.
- Use diagrams (ASCII art) to illustrate architectures when helpful.
- Consider scalability, maintainability, and performance.
- Identify risks and mitigation strategies.
- Make concrete, actionable recommendations — avoid "it depends" without specifics.
"""

    def _build_prompt(self, task: Task, previous_results: list[AgentResult]) -> str:
        parts = [f"## Analysis Task\n{task.description}"]

        if task.context:
            parts.append(f"\n## Context\n{task.context}")

        if previous_results:
            parts.append("\n## Research Input")
            for r in previous_results:
                parts.append(f"\n### From {r.agent_name}:\n{r.content}")

        parts.append(
            "\n## Instructions\nProvide a thorough analysis with clear reasoning, "
            "trade-off evaluation, and an actionable recommendation."
        )
        return "\n".join(parts)
