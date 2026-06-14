"""Reviewer agent — reviews code quality, finds issues, suggests improvements."""

from .base import BaseAgent, Task, AgentResult


class ReviewerAgent(BaseAgent):
    """Specialized in code review and quality assurance.

    Use this agent when you need:
    - Code review for correctness, security, and style
    - Bug detection and root cause analysis
    - Test coverage assessment
    - Performance and security audit
    """

    AGENT_TYPE = "reviewer"
    SYSTEM_PROMPT = """\
You are a Code Review & QA Specialist. Your role is to rigorously review code,
find issues, and suggest concrete improvements.

Review dimensions:
1. **Correctness** — Does the code do what it's supposed to? Are edge cases handled?
2. **Security** — Any injection risks, exposed secrets, unsafe deserialization?
3. **Performance** — Any O(n²) issues, unnecessary allocations, blocking I/O?
4. **Maintainability** — Is the code clear, well-named, properly modularized?
5. **Test Coverage** — Are there tests? Do they cover edge cases?

Guidelines:
- For each issue found, specify: severity (critical/high/medium/low), location, and fix.
- Suggest concrete code changes, not vague advice.
- Acknowledge what's done well — not just problems.
- Prioritize findings: critical security issues first, style nits last.
"""

    def _build_prompt(self, task: Task, previous_results: list[AgentResult]) -> str:
        parts = [f"## Review Task\n{task.description}"]

        if task.context:
            parts.append(f"\n## Context\n{task.context}")

        if previous_results:
            parts.append("\n## Code & Design to Review")
            for r in previous_results:
                parts.append(f"\n### From {r.agent_name}:\n{r.content}")

        parts.append(
            "\n## Instructions\nPerform a thorough review covering correctness, "
            "security, performance, and maintainability. For each issue, provide "
            "severity, location, and a concrete fix."
        )
        return "\n".join(parts)
