import json
import uuid
import asyncio
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import MemorySaver

from src.agents.combined.graph import create_combined_graph_with_checkpointer

app = FastAPI(title="DrugSense - Dupixent", version="0.1.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared checkpointer for conversation memory
checkpointer = MemorySaver()
combined_graph = create_combined_graph_with_checkpointer(checkpointer)


class ChatRequest(BaseModel):
    message: str
    thread_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    thread_id: str


def format_sse(event: str, data: dict) -> str:
    """Format data as Server-Sent Event."""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


async def stream_generator(request: ChatRequest) -> AsyncGenerator[str, None]:
    """Stream events from agent graph execution with token-by-token answer streaming."""
    thread_id = request.thread_id or str(uuid.uuid4())

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    # Input: only messages - query is added as HumanMessage
    input_data = {
        "messages": [HumanMessage(content=request.message)],
    }

    try:
        async for event in combined_graph.astream_events(
            input=input_data,
            config=config,
            version="v2",
        ):
            event_type = event.get("event", "")
            name = event.get("name", "")
            metadata = event.get("metadata", {})

            # Stream node completion events
            if event_type == "on_chain_end":
                output = event.get("data", {}).get("output", {})

                if name == "retrieval":
                    # Stream retrieval results in 3-category format
                    # "Here's what I've gathered" UI
                    yield format_sse("retrieval", {
                        "identified_similarities": output.get("identified_similarities", []),
                        "retrieved_facets": output.get("retrieved_facets", ""),
                        "verified_content": output.get("verified_content", ""),
                    })

                elif name == "followup":
                    yield format_sse("follow_up_questions", {
                        "questions": output.get("follow_up_questions", []),
                    })

            # Token-by-token streaming for answer generation ONLY
            elif event_type == "on_chat_model_stream":
                # Filter to only answer node using langgraph_node metadata
                langgraph_node = metadata.get("langgraph_node", "")
                if langgraph_node == "answer":
                    chunk = event.get("data", {}).get("chunk")
                    if chunk and hasattr(chunk, "content") and chunk.content:
                        yield format_sse("answer", {
                            "chunk": chunk.content,
                        })

        # Signal completion
        yield format_sse("done", {"thread_id": thread_id})

    except asyncio.CancelledError:
        yield format_sse("error", {"message": "Request cancelled"})
    except Exception as e:
        yield format_sse("error", {"message": str(e)})


@app.post("/v1/chat/completions")
async def chat_completions(request: ChatRequest):
    """Stream chat completions with SSE."""
    return StreamingResponse(
        stream_generator(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@app.post("/v1/chat")
async def chat(request: ChatRequest) -> ChatResponse:
    """Non-streaming chat endpoint for testing."""
    thread_id = request.thread_id or str(uuid.uuid4())

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    # Input: only messages - query is added as HumanMessage
    input_data = {
        "messages": [HumanMessage(content=request.message)],
    }

    result = await combined_graph.ainvoke(input=input_data, config=config)

    # Build response
    response_parts = []
    response_parts.append(result.get("answer", ""))
    response_parts.append("")
    response_parts.append("---")
    response_parts.append("**You might also want to know:**")
    for q in result.get("follow_up_questions", []):
        response_parts.append(f"- {q}")

    return ChatResponse(
        response="\n".join(response_parts),
        thread_id=thread_id,
    )


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
