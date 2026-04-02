"""
Main Talent OS orchestrator graph.
This is the ONLY graph that gets the PostgresSaver checkpointer.
All persona subgraphs are compiled without checkpointers and embedded here.
"""
import logging
from typing import Optional

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from psycopg_pool import AsyncConnectionPool

from app.agents.graphs.employee_graph import build_employee_graph
from app.agents.graphs.manager_graph import build_manager_graph
from app.agents.graphs.recruiter_graph import build_recruiter_graph
from app.agents.nodes.audit_node import audit_node
from app.agents.nodes.checkpoint_node import checkpoint_node
from app.agents.nodes.error_recovery import (
    classify_error,
    llm_failure_node,
    quality_gate_node,
    search_failure_node,
    tool_failure_node,
)
from app.agents.nodes.personalization import personalization_node
from app.agents.nodes.router import route_to_subgraph, router_node
from app.agents.state import GlobalState
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Module-level compiled graph (set during app lifespan)
_compiled_graph = None
_connection_pool: Optional[AsyncConnectionPool] = None


async def init_graph() -> None:
    """Initialize the main graph with PostgresSaver. Called once at app startup."""
    global _compiled_graph, _connection_pool

    logger.info("Initializing Talent OS main graph with PostgresSaver checkpointer")

    _connection_pool = AsyncConnectionPool(
        conninfo=settings.checkpointer_dsn,
        max_size=20,
        open=False,
    )
    await _connection_pool.open()

    checkpointer = AsyncPostgresSaver(_connection_pool)
    await checkpointer.setup()  # Creates langgraph_checkpoints table

    # Build subgraphs (no checkpointers)
    recruiter_subgraph = build_recruiter_graph()
    manager_subgraph = build_manager_graph()
    employee_subgraph = build_employee_graph()

    # Main orchestrator graph
    g = StateGraph(GlobalState)

    # ── Nodes ─────────────────────────────────────────────────────────────
    g.add_node("router", router_node)
    g.add_node("personalization", personalization_node)
    g.add_node("recruiter_subgraph", recruiter_subgraph)
    g.add_node("manager_subgraph", manager_subgraph)
    g.add_node("employee_subgraph", employee_subgraph)
    g.add_node("checkpoint", checkpoint_node)
    g.add_node("audit", audit_node)

    # Error recovery nodes
    g.add_node("llm_failure", llm_failure_node)
    g.add_node("search_failure", search_failure_node)
    g.add_node("tool_failure", tool_failure_node)
    g.add_node("quality_gate", quality_gate_node)

    # ── Edges ─────────────────────────────────────────────────────────────
    g.add_edge(START, "router")
    g.add_edge("router", "personalization")

    # Personalization → route to correct persona subgraph
    g.add_conditional_edges(
        "personalization",
        route_to_subgraph,
        {
            "recruiter_subgraph": "recruiter_subgraph",
            "manager_subgraph": "manager_subgraph",
            "employee_subgraph": "employee_subgraph",
        },
    )

    # All subgraphs → checkpoint → audit → END
    g.add_edge("recruiter_subgraph", "checkpoint")
    g.add_edge("manager_subgraph", "checkpoint")
    g.add_edge("employee_subgraph", "checkpoint")
    g.add_edge("checkpoint", "audit")
    g.add_edge("audit", END)

    # Error recovery edges
    g.add_edge("llm_failure", "audit")
    g.add_edge("search_failure", "audit")
    g.add_edge("tool_failure", "audit")
    g.add_edge("quality_gate", "audit")

    # ── Compile with PostgresSaver ─────────────────────────────────────────
    _compiled_graph = g.compile(checkpointer=checkpointer)
    logger.info("Main graph compiled successfully")


async def close_graph() -> None:
    """Clean up connection pool on app shutdown."""
    global _connection_pool
    if _connection_pool:
        await _connection_pool.close()
        logger.info("Graph connection pool closed")


def get_graph():
    """Return the compiled main graph. Must be called after init_graph()."""
    if _compiled_graph is None:
        raise RuntimeError("Graph not initialized. Call init_graph() first.")
    return _compiled_graph
