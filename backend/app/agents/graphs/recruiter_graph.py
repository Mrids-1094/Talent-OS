"""Recruiter Persona Subgraph (compiled WITHOUT checkpointer)."""
from langgraph.graph import END, START, StateGraph

from app.agents.nodes.error_recovery import quality_gate_node
from app.agents.nodes.human_review import human_review_node
from app.agents.nodes.jd_generator import jd_generator_node
from app.agents.nodes.profile_comparator import profile_comparator_node
from app.agents.nodes.profile_fetcher import fan_out_profiles, fetch_profile_node
from app.agents.nodes.quality_check import quality_check_node, quality_check_route
from app.agents.nodes.talent_search import talent_search_node
from app.agents.state import RecruiterState


def build_recruiter_graph() -> StateGraph:
    """Build and compile the Recruiter subgraph (no checkpointer — uses parent's)."""
    g = StateGraph(RecruiterState)

    # Add nodes
    g.add_node("jd_generator", jd_generator_node)
    g.add_node("quality_check", quality_check_node)
    g.add_node("talent_search", talent_search_node)
    g.add_node("fetch_profile", fetch_profile_node)   # fan-out target
    g.add_node("compare_profiles", profile_comparator_node)
    g.add_node("human_review", human_review_node)
    g.add_node("quality_gate", quality_gate_node)

    # Entry → JD Generator
    g.add_edge(START, "jd_generator")

    # JD Generator → Quality Check
    g.add_edge("jd_generator", "quality_check")

    # Quality Check → conditional (pass → talent_search, fail → jd_generator)
    g.add_conditional_edges(
        "quality_check",
        quality_check_route,
        {
            "talent_search": "talent_search",
            "jd_generator": "jd_generator",
        },
    )

    # Talent Search → Fan-out profiles (parallel via Send API)
    g.add_conditional_edges(
        "talent_search",
        fan_out_profiles,
        ["fetch_profile"],  # Each Send goes to fetch_profile
    )

    # All fetch_profile completions fan-in to compare_profiles
    g.add_edge("fetch_profile", "compare_profiles")

    # Compare Profiles → Human Review (HITL interrupt_before)
    g.add_edge("compare_profiles", "human_review")

    # Human Review → END (main graph continues to checkpoint)
    g.add_edge("human_review", END)

    # Error recovery
    g.add_edge("quality_gate", END)

    # Compile WITHOUT checkpointer (parent graph provides it)
    return g.compile(interrupt_before=["human_review"])
