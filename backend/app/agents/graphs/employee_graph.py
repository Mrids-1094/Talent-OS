"""Employee Persona Subgraph — Reflexion pattern (compiled WITHOUT checkpointer)."""
from langgraph.graph import END, START, StateGraph

from app.agents.nodes.career_dev import career_dev_node
from app.agents.nodes.self_reflection import reflection_route, self_reflection_node
from app.agents.state import EmployeeState


def build_employee_graph() -> StateGraph:
    """Build and compile the Employee subgraph (no checkpointer)."""
    g = StateGraph(EmployeeState)

    g.add_node("career_dev", career_dev_node)
    g.add_node("self_reflection", self_reflection_node)

    g.add_edge(START, "career_dev")
    g.add_edge("career_dev", "self_reflection")

    # Reflexion loop: pass → END, fail (≤3 attempts) → career_dev
    g.add_conditional_edges(
        "self_reflection",
        reflection_route,
        {
            "END": END,
            "career_dev": "career_dev",
        },
    )

    return g.compile()
