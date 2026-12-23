# agent-autonomy-limits

How much autonomy has an AI agent earned? This project stress-tests banking agents and
computes, with statistical guarantees, how much money they can move without human approval.

Work in progress: there are no results yet. All data is simulated. Any guarantee applies to
the simulated scenarios, not to real customers.

## Development

```
uv sync
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest
```
