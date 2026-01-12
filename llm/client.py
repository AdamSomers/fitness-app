import os
from dotenv import load_dotenv
import anthropic

load_dotenv()


def get_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


def generate_completion(
    system_prompt: str,
    user_message: str,
    max_tokens: int = 2000,
) -> str:
    client = get_client()
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=max_tokens,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    )
    return response.content[0].text


def generate_chat_completion(
    system_prompt: str,
    messages: list,
    max_tokens: int = 2000,
) -> str:
    """Generate completion for a multi-turn conversation."""
    client = get_client()
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=max_tokens,
        system=system_prompt,
        messages=messages,
    )
    return response.content[0].text
