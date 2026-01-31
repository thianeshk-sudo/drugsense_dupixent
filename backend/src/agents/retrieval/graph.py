import re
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


def extract_xml_content(text: str, tag: str) -> str:
    """Extract content between XML tags."""
    pattern = f"<{tag}>(.*?)</{tag}>"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        return match.group(1).strip()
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
    content = response.content

    # Parse XML response
    identified_similarities = extract_xml_content(content, "identified_similarities")
    retrieved_facets = extract_xml_content(content, "retrieved_facets")
    verified_content = extract_xml_content(content, "verified_content")
    suggested_topics_str = extract_xml_content(content, "suggested_secondary_topics")

    # Convert pipe-separated topics to list
    suggested_secondary_topics = [
        topic.strip()
        for topic in suggested_topics_str.split("|")
        if topic.strip()
    ] if suggested_topics_str else []

    # Fallback if XML parsing fails
    if not verified_content:
        return {
            "identified_similarities": current_query,
            "retrieved_facets": "",
            "verified_content": content,
            "suggested_secondary_topics": [],
        }

    return {
        "identified_similarities": identified_similarities,
        "retrieved_facets": retrieved_facets,
        "verified_content": verified_content,
        "suggested_secondary_topics": suggested_secondary_topics,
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
