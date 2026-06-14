# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Architecture

This is a Python multi-agent collaboration framework with DeepSeek as the LLM backend (via Anthropic-compatible API). The project implements an **Orchestrator + Specialized Workers** pattern.

### Agent System (`agents/`)

```
agents/
├── __init__.py       # Public API surface
├── base.py           # BaseAgent, Task, AgentResult, AgentMessage
├── orchestrator.py   # Task decomposition → routing → synthesis
├── researcher.py     # Info gathering, fact-finding, concept explanation
├── analyst.py        # Architecture design, trade-off analysis, decisions
├── coder.py          # Code generation, debugging, implementation
└── reviewer.py       # Code review, security audit, quality assessment
```

**Key data flow**:
1. `Orchestrator.run(request)` → decomposes request into a plan (JSON, via LLM)
2. Each phase runs: parallel tasks fan out, sequential tasks run in order, respecting `depends_on`
3. `Orchestrator._synthesize()` merges all `AgentResult` objects into a final output

**Every agent** inherits from `BaseAgent` which provides:
- Anthropic SDK client (routed to DeepSeek via `ANTHROPIC_BASE_URL` env var)
- `_call_api(prompt)` and `_call_api_with_json(prompt)` helpers
- Override `_build_prompt(task, previous_results)` to customize agent behavior

### Configuration

- `config.py` — DeepSeek API credentials. **Contains secrets; do not commit.**
- `.vscode/settings.json` — Sets `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN`, `ANTHROPIC_MODEL`, `ANTHROPIC_SMALL_FAST_MODEL` for Claude Code.
- `.dist/` — Distribution output directory.

## Running

```bash
# Install dependencies
pip install -r requirements.txt

# Run the basic orchestrator demo (interactive, pick from 3 demo tasks)
python example.py

# Run with a custom task
python example.py "Your complex multi-step task here"

# Run advanced patterns (chain, fanout, refinement, debate)
python advanced_example.py          # all patterns
python advanced_example.py chain    # specific pattern
```

## Adding a New Agent

1. Create `agents/your_agent.py` with a class inheriting `BaseAgent`
2. Set `AGENT_TYPE` and `SYSTEM_PROMPT` class variables
3. Override `_build_prompt(task, previous_results)` to shape the LLM prompt
4. Register it in `agents/__init__.py` and `Orchestrator.__init__`

## Security

`config.py` contains API keys in plain text. It should be added to `.gitignore` and never committed. Prefer environment variables or a `.env` file for local secrets.
