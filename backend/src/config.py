from pathlib import Path

RESOURCES_PATH = Path(__file__).parent.parent / "resources"
KNOWLEDGE_PATH = RESOURCES_PATH / "knowledge" / "kb.md"


def get_knowledge_as_text() -> str:
    """Get the full knowledge base as text for LLM consumption.

    Returns the complete KB - the answer agent will use this
    directly to generate contextual responses.
    """
    with open(KNOWLEDGE_PATH, encoding="utf-8") as f:
        return f.read()


def get_knowledge_topics() -> list[str]:
    """Get high-level topics from the KB for follow-up question generation."""
    return [
        "Indications and Usage",
        "Dosage and Administration",
        "Side Effects and Adverse Reactions",
        "Warnings and Precautions",
        "Drug Interactions",
        "Use in Pregnancy and Breastfeeding",
        "Pediatric Use",
        "Clinical Studies and Efficacy",
        "Storage and Handling",
        "Patient Counseling",
        "Q&A - Real Patient Questions",
        "Dupixent Timeline and Approvals",
        "Market Competitors"
    ]
