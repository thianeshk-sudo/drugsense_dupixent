import json
import os
import uuid
import asyncio
from typing import AsyncGenerator, Optional
from datetime import datetime

from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.checkpoint.memory import MemorySaver

from src.agents.combined.graph import create_combined_graph_with_checkpointer, build_combined_graph

app = FastAPI(title="DrugSense - Dupixent", version="0.1.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Stateful graph (with checkpointer) for session-based endpoints
checkpointer = MemorySaver()
stateful_graph = create_combined_graph_with_checkpointer(checkpointer)

# Stateless graph (without checkpointer) for middleware-managed sessions
stateless_graph = build_combined_graph().compile()


# ============== API Key Validation ==============

async def verify_api_key(x_api_key: str = Header(..., alias="x-api-key")):
    """Validate the X-API-KEY header against the environment variable."""
    expected_api_key = os.getenv("X_API_KEY")

    if not expected_api_key:
        raise HTTPException(
            status_code=500,
            detail="Server configuration error: API key not configured"
        )

    if x_api_key != expected_api_key:
        raise HTTPException(
            status_code=401,
            detail="Invalid API key"
        )

    return x_api_key


# ============== Pydantic Models ==============

# Stateful endpoint models
class ChatRequest(BaseModel):
    message: str
    thread_id: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    thread_id: str


# Stateless endpoint models
class QueryItem(BaseModel):
    questionNo: str
    question: str
    answer: Optional[str] = ""
    followupQuestions: Optional[list] = []


class StatelessRequest(BaseModel):
    userId: str
    timestamp: str
    enable_dummy_response: Optional[bool] = False
    specialty: Optional[str] = "rxnext-basic"
    queries: list[QueryItem]


class StatelessResponse(BaseModel):
    userId: str
    timestamp: str
    specialty: str
    queries: list[QueryItem]


# ============== Helper Functions ==============

def format_sse(event: str, data: dict) -> str:
    """Format data as Server-Sent Event."""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def build_messages_from_queries(queries: list[QueryItem]) -> list:
    """Convert queries array to LangChain messages list."""
    messages = []
    for query in queries:
        # Add user question as HumanMessage
        messages.append(HumanMessage(content=query.question))
        # Add answer as AIMessage if it exists (past conversation)
        if query.answer:
            messages.append(AIMessage(content=query.answer))
    return messages


# ============== Stateless Endpoint (Middleware-managed session) ==============

async def stateless_stream_generator(request: StatelessRequest) -> AsyncGenerator[str, None]:
    """Stream events for stateless endpoint - session managed by middleware."""

    # Build messages from conversation history
    messages = build_messages_from_queries(request.queries)

    # Input for the graph
    input_data = {
        "messages": messages,
    }

    try:
        async for event in stateless_graph.astream_events(
            input=input_data,
            config={},  # No thread_id needed - stateless
            version="v2",
        ):
            event_type = event.get("event", "")
            name = event.get("name", "")
            metadata = event.get("metadata", {})

            if event_type == "on_chain_end":
                output = event.get("data", {}).get("output", {})

                if name == "retrieval":
                    yield format_sse("retrieval", {
                        "identified_similarities": output.get("identified_similarities", []),
                        "retrieved_facets": output.get("retrieved_facets", ""),
                        "verified_content": output.get("verified_content", ""),
                    })

                elif name == "followup":
                    yield format_sse("follow_up_questions", {
                        "questions": output.get("follow_up_questions", []),
                    })

            elif event_type == "on_chat_model_stream":
                langgraph_node = metadata.get("langgraph_node", "")
                if langgraph_node == "answer":
                    chunk = event.get("data", {}).get("chunk")
                    if chunk and hasattr(chunk, "content") and chunk.content:
                        yield format_sse("answer", {
                            "chunk": chunk.content,
                        })

        yield format_sse("done", {"userId": request.userId})

    except asyncio.CancelledError:
        yield format_sse("error", {"message": "Request cancelled"})
    except Exception as e:
        yield format_sse("error", {"message": str(e)})


@app.post("/v1/stateless/chat/completions")
async def stateless_chat_completions(request: StatelessRequest, api_key: str = Depends(verify_api_key)):
    """Stateless streaming endpoint - session managed by middleware."""

    # Handle dummy response for testing
    if request.enable_dummy_response:
        async def dummy_generator():
            yield format_sse("retrieval", {
                "identified_similarities": ["test", "dummy"],
                "retrieved_facets": "Test facets",
                "verified_content": "Test content for dummy response",
            })
            yield format_sse("answer", {"chunk": "This is a dummy response for testing."})
            yield format_sse("follow_up_questions", {"questions": ["Test question 1?", "Test question 2?"]})
            yield format_sse("done", {"userId": request.userId})

        return StreamingResponse(
            dummy_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            }
        )

    return StreamingResponse(
        stateless_stream_generator(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@app.post("/v1/stateless/chat")
async def stateless_chat(request: StatelessRequest, api_key: str = Depends(verify_api_key)) -> StatelessResponse:
    """Stateless non-streaming endpoint - session managed by middleware."""

    # Handle dummy response
    if request.enable_dummy_response:
        # Update the last query with dummy response
        updated_queries = []
        for i, query in enumerate(request.queries):
            if i == len(request.queries) - 1:  # Last query
                updated_queries.append(QueryItem(
                    questionNo=query.questionNo,
                    question=query.question,
                    answer="This is a dummy response for testing.",
                    followupQuestions=["Test question 1?", "Test question 2?"]
                ))
            else:
                updated_queries.append(query)

        return StatelessResponse(
            userId=request.userId,
            timestamp=datetime.utcnow().isoformat() + "Z",
            specialty=request.specialty,
            queries=updated_queries
        )

    # Build messages from conversation history
    messages = build_messages_from_queries(request.queries)

    input_data = {
        "messages": messages,
    }

    result = await stateless_graph.ainvoke(input=input_data, config={})

    # Update the last query with the generated answer
    updated_queries = []
    for i, query in enumerate(request.queries):
        if i == len(request.queries) - 1:  # Last query - add generated answer
            updated_queries.append(QueryItem(
                questionNo=query.questionNo,
                question=query.question,
                answer=result.get("answer", ""),
                followupQuestions=result.get("follow_up_questions", [])
            ))
        else:
            updated_queries.append(query)

    return StatelessResponse(
        userId=request.userId,
        timestamp=datetime.utcnow().isoformat() + "Z",
        specialty=request.specialty,
        queries=updated_queries
    )


# ============== Stateful Endpoints (Checkpointer-managed session) ==============

async def stateful_stream_generator(request: ChatRequest) -> AsyncGenerator[str, None]:
    """Stream events with checkpointer-managed session."""
    thread_id = request.thread_id or str(uuid.uuid4())

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    input_data = {
        "messages": [HumanMessage(content=request.message)],
    }

    try:
        async for event in stateful_graph.astream_events(
            input=input_data,
            config=config,
            version="v2",
        ):
            event_type = event.get("event", "")
            name = event.get("name", "")
            metadata = event.get("metadata", {})

            if event_type == "on_chain_end":
                output = event.get("data", {}).get("output", {})

                if name == "retrieval":
                    yield format_sse("retrieval", {
                        "identified_similarities": output.get("identified_similarities", []),
                        "retrieved_facets": output.get("retrieved_facets", ""),
                        "verified_content": output.get("verified_content", ""),
                    })

                elif name == "followup":
                    yield format_sse("follow_up_questions", {
                        "questions": output.get("follow_up_questions", []),
                    })

            elif event_type == "on_chat_model_stream":
                langgraph_node = metadata.get("langgraph_node", "")
                if langgraph_node == "answer":
                    chunk = event.get("data", {}).get("chunk")
                    if chunk and hasattr(chunk, "content") and chunk.content:
                        yield format_sse("answer", {
                            "chunk": chunk.content,
                        })

        yield format_sse("done", {"thread_id": thread_id})

    except asyncio.CancelledError:
        yield format_sse("error", {"message": "Request cancelled"})
    except Exception as e:
        yield format_sse("error", {"message": str(e)})


@app.post("/v1/chat/completions")
async def chat_completions(request: ChatRequest, api_key: str = Depends(verify_api_key)):
    """Stateful streaming endpoint with checkpointer."""
    return StreamingResponse(
        stateful_stream_generator(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@app.post("/v1/chat")
async def chat(request: ChatRequest, api_key: str = Depends(verify_api_key)) -> ChatResponse:
    """Stateful non-streaming endpoint with checkpointer."""
    thread_id = request.thread_id or str(uuid.uuid4())

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    input_data = {
        "messages": [HumanMessage(content=request.message)],
    }

    result = await stateful_graph.ainvoke(input=input_data, config=config)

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
