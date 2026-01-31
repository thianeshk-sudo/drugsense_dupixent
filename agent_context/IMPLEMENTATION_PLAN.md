# Implementation Plan

## Folder Structure (IMPLEMENTED)

```
/home/icliniq/code/drugsense/
├── agent_context/              # Project documentation
├── backend/
│   ├── main.py                 # FastAPI app with SSE streaming
│   ├── langgraph.json          # LangGraph Studio config
│   ├── pyproject.toml          # Python dependencies
│   ├── .env.example            # Environment variables template
│   ├── src/
│   │   ├── state.py            # Agent state definitions
│   │   ├── config.py           # Knowledge base loader
│   │   ├── models.py           # LLM configuration (LiteLLM)
│   │   └── agents/
│   │       ├── retrieval/      # Retrieval agent (LLM-based extraction)
│   │       │   ├── graph.py
│   │       │   └── prompts/retrieval_prompt.txt
│   │       ├── answer/         # Answer agent
│   │       │   ├── graph.py
│   │       │   └── prompts/answer_prompt.txt
│   │       ├── followup/       # Follow-up question generator
│   │       │   ├── graph.py
│   │       │   └── prompts/followup_prompt.txt
│   │       └── combined/       # Main orchestration graph
│   │           └── graph.py
│   └── resources/
│       ├── llm_config.json     # Model configs per agent
│       └── knowledge/
│           └── kb.md           # Dupixent knowledge base (markdown)
└── DrugSense - Duxipent.pdf    # Requirements document
```

## Implementation Status: COMPLETE

### Phase 1: Project Setup ✅
- [x] pyproject.toml with dependencies
- [x] FastAPI skeleton with CORS
- [x] Folder structure created
- [x] LiteLLM configuration

### Phase 2: Resources ✅
- [x] llm_config.json (retrieval, answer, followup models)
- [x] Dupixent knowledge base (full markdown)
- [x] Agent prompts (3 prompts)

### Phase 3: Retrieval Agent ✅
- [x] LLM-based extraction from full KB
- [x] Outputs: intent_summary, content, secondary_topics

### Phase 4: Answer Agent ✅
- [x] Uses retrieved content from retrieval agent
- [x] Primary answer with embedded secondary sections
- [x] Unified markdown output

### Phase 5: Follow-up Generator ✅
- [x] Context-aware question generation
- [x] Constrained to KB topics

### Phase 6: Combined Graph ✅
- [x] Sequential flow: Retrieval → Answer → Followup
- [x] Memory checkpointer for sessions

### Phase 7: API & Streaming ✅
- [x] POST /v1/chat/completions (SSE streaming)
- [x] POST /v1/chat (non-streaming for testing)
- [x] GET /health

## API Contract

### Request
```json
POST /v1/chat/completions
{
  "message": "What are the side effects of Dupixent?",
  "thread_id": "user-session-123"
}
```

### SSE Response Events
```
event: retrieval
data: {"intent_summary": "User asking about side effects", "content": "...", "secondary_topics": [...]}

event: answer
data: {"chunk": "Dupixent"}

event: answer
data: {"chunk": " may"}

event: follow_up_questions
data: {"questions": ["How do I manage injection site reactions?", ...]}

event: done
data: {"thread_id": "user-session-123"}
```
