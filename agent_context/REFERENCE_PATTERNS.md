# Reference Patterns from unified_tes

## SSE Streaming (FastAPI)

Reference: `/home/icliniq/code/unified_tes/backend/main.py`

```python
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

app = FastAPI()

@app.post("/v1/chat/completions")
async def chat_completions(request: ChatRequest):
    return StreamingResponse(
        stream_generator(request),
        media_type="text/event-stream"
    )

async def stream_generator(request):
    """Stream events from agent graph execution"""
    async for event in agent_graph.astream_events(
        input={"messages": [HumanMessage(content=request.message)]},
        config={"configurable": {"thread_id": request.thread_id}},
        version="v1"
    ):
        # Filter events by type
        if event["event"] == "on_chain_end":
            node_name = event.get("name", "")
            if node_name in STREAMABLE_NODES:
                yield format_sse(node_name, event["data"]["output"])

        elif event["event"] == "on_chat_model_stream":
            if event["name"] == "generate_response":
                chunk = event["data"]["chunk"].content
                yield format_sse("answer_stream", {"chunk": chunk})

    yield format_sse("done", {})

def format_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"
```

## LLM Configuration

Reference: `/home/icliniq/code/unified_tes/backend/models.py`

```python
from langchain_openai import ChatOpenAI
import os

BASE_URL = os.getenv("LITELLM_BASE_URL")
API_KEY = os.getenv("LITELLM_MASTER_KEY")

def get_model(model_name: str = "claude-haiku-primary") -> ChatOpenAI:
    return ChatOpenAI(
        model_name=model_name,
        openai_api_base=BASE_URL,
        api_key=API_KEY
    )
```

## LangGraph Agent Pattern

```python
from langgraph.graph import StateGraph, END

def build_graph():
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("retrieval", retrieval_node)
    graph.add_node("answer", answer_node)
    graph.add_node("followup", followup_node)

    # Add edges
    graph.add_edge("retrieval", "answer")
    graph.add_edge("answer", "followup")
    graph.add_edge("followup", END)

    graph.set_entry_point("retrieval")

    return graph.compile()
```

## Prompt Loading Pattern

```python
from pathlib import Path

def load_prompt(filename: str) -> str:
    prompt_path = Path(__file__).parent / "prompts" / filename
    return prompt_path.read_text()
```

## Tool Binding Pattern

```python
from langchain_core.tools import tool

@tool
def retrieve_context(query: str) -> str:
    """Retrieve relevant context from the Dupixent knowledge base."""
    # Implementation
    pass

# Bind to model
model_with_tools = model.bind_tools([retrieve_context])
```
