"""Manager Persona Subgraph (compiled WITHOUT checkpointer)."""
from langgraph.graph import END, START, StateGraph

from app.agents.nodes.manager_approval import manager_approval_node
from app.agents.nodes.learning_path import learning_path_node
from app.agents.nodes.succession_plan import succession_plan_node
from app.agents.state import ManagerState


def build_manager_graph() -> StateGraph:
    """Build and compile the Manager subgraph (no checkpointer)."""
    g = StateGraph(ManagerState)

    g.add_node("learning_path", learning_path_node)
    g.add_node("succession_plan", succession_plan_node)
    g.add_node("manager_approval", manager_approval_node)

    g.add_edge(START, "learning_path")
    g.add_edge("learning_path", "succession_plan")
    g.add_edge("succession_plan", "manager_approval")
    g.add_edge("manager_approval", END)

    return g.compile(interrupt_before=["manager_approval"])
