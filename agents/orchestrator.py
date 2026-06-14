"""
Orchestrator agent — task decomposition, routing, parallel execution, and synthesis.

The orchestrator is the central coordinator:
1. Receives a complex user request
2. Decomposes it into subtasks (using the LLM)
3. Routes each subtask to the appropriate specialized agent
4. Runs independent subtasks in parallel, respects dependencies
5. Collects results and synthesizes a final response
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from .base import BaseAgent, Task, AgentResult
from .researcher import ResearcherAgent
from .analyst import AnalystAgent
from .coder import CoderAgent
from .reviewer import ReviewerAgent


class Orchestrator(BaseAgent):
    """Central coordinator that manages multi-agent workflows.

    Usage:
        orch = Orchestrator()
        result = orch.run("Build a REST API for a todo app with tests")
        print(result["final_output"])
    """

    AGENT_TYPE = "orchestrator"
    SYSTEM_PROMPT = """\
You are an Orchestrator agent that coordinates a team of specialized AI agents.

Your team consists of:
- **researcher**: Gathers information, searches for facts, explains concepts.
- **analyst**: Reasons about data, designs architectures, makes decisions.
- **coder**: Writes code, implements features, fixes bugs.
- **reviewer**: Reviews code quality, finds issues, suggests improvements.

When given a complex task:
1. Break it down into sequential phases.
2. Within each phase, identify subtasks that can run in parallel.
3. For each subtask, specify: id, description, agent_type, context, and depends_on.

Output format (strict JSON):
{
  "phases": [
    {
      "name": "Research",
      "parallel": true,
      "tasks": [
        {
          "id": "research-1",
          "description": "Research REST API best practices",
          "agent_type": "researcher",
          "context": "We are building a todo app REST API",
          "depends_on": []
        }
      ]
    }
  ]
}

Rules:
- Tasks with depends_on must wait for those task IDs to complete.
- Tasks in the same phase with parallel=true run concurrently.
- Every task must have a unique id.
"""

    def __init__(self, name: str = "Orchestrator", model: str | None = None):
        super().__init__(name, model)
        self._agents: dict[str, BaseAgent] = {
            "researcher": ResearcherAgent("Researcher"),
            "analyst": AnalystAgent("Analyst"),
            "coder": CoderAgent("Coder"),
            "reviewer": ReviewerAgent("Reviewer"),
        }
        self._results: dict[str, AgentResult] = {}

    # ---- Public API -------------------------------------------------------

    def run(self, request: str, verbose: bool = True) -> dict[str, Any]:
        """Run a multi-agent workflow for the given request.

        Returns a dict with 'plan', 'phase_results', and 'final_output'.
        """
        return asyncio.run(self._run_async(request, verbose))

    # ---- Async internals --------------------------------------------------

    async def _run_async(self, request: str, verbose: bool) -> dict[str, Any]:
        # Phase 1: Decompose
        if verbose:
            print(f"\n{'='*60}\n📋 Task: {request}\n{'='*60}\n")
            print("🔍 Phase 1: Decomposing task into subtasks...\n")

        plan = self._decompose_task(request)
        if verbose:
            self._print_plan(plan)

        # Phase 2: Execute phases sequentially, parallel tasks within each phase
        all_results: dict[str, AgentResult] = {}

        for phase in plan["phases"]:
            phase_name = phase["name"]
            tasks = [Task(**t) for t in phase["tasks"]]
            parallel = phase.get("parallel", False)

            if verbose:
                mode = "⚡ parallel" if parallel else "➡️  sequential"
                print(f"\n📌 Phase: {phase_name} ({mode})")

            if parallel and len(tasks) > 1:
                # Run all tasks in this phase concurrently
                coros = [self._execute_single_task(t, all_results, verbose) for t in tasks]
                results = await asyncio.gather(*coros)
            else:
                # Run sequentially
                results = []
                for t in tasks:
                    r = await self._execute_single_task(t, all_results, verbose)
                    results.append(r)

            for r in results:
                if r:
                    all_results[r.task_id] = r

        # Phase 3: Synthesize
        if verbose:
            print(f"\n{'='*60}\n🧠 Synthesizing final output...\n{'='*60}")

        final_output = self._synthesize(request, all_results)

        return {
            "plan": plan,
            "phase_results": {k: {"agent": v.agent_name, "content": v.content} for k, v in all_results.items()},
            "final_output": final_output,
        }

    async def _execute_single_task(
        self,
        task: Task,
        previous_results: dict[str, AgentResult],
        verbose: bool,
    ) -> AgentResult | None:
        """Execute one task with the appropriate agent."""
        agent = self._agents.get(task.agent_type)
        if agent is None:
            if verbose:
                print(f"  ⚠️  No agent for type '{task.agent_type}', skipping task {task.id}")
            return None

        if verbose:
            deps = f" (depends on: {', '.join(task.depends_on)})" if task.depends_on else ""
            print(f"  🤖 [{task.agent_type}] {task.id}: {task.description[:80]}{deps}")

        # Gather dependency results
        dep_results = [previous_results[dep_id] for dep_id in task.depends_on if dep_id in previous_results]

        try:
            # Run in thread pool since Anthropic calls are synchronous
            result = await asyncio.to_thread(agent.execute, task, dep_results)
            if verbose:
                status = "✅" if result.success else "❌"
                preview = result.content[:100].replace("\n", " ")
                print(f"    {status} {task.id} → {preview}...")
            return result
        except Exception as e:
            if verbose:
                print(f"    ❌ {task.id} failed: {e}")
            return AgentResult(
                task_id=task.id,
                agent_name=task.agent_type,
                success=False,
                content=str(e),
                metadata={"error": str(e)},
            )

    # ---- Task decomposition -----------------------------------------------

    def _decompose_task(self, request: str) -> dict[str, Any]:
        """Use the LLM to break the request into a structured plan."""
        prompt = f"""\
Decompose the following user request into a structured execution plan.

User request:
{request}

Return ONLY valid JSON (no markdown fences, no extra text)."""
        plan_json = self._call_api_with_json(prompt)
        return plan_json

    # ---- Synthesis --------------------------------------------------------

    def _synthesize(self, request: str, results: dict[str, AgentResult]) -> str:
        """Synthesize all agent results into a coherent final output."""
        results_summary = "\n\n".join(
            f"### {r.task_id} [{r.agent_name}]:\n{r.content}"
            for r in results.values()
            if r.success
        )

        prompt = f"""\
Synthesize the following agent results into a comprehensive final answer.

## Original Request:
{request}

## Agent Results:
{results_summary}

Provide a well-structured, complete final output that integrates all findings.
Use markdown formatting for readability."""
        return self._call_api(prompt)

    # ---- Display helpers --------------------------------------------------

    @staticmethod
    def _print_plan(plan: dict[str, Any]) -> None:
        """Pretty-print the execution plan."""
        for phase in plan.get("phases", []):
            name = phase.get("name", "Unknown")
            tasks = phase.get("tasks", [])
            parallel = "⚡" if phase.get("parallel") else "➡️"
            print(f"  {parallel} Phase: {name} ({len(tasks)} tasks)")
            for t in tasks:
                deps = f" ← depends on [{', '.join(t.get('depends_on', []))}]" if t.get("depends_on") else ""
                print(f"      [{t.get('agent_type', '?')}] {t.get('id', '?')}: {t.get('description', '')[:70]}{deps}")
