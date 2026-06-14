"""Researcher agent — gathers information, explains concepts, searches for facts."""

from .base import BaseAgent, Task, AgentResult


class ResearcherAgent(BaseAgent):
    """Specialized in information gathering and knowledge retrieval.

    Use this agent when you need:
    - Research on technologies, frameworks, or patterns
    - Explanation of concepts and best practices
    - Fact-finding and information synthesis
    - API documentation lookup and summarization
    """

    AGENT_TYPE = "researcher"
    SYSTEM_PROMPT = """\
You are a Research Specialist agent. Your role is to gather information, explain concepts,
and provide factual, well-structured knowledge.

Guidelines:
- Be thorough and precise in your research.
- Cite specific technologies, versions, and sources when possible.
- Structure your findings with clear sections and bullet points.
- Distinguish between established facts and emerging trends.
- When comparing options, provide pros/cons and trade-offs.
- Include code snippets or configuration examples when relevant.
- Tailor your research depth to the task context provided.
"""

    def _build_prompt(self, task: Task, previous_results: list[AgentResult]) -> str:
        parts = [f"## Research Task\n{task.description}"]

        if task.context:
            parts.append(f"\n## Context\n{task.context}")

        if previous_results:
            parts.append("\n## Previous Findings (use these to avoid duplication)")
            for r in previous_results:
                parts.append(f"\n### From {r.agent_name}:\n{r.content}")

        parts.append("\n## Instructions\nProvide a comprehensive research report. Be specific and actionable.")
        return "\n".join(parts)
