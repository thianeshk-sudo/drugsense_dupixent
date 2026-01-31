# Agent Context - DrugSense Dupixent

This folder contains all context needed to quickly understand and continue development on the DrugSense Dupixent agent.

## Quick Start

Read these files in order:
1. **PROJECT_OVERVIEW.md** - What we're building and requirements
2. **ARCHITECTURE.md** - System design and agent pipeline
3. **IMPLEMENTATION_PLAN.md** - Folder structure and phases

## File Index

| File | Purpose |
|------|---------|
| `PROJECT_OVERVIEW.md` | Requirements from PDF, response structure, features |
| `ARCHITECTURE.md` | Agent pipeline, state schema, SSE events |
| `REFERENCE_PATTERNS.md` | Code patterns from unified_tes (SSE, LangGraph, etc.) |
| `DUPIXENT_KNOWLEDGE.md` | Knowledge base structure and categories |
| `IMPLEMENTATION_PLAN.md` | Folder structure, phases, API contract |
| `PROMPTS_DRAFT.md` | Draft prompts for all three agents |

## Key Decisions

1. **Retrieval Agent (LLM-based)**
   - Extracts relevant content from full KB
   - Provides intent summary and secondary topics
   - No keyword extraction needed

2. **Two Response Layers**
   - Primary Answer with embedded secondary sections (markdown)
   - Follow-up Questions (3-5 suggestions)

3. **Pipeline**
   - Query → Retrieval → Answer → Follow-up

## Reference Project
`/home/icliniq/code/unified_tes` - Use for SSE streaming patterns only

## Not Included (per requirements)
- Citations
- "Connect with a doctor" feature
