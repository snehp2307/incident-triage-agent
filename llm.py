
import os
import json
from pathlib import Path
from openai import OpenAI


# Load .env
def load_env():
    env_file = Path(__file__).parent / ".env"

    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()

            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())


load_env()


# Initialize AI client
client = OpenAI(
    api_key=os.environ["LLM_API_KEY"],
    base_url=os.getenv("LLM_BASE_URL") or None
)


# Ask AI
def ask(messages, tools):
    response = client.chat.completions.create(
        model=os.environ["LLM_MODEL"],
        messages=messages,
        tools=tools
    )

    message = response.choices[0].message

    calls = [
        {
            "id": call.id,
            "name": call.function.name,
            "args": json.loads(call.function.arguments or "{}")
        }
        for call in (message.tool_calls or [])
    ]

    return message.model_dump(exclude_none=True), calls
