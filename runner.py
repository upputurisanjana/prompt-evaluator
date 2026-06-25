"""Executes the student's prompt against a sample input via OpenRouter."""

import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

_client = OpenAI(
    api_key=os.environ["OPENROUTER_API_KEY"],
    base_url="https://openrouter.ai/api/v1",
)

RUNNER_MODEL = "deepseek/deepseek-r1"


def run(student_prompt: str, sample_input: str) -> str:
    """Send student_prompt + sample_input to the model; return raw text output."""
    response = _client.chat.completions.create(
        model=RUNNER_MODEL,
        messages=[
            {"role": "system", "content": student_prompt},
            {"role": "user", "content": sample_input},
        ],
    )
    return response.choices[0].message.content or ""
