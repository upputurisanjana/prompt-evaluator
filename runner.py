"""Executes the student's prompt against a sample input via OpenRouter."""

import json
import os
import re
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

_client = OpenAI(
    api_key=os.environ["OPENROUTER_API_KEY"],
    base_url="https://openrouter.ai/api/v1",
)

RUNNER_MODEL = "deepseek/deepseek-r1"

_LEVEL_GEN_PROMPT = """You are a prompt-engineering course designer.
Generate a realistic task for Level {level} ({name}) of the Prompt Doctor exercise for the domain: {domain}.

Technique required at this level: {technique}
Principles being tested: {principles}

Return ONLY valid JSON with exactly these keys:
{{
  "task_description": "2-3 sentence instruction telling the student what their prompt must do",
  "sample_input":     "a realistic, domain-specific user message (1-3 sentences)",
  "pass_condition":   "one sentence describing what correct output looks like"
}}

Rules:
- task_description must require the technique for this level (not a previous one)
- sample_input must be plausible for the {domain} domain
- No markdown, no prose outside the JSON
"""


_GEN_MODEL = "google/gemma-3-4b-it"  # lightweight, low token cost

def generate_level(domain: str, level_obj: dict) -> dict:
    prompt = _LEVEL_GEN_PROMPT.format(
        domain=domain,
        level=level_obj["level"],
        name=level_obj["name"],
        technique=level_obj["technique"],
        principles=", ".join(level_obj["principles"]),
    )
    try:
        response = _client.chat.completions.create(
            model=_GEN_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=400,  # JSON output is small; cap to save credits
        )
        raw = response.choices[0].message.content or ""
        cleaned = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL)
        cleaned = re.sub(r"```(?:json)?|```", "", cleaned).strip()
        data = json.loads(cleaned)
        return {
            **level_obj,
            "task_description": data["task_description"],
            "sample_input":     data["sample_input"],
            "pass_condition":   data["pass_condition"],
        }
    except Exception as e:
        return {**level_obj, "task_description": f"[Generation failed: {e}]"}


def run(student_prompt: str, sample_input: str) -> str:
    """Send student_prompt + sample_input to the model; return raw text output."""
    response = _client.chat.completions.create(
        model=RUNNER_MODEL,
        messages=[
            {"role": "system", "content": student_prompt},
            {"role": "user", "content": sample_input},
        ],
        max_tokens=512,
    )
    return response.choices[0].message.content or ""
