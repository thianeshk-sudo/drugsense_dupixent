import json
from pathlib import Path
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, END

from src.state import AgentState
from src.models import get_model
from src.config import get_knowledge_as_text

PROMPT_PATH = Path(__file__).parent / "prompts" / "retrieval_prompt.txt"


def load_prompt() -> str:
    return PROMPT_PATH.read_text()


def get_last_human_message(messages: list) -> str:
    """Get the content of the last HumanMessage from messages list."""
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            return msg.content
    return ""


async def retrieval_node(state: AgentState) -> dict:
    """Extract relevant information from knowledge base using LLM."""
    model = get_model("retrieval")
    prompt_template = load_prompt()

    knowledge_base = get_knowledge_as_text()

    # Get current query from messages
    messages = state.get("messages", [])
    current_query = get_last_human_message(messages)

    prompt = prompt_template.format(
        knowledge_base=knowledge_base,
        query=current_query
    )

    response = await model.ainvoke([HumanMessage(content=prompt)])

    # Parse JSON response
    try:
        content = response.content
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]

        result = json.loads(content.strip())

        return {
            "identified_similarities": result.get("identified_similarities", []),
            "retrieved_facets": result.get("retrieved_facets", ""),
            "verified_content": result.get("verified_content", ""),
            "suggested_secondary_topics": result.get("suggested_secondary_topics", []),
        }
    except json.JSONDecodeError:
        return {
            "identified_similarities": [current_query],
            "retrieved_facets": response.content,
            "verified_content": response.content,
            "suggested_secondary_topics": [],
        }


def build_retrieval_graph() -> StateGraph:
    """Build the retrieval agent graph."""
    graph = StateGraph(AgentState)

    graph.add_node("retrieve", retrieval_node)
    graph.add_edge("retrieve", END)
    graph.set_entry_point("retrieve")

    return graph.compile()


# Export compiled graph
retrieval_graph = build_retrieval_graph()
