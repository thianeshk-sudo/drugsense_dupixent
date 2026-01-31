from pathlib import Path
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import StateGraph, END

from src.state import AgentState
from src.models import get_model

PROMPT_PATH = Path(__file__).parent / "prompts" / "answer_prompt.txt"


def load_prompt() -> str:
    return PROMPT_PATH.read_text()


def get_last_human_message(messages: list) -> str:
    """Get the content of the last HumanMessage from messages list."""
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            return msg.content
    return ""


async def answer_node(state: AgentState) -> dict:
    """Generate unified markdown answer with embedded secondary intents."""
    model = get_model("answer")
    prompt_template = load_prompt()

    # Get current query from messages
    messages = state.get("messages", [])
    current_query = get_last_human_message(messages)

    # Use verified_content from retrieval (contains all comprehensive info)
    context = state.get("verified_content", "")
    secondary_topics = state.get("suggested_secondary_topics", [])

    prompt = prompt_template.format(
        query=current_query,
        context=context,
        secondary_topics=", ".join(secondary_topics[:4]) if secondary_topics else "general safety, usage tips"
    )

    response = await model.ainvoke([HumanMessage(content=prompt)])
    answer_content = response.content.strip()

    # Return answer and add to messages (add_messages reducer will append)
    return {
        "answer": answer_content,
        "messages": [AIMessage(content=answer_content)],
    }


def build_answer_graph() -> StateGraph:
    """Build the answer agent graph."""
    graph = StateGraph(AgentState)

    graph.add_node("answer", answer_node)
    graph.add_edge("answer", END)
    graph.set_entry_point("answer")

    return graph.compile()


# Export compiled graph
answer_graph = build_answer_graph()
