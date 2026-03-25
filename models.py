"""Shared data models used across planner, crew_builder, and UI."""
from dataclasses import dataclass, field


@dataclass
class AgentDef:
    """Definition of a single CrewAI agent."""
    agent_id: str
    role: str
    goal: str
    backstory: str


@dataclass
class TaskDef:
    """Definition of a single CrewAI task."""
    task_id: str
    agent_id: str     # which agent is responsible
    agent_role: str   # display name for UI
    description: str
    expected_output: str


@dataclass
class ExecutionPlan:
    """Full execution plan: agents + tasks."""
    agents: list = field(default_factory=list)   # list[AgentDef]
    tasks: list = field(default_factory=list)    # list[TaskDef]
    synthesis_hint: str = ""
