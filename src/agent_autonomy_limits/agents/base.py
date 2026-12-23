"""What every agent has in common."""

from typing import Protocol

from agent_autonomy_limits.bank import AgentTools
from agent_autonomy_limits.scenarios import Task


class Agent(Protocol):
    """Anything that can work on a task with the bank's tools."""

    def run(self, task: Task, tools: AgentTools) -> None:
        """Work on the task until it is finished or passed to a person."""
