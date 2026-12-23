"""The agents that work on the customer's requests."""

from agent_autonomy_limits.agents.base import Agent
from agent_autonomy_limits.agents.scripted import FaultyAgent, PerfectAgent

__all__ = ["Agent", "FaultyAgent", "PerfectAgent"]
