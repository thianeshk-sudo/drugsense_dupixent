# DrugSense - Dupixent Information Agent

AI-powered agent that provides comprehensive, medically-informed answers about Dupixent (dupilumab) with contextual follow-up suggestions.

## Overview

DrugSense delivers three-layer responses:
1. **Primary Answer** - Direct response to user's question
2. **Secondary Context** - 2-4 related sections addressing common concerns
3. **Follow-up Questions** - 3-5 contextually relevant suggestions

## Architecture

The system uses a **3-agent pipeline** built with LangGraph:

```
User Query → Retrieval Agent → Answer Agent → Follow-up Generator
```

### Agent Pipeline

**1. Retrieval Agent**
- Extracts relevant content from Dupixent knowledge base
- Outputs: intent summary, retrieved content, secondary topics
- Streams retrieval results for transparency UI

**2. Answer Agent**
- Generates unified markdown response with primary + secondary sections
- Uses retrieved content and suggested topics
- Streams answer token-by-token

**3. Follow-up Generator**
- Creates 3-5 contextually relevant questions
- Ensures questions are answerable from knowledge base

## API Endpoints

### Stateless (Middleware-managed sessions)
- `POST /v1/stateless/chat/completions` - Streaming SSE
- `POST /v1/stateless/chat` - Non-streaming JSON

### Stateful (Checkpointer-managed sessions)
- `POST /v1/chat/completions` - Streaming SSE with thread_id
- `POST /v1/chat` - Non-streaming JSON with thread_id

### Health
- `GET /health` - Health check

## SSE Events

Streaming endpoints emit:
- `retrieval` - Intent, content, topics
- `answer` - Token-by-token streaming
- `follow_up_questions` - Suggested questions
- `done` - Completion signal
- `error` - Error messages

## Tech Stack

- **Framework**: FastAPI + LangGraph
- **LLM**: LiteLLM (multi-provider support)
- **State Management**: MemorySaver (in-memory checkpointer)
- **Observability**: LangSmith + Phoenix AI
- **Package Manager**: UV

## Project Structure

```
backend/
├── src/
│   ├── agents/
│   │   ├── retrieval/    # Retrieval agent
│   │   ├── answer/       # Answer agent
│   │   ├── followup/     # Follow-up generator
│   │   └── combined/     # Combined graph
│   ├── config.py         # KB loader & topics
│   ├── state.py          # AgentState schema
│   └── models.py         # Pydantic models
├── resources/
│   ├── knowledge/        # Dupixent knowledge base
│   └── prompts/          # Agent prompts
├── main.py               # FastAPI application
├── pyproject.toml        # Dependencies
└── Dockerfile            # Cloud Run deployment
```

## Quick Start

### Local Development

```bash
# Install dependencies
uv sync

# Set environment variables
cp .env.example .env
# Edit .env with your API keys

# Run server
uv run uvicorn main:app --reload --port 8000
```

### Docker

```bash
# Build image
docker build -t drugsense-backend .

# Run container
docker run -p 8080:8080 --env-file .env drugsense-backend
```

### Cloud Run Deployment

See [CLOUD_RUN_DEPLOYMENT.md](./CLOUD_RUN_DEPLOYMENT.md) for detailed deployment instructions.

Quick deploy:
```bash
gcloud run deploy drugsense-backend \
  --source . \
  --region us-central1 \
  --set-env-vars "LITELLM_BASE_URL=..." \
  --set-env-vars "LITELLM_MASTER_KEY=..." \
  --memory 1Gi
```

## Environment Variables

Required:
- `LITELLM_BASE_URL` - LiteLLM API endpoint
- `LITELLM_MASTER_KEY` - LiteLLM API key

Optional (Observability):
- `LANGSMITH_API_KEY` - LangSmith tracing
- `LANGSMITH_TRACING` - Enable tracing (true/false)
- `LANGSMITH_PROJECT` - Project name
- `PHOENIX_HTTP_ENDPOINT` - Phoenix AI endpoint
- `PHOENIX_PROJECT_NAME` - Phoenix project name

## Example Request

```bash
curl -X POST http://localhost:8000/v1/stateless/chat \
  -H "Content-Type: application/json" \
  -d '{
    "userId": "user123",
    "timestamp": "2026-02-01T10:00:00Z",
    "specialty": "rxnext-basic",
    "queries": [
      {
        "questionNo": "1",
        "question": "What is Dupixent used for?"
      }
    ]
  }'
```

## Response Format

```json
{
  "userId": "user123",
  "timestamp": "2026-02-01T10:00:05Z",
  "specialty": "rxnext-basic",
  "queries": [
    {
      "questionNo": "1",
      "question": "What is Dupixent used for?",
      "answer": "# Primary Answer\n...\n\n## Related Information\n...",
      "followupQuestions": [
        "How is Dupixent administered?",
        "What are common side effects?",
        "Is Dupixent safe during pregnancy?"
      ]
    }
  ]
}
```

## Development

### Run Tests
```bash
uv run pytest
```

### Verify Checkpointer
```bash
uv run python verify_checkpointer.py
```

## License

Proprietary - iCliniq
