from typing import TypedDict, List, Annotated
from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    # Conversation history (HumanMessage + AIMessage pairs)
    messages: Annotated[List[AnyMessage], add_messages]

    # Retrieval outputs (3 categories for "Here's what I've gathered" UI)
    identified_similarities: List[str]  # Keywords/concepts matched
    retrieved_facets: str               # Retrieved content related to user intent
    verified_content: str               # Verified and constructed answer content

    # Secondary topics for answer generation
    suggested_secondary_topics: List[str]

    # Answer output (single coherent markdown)
    answer: str

    # Follow-up
    follow_up_questions: List[str]
