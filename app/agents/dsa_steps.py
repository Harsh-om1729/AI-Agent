"""Agent: problem text -> 5 guided steps (uses the shared call_llm)."""
import json

from app import config
from app.llm.client import NoProviderError, call_llm
from app.llm.prompts import dsa_steps as prompt

DEMO_FILE = config.DATA_DIR / "sample_two_sum.json"


def demo_steps() -> dict:
    """Two Sum, ready-made. Used for the instant demo and when no API key is set."""
    data = json.loads(DEMO_FILE.read_text(encoding="utf-8"))
    data["provider"] = "demo"
    return data


def make_steps(problem: str) -> dict:
    """Ask the AI for guided steps. Raises LLMError if every provider fails."""
    try:
        data, provider = call_llm(prompt.NAME, prompt.SYSTEM_PROMPT, f"DSA problem:\n{problem}", prompt.validate)
    except NoProviderError:
        data = demo_steps()
        data["provider"] = "demo (add an API key in .env for real problems)"
        return data
    if data.get("blanks") and "code" not in data["blanks"]:
        prompt.build_blanks(data)
    data["provider"] = provider
    return data
