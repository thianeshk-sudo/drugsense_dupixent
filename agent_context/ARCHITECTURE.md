# DrugSense Architecture

## Agent Pipeline

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           USER QUERY                                     │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      1. RETRIEVAL AGENT                                  │
│  ─────────────────────────────────────────────────────────────────────  │
│  Input: User query + Full Dupixent knowledge base                        │
│  Output:                                                                 │
│    • user_intent_summary: What the user is asking about                  │
│    • retrieved_content: Relevant KB content for the query                │
│    • suggested_secondary_topics: Related topics (2-4)                    │
│  ─────────────────────────────────────────────────────────────────────  │
│  Streams: Retrieval results (intent, content, topics)                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         2. ANSWER AGENT                                  │
│  ─────────────────────────────────────────────────────────────────────  │
│  Input: User query + Retrieved content + Secondary topics                │
│  Output:                                                                 │
│    • answer: Unified markdown with primary answer + secondary sections   │
│  ─────────────────────────────────────────────────────────────────────  │
│  Streams: Answer text token-by-token                                     │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    3. FOLLOW-UP GENERATOR                                │
│  ─────────────────────────────────────────────────────────────────────  │
│  Input: User query + Generated answer + Knowledge topics                 │
│  Output:                                                                 │
│    • follow_up_questions: List of 3-5 suggested questions                │
│  ─────────────────────────────────────────────────────────────────────  │
│  Constraint: Questions must be answerable from knowledge base            │
└─────────────────────────────────────────────────────────────────────────┘
```

## Design Decisions

### Retrieval Agent (LLM-based extraction)
- Extracts relevant content from full KB based on query
- Provides intent summary and secondary topics for transparency UI
- No keyword extraction (full KB passed, LLM extracts contextually)

### Why This Approach
1. Retrieval step provides focused context to answer agent
2. Streams retrieval output for transparency UI
3. Secondary topics guide answer structure

## State Schema

```python
class AgentState(TypedDict):
    # Input
    messages: List[Message]
    query: str

    # Retrieval outputs
    user_intent_summary: str
    retrieved_content: str
    suggested_secondary_topics: List[str]

    # Answer output (single coherent markdown)
    answer: str

    # Follow-up
    follow_up_questions: List[str]
```

## SSE Event Types
Events streamed to frontend:
- `retrieval` - Intent summary, retrieved content, secondary topics
- `answer` - Token-by-token answer streaming
- `follow_up_questions` - Suggested questions
- `done` - Completion signal
