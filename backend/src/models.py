import os
import json
from pathlib import Path
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("LITELLM_BASE_URL", "http://localhost:4000")
API_KEY = os.getenv("LITELLM_MASTER_KEY", "")

# Load LLM config
CONFIG_PATH = Path(__file__).parent.parent / "resources" / "llm_config.json"
with open(CONFIG_PATH) as f:
    LLM_CONFIG = json.load(f)


def get_model(agent_type: str = "answer") -> ChatOpenAI:
    """Get configured model for a specific agent type."""
    config = LLM_CONFIG["models"].get(agent_type, LLM_CONFIG["models"]["answer"])

    return ChatOpenAI(
        model=config["model_name"],
        openai_api_base=BASE_URL,
        api_key=API_KEY,
        temperature=config.get("temperature", 0.3),
        max_tokens=config.get("max_tokens", 4096),
    )
