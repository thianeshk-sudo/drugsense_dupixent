import json
from pathlib import Path
from langchain_core.messages import HumanMessage
from langgraph.graph import StateGraph, END

from src.state import AgentState
from src.models import get_model
from src.config import get_knowledge_topics

PROMPT_PATH = Path(__file__).parent / "prompts" / "followup_prompt.txt"


def load_prompt() -> str:
    return PROMPT_PATH.read_text()


def get_last_human_message(messages: list) -> str:
    """Get the content of the last HumanMessage from messages list."""
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            return msg.content
    return ""


async def followup_node(state: AgentState) -> dict:
    """Generate follow-up questions based on conversation context."""
    model = get_model("followup")
    prompt_template = load_prompt()

    # Get current query from messages
    messages = state.get("messages", [])
    current_query = get_last_human_message(messages)

    primary_answer = state.get("answer", "")
    knowledge_topics = get_knowledge_topics()

    prompt = prompt_template.format(
        query=current_query,
        answer=primary_answer,
        knowledge_topics=", ".join(knowledge_topics)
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
            "follow_up_questions": result.get("follow_up_questions", [])[:5]
        }
    except json.JSONDecodeError:
        return {
            "follow_up_questions": [
                "What are the common side effects of Dupixent?",
                "How do I properly administer Dupixent?",
                "What should I do if I miss a dose?",
            ]
        }


def build_followup_graph() -> StateGraph:
    """Build the follow-up question generator graph."""
    graph = StateGraph(AgentState)

    graph.add_node("followup", followup_node)
    graph.add_edge("followup", END)
    graph.set_entry_point("followup")

    return graph.compile()


# Export compiled graph
followup_graph = build_followup_graph()
