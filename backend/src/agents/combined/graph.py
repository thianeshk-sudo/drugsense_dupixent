from langgraph.graph import StateGraph, END

from src.state import AgentState
from src.agents.retrieval.graph import retrieval_node
from src.agents.answer.graph import answer_node
from src.agents.followup.graph import followup_node


def build_combined_graph():
    """Build the main orchestration graph.

    Flow:
    Query -> Retrieval -> Answer -> Follow-up -> END
    """
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("retrieval", retrieval_node)
    graph.add_node("answer", answer_node)
    graph.add_node("followup", followup_node)

    # Define edges (sequential flow)
    graph.add_edge("retrieval", "answer")
    graph.add_edge("answer", "followup")
    graph.add_edge("followup", END)

    # Set entry point
    graph.set_entry_point("retrieval")

    return graph


def create_combined_graph_with_checkpointer(checkpointer):
    """Create compiled graph with external checkpointer.

    Args:
        checkpointer: LangGraph checkpointer instance (e.g., MemorySaver).

    Returns:
        Compiled graph with checkpointer.
    """
    graph = build_combined_graph()
    return graph.compile(checkpointer=checkpointer)


# Export compiled graph WITHOUT checkpointer (for langgraph dev - it handles persistence)
combined_graph = build_combined_graph().compile()
