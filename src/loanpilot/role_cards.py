"""Each agent's tool list comes from its role card, in code (MCP idea 7: least power).

`Agents/<agent>/role-card.md` says which tools an agent may use. This module reads that line, and
`registry_for_agent` gives the agent a registry that holds only those tools, so the card and the code
cannot drift apart and an agent cannot call a tool its card does not list.
"""

import re
from pathlib import Path

from .tools import ToolRegistry

AGENTS_DIR = Path(__file__).resolve().parents[2] / "Agents"
# Tools a run registers for itself (not in the base registry): the Document Reader's and the Planner's reporting tools and the route tool.
RUN_TOOLS = ("record_loan_details", "record_recommendation", "record_verdict", "choose_next_step")
AGENTS = ("document-reader", "refinance-monitor", "scenario", "planner", "explainer")


def allowed_tools(agent: str) -> tuple[str, ...]:
    """The tool names on an agent's role card (empty for an agent that has no tools)."""
    if agent not in AGENTS:
        raise ValueError(f"there is no agent {agent!r}; the agents are {', '.join(AGENTS)}")
    text = (AGENTS_DIR / agent / "role-card.md").read_text(encoding="utf-8")
    line = next(l for l in text.splitlines() if l.startswith("Tools:"))
    return tuple(re.findall(r"`([A-Za-z0-9_]+)`", line))


def registry_for_agent(agent: str, base: ToolRegistry) -> ToolRegistry:
    """A registry with only the tools this agent's card lists. Tools registered later (the Document Reader's
    reporting tool, the route tool) are added to this registry by the run itself, not taken from `base`."""
    allowed = allowed_tools(agent)
    unknown = [n for n in allowed if n not in base._tools and n not in RUN_TOOLS]
    if unknown:  # a typo in a card must not quietly remove a tool
        raise ValueError(f"the role card of {agent} lists tools that do not exist: {unknown}")
    return ToolRegistry([base._tools[n] for n in allowed if n in base._tools])
