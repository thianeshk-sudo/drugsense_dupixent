# DrugSense - Dupixent Agent

## Project Purpose
Build an AI agent that answers questions about the drug **Dupixent** (dupilumab) with a structured, multi-layer response format.

## Target User
Health-conscious users seeking reliable medication information who may have related concerns but don't always know what questions to ask.

## Response Structure (Three Layers)

### 1. Primary Answer Layer
- Direct response to the user's stated question
- Sourced from verified medical knowledge base
- Professional, US physician-like tone with empathy
- Clear and concise

### 2. Secondary Intent Layer ("Side Roads")
- 2-4 contextual sections addressing common follow-up concerns
- Each section has:
  - Clear category header (e.g., "Important Side Effects to Know", "Who Should Avoid This?")
  - 3-5 bullet points of relevant information
  - Formatted for scannability
- Distinguishes between common/mild vs rare/serious concerns
- Includes guardrails: "This is educational information, not medical advice"

### 3. Follow-Up Question Layer
- 3-5 contextually relevant follow-up questions
- Must remain within knowledge database scope
- Formatted as clickable suggestions
- Mix of: clarification questions, deeper dives, related topics
- Personalized to user's apparent concerns

## "Thinking Process" UI (Transparency Feature)
The system should show users its reasoning with three expandable sections:
1. **Identified similarities** - Keywords/concepts extracted from query
2. **Retrieved facets related to user intent** - What was retrieved from knowledge base
3. **Verified medical accuracy and constructed your answer** - Final answer construction

## Features NOT to Include
1. Citations (no source references)
2. "Connect with a doctor" feature

## Special Requirements
- Must handle timeline-based questions (e.g., "updates about Dupixent in 2024")
- Knowledge must be clinically approved sources
