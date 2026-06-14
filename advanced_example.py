#!/usr/bin/env python3
"""
Advanced Multi-Agent Patterns — Direct Agent Orchestration.

Shows how to use agents directly (without the Orchestrator) for:
1. Agent chaining: output of one agent feeds into another
2. Parallel fan-out: same task given to multiple agents, results compared
3. Iterative refinement: coder → reviewer → coder loop until pass
4. Debate pattern: two agents argue different positions, analyst judges

Usage:
    python advanced_example.py [pattern_name]
    patterns: chain | fanout | refine | debate | all (default)
"""

import asyncio
import sys
from dataclasses import dataclass, field

from agents.base import Task, AgentResult
from agents.researcher import ResearcherAgent
from agents.analyst import AnalystAgent
from agents.coder import CoderAgent
from agents.reviewer import ReviewerAgent


# ======================================================================
# Pattern 1: Agent Chaining
# Research → Analyze → Code → Review (each step depends on the previous)
# ======================================================================

@dataclass
class ChainStep:
    agent: object
    task_desc: str
    context_prefix: str = ""


def run_chain(initial_request: str, verbose: bool = True) -> list[AgentResult]:
    """Chain agents sequentially: researcher → analyst → coder → reviewer."""
    agents = {
        "researcher": ResearcherAgent("Chain-Researcher"),
        "analyst": AnalystAgent("Chain-Analyst"),
        "coder": CoderAgent("Chain-Coder"),
        "reviewer": ReviewerAgent("Chain-Reviewer"),
    }

    steps = [
        ("researcher", "Research best practices: " + initial_request),
        ("analyst", "Analyze the research and recommend an approach for: " + initial_request),
        ("coder", "Implement the recommended approach for: " + initial_request),
        ("reviewer", "Review the implementation for: " + initial_request),
    ]

    results: list[AgentResult] = []
    for i, (agent_key, desc) in enumerate(steps):
        if verbose:
            print(f"\n{'─'*50}\n🔗 Step {i+1}: [{agent_key}] {desc[:80]}...\n{'─'*50}")

        task = Task(id=f"chain-{i}", description=desc, agent_type=agent_key, context=initial_request)
        result = agents[agent_key].execute(task, results)
        results.append(result)

        if verbose:
            print(result.content[:300], "...\n")

    return results


# ======================================================================
# Pattern 2: Parallel Fan-Out
# Multiple agents work independently on sub-aspects, then merge
# ======================================================================

def run_fanout(topic: str, verbose: bool = True) -> dict[str, AgentResult]:
    """Fan out research to multiple perspectives simultaneously."""
    perspectives = {
        "researcher": ResearcherAgent("Fanout-Researcher"),
        "analyst": AnalystAgent("Fanout-Analyst"),
    }

    tasks = {
        "research": Task(
            id="fanout-research",
            description=f"Research the technical landscape for: {topic}",
            agent_type="researcher",
            context=topic,
        ),
        "analysis": Task(
            id="fanout-analysis",
            description=f"Analyze trade-offs and recommend an approach for: {topic}",
            agent_type="analyst",
            context=topic,
        ),
    }

    async def run_all():
        async def run_one(key, agent, task):
            if verbose:
                print(f"\n  🚀 Starting [{key}]...")
            return key, await asyncio.to_thread(agent.execute, task)

        coros = [run_one(k, perspectives[t.agent_type], t) for k, t in tasks.items()]
        results = await asyncio.gather(*coros)
        return dict(results)

    if verbose:
        print(f"\n{'─'*50}\n🎯 Fan-Out: {topic[:80]}\n{'─'*50}")

    results = asyncio.run(run_all())

    # Merge results
    if verbose:
        merger = AnalystAgent("Fanout-Merger")
        merge_task = Task(
            id="fanout-merge",
            description=f"Synthesize the parallel research results into one recommendation for: {topic}",
            agent_type="analyst",
            context=topic,
        )
        merged = merger.execute(merge_task, list(results.values()))
        print(f"\n{'─'*50}\n🧠 Merged Result:\n{'─'*50}\n{merged.content[:500]}...")

    return results


# ======================================================================
# Pattern 3: Iterative Refinement
# Coder → Reviewer → Coder (fix) → Reviewer (re-check) until pass
# ======================================================================

def run_refinement(spec: str, max_rounds: int = 3, verbose: bool = True) -> dict:
    """Iteratively refine code through coder-reviewer loops."""
    coder = CoderAgent("Refine-Coder")
    reviewer = ReviewerAgent("Refine-Reviewer")

    if verbose:
        print(f"\n{'─'*50}\n🔄 Iterative Refinement: {spec[:80]}\n{'─'*50}")

    # Round 1: Initial implementation
    code_task = Task(
        id="refine-code-r1",
        description=f"Implement: {spec}",
        agent_type="coder",
        context=spec,
    )
    code_result = coder.execute(code_task)
    if verbose:
        print(f"\n  📝 Round 1 — Code:\n{code_result.content[:300]}...")

    for round_num in range(1, max_rounds + 1):
        # Review
        review_task = Task(
            id=f"refine-review-r{round_num}",
            description=f"Review this implementation for issues. Be strict.",
            agent_type="reviewer",
            context=spec,
        )
        review_result = reviewer.execute(review_task, [code_result])
        if verbose:
            print(f"\n  🔍 Round {round_num} — Review:\n{review_result.content[:300]}...")

        # Check if it passes
        if "no issues" in review_result.content.lower() or "lgtm" in review_result.content.lower():
            if verbose:
                print(f"\n  ✅ Passed review in round {round_num}!")
            break

        # Fix issues
        fix_task = Task(
            id=f"refine-code-r{round_num+1}",
            description=f"Fix all issues found in the review. Here is the review feedback:\n{review_result.content}",
            agent_type="coder",
            context=spec,
        )
        code_result = coder.execute(fix_task, [review_result])
        if verbose:
            print(f"\n  🔧 Round {round_num+1} — Fixed Code:\n{code_result.content[:300]}...")

    return {"final_code": code_result.content, "last_review": review_result.content, "rounds": round_num}


# ======================================================================
# Pattern 4: Debate Pattern
# Two analysts argue for different approaches, a third judges the winner
# ======================================================================

def run_debate(question: str, verbose: bool = True) -> dict:
    """Two analysts debate different approaches; a third judges."""
    if verbose:
        print(f"\n{'─'*50}\n⚔️  Debate: {question[:80]}\n{'─'*50}")

    # Position A: Pro side
    pro = AnalystAgent("Debate-Pro")
    pro_task = Task(
        id="debate-pro",
        description=f"Argue STRONGLY IN FAVOR of the first approach for: {question}. "
        f"Make the strongest possible case.",
        agent_type="analyst",
        context=question,
    )
    pro_result = pro.execute(pro_task)

    # Position B: Con / alternative side
    con = AnalystAgent("Debate-Con")
    con_task = Task(
        id="debate-con",
        description=f"Argue AGAINST the first approach and STRONGLY ADVOCATE for the alternative for: {question}. "
        f"Make the strongest possible case.",
        agent_type="analyst",
        context=question,
    )
    con_result = con.execute(con_task)

    # Judge
    judge = AnalystAgent("Debate-Judge")
    judge_task = Task(
        id="debate-judge",
        description=f"You are a neutral judge. Evaluate both sides and declare a winner with reasoning.",
        agent_type="analyst",
        context=question,
    )
    judge_result = judge.execute(judge_task, [pro_result, con_result])

    if verbose:
        print(f"\n  🟢 PRO:\n{pro_result.content[:200]}...")
        print(f"\n  🔴 CON:\n{con_result.content[:200]}...")
        print(f"\n  ⚖️  JUDGMENT:\n{judge_result.content[:500]}...")

    return {
        "pro_argument": pro_result.content,
        "con_argument": con_result.content,
        "judgment": judge_result.content,
    }


# ======================================================================
# Main
# ======================================================================

PATTERNS = {
    "chain": ("Agent Chaining (Research→Analyze→Code→Review)", lambda: run_chain("Implement a URL shortener service in Python")),
    "fanout": ("Parallel Fan-Out (multiply research perspectives)", lambda: run_fanout("Choosing a message queue: RabbitMQ vs Kafka vs NATS")),
    "refine": ("Iterative Refinement (code→review→fix loop)", lambda: run_refinement("Write a thread-safe LRU cache in Python with TTL support")),
    "debate": ("Debate (two agents argue, judge decides)", lambda: run_debate("Should a new SaaS product use monolith-first or microservices from day one?")),
}


def main():
    pattern = sys.argv[1] if len(sys.argv) > 1 else "all"

    if pattern == "all":
        for name, (desc, fn) in PATTERNS.items():
            print(f"\n{'='*60}")
            print(f"📐 Pattern: {desc}")
            print(f"{'='*60}")
            fn()
    elif pattern in PATTERNS:
        desc, fn = PATTERNS[pattern]
        print(f"📐 Running: {desc}")
        fn()
    else:
        print(f"Unknown pattern: {pattern}")
        print(f"Available: {', '.join(PATTERNS.keys())}, all")
        sys.exit(1)


if __name__ == "__main__":
    main()
