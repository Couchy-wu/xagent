#!/usr/bin/env python3
"""
Multi-Agent Collaboration — Usage Examples.

Demonstrates the orchestrator + worker agents pattern for complex tasks.

Usage:
    # Install dependencies first:
    pip install -r requirements.txt

    # Run with a custom request:
    python example.py "Build a REST API for a task manager"

    # Run the built-in demo:
    python example.py
"""

import sys

from agents import Orchestrator


# ---------------------------------------------------------------------------
# Built-in demo tasks
# ---------------------------------------------------------------------------

DEMO_TASKS = [
    # Example 1: Pure research and analysis (no coding)
    "Compare FastAPI, Flask, and Django for building a production REST API. "
    "Which should a startup choose and why?",

    # Example 2: Code implementation with review
    "Write a Python function that takes a list of datetime objects and returns "
    "them grouped by week. Include edge case handling and tests. "
    "Then review the implementation for correctness and performance.",

    # Example 3: Full pipeline — research → design → implement → review
    "Design and implement a simple in-memory key-value store with TTL support in Python. "
    "It should support get, set, delete, and automatic expiry of keys. "
    "Include the design rationale, full implementation, and a thorough code review.",
]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    # Pick the task
    if len(sys.argv) > 1:
        task = " ".join(sys.argv[1:])
    else:
        print("No task provided. Choose a demo:\n")
        for i, t in enumerate(DEMO_TASKS):
            print(f"  [{i+1}] {t[:100]}...")
        print()
        choice = input("Select demo (1-3) or type your own task: ").strip()

        if choice in ("1", "2", "3"):
            task = DEMO_TASKS[int(choice) - 1]
        elif choice:
            task = choice
        else:
            print("No task selected. Exiting.")
            return

    # Run the multi-agent pipeline
    orchestrator = Orchestrator()
    result = orchestrator.run(task, verbose=True)

    # Display final output
    print(f"\n{'='*60}")
    print("📊 FINAL RESULT")
    print("=" * 60)
    print(result["final_output"])

    # Summary stats
    total_tasks = sum(len(p["tasks"]) for p in result["plan"].get("phases", []))
    successful = sum(1 for v in result["phase_results"].values() if v["content"])
    print(f"\n📈 Stats: {successful}/{total_tasks} tasks completed successfully")


if __name__ == "__main__":
    main()
