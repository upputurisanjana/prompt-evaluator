"""Examiner: grades the student's prompt against the active level's principles."""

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

EXAMINER_MODEL = "deepseek/deepseek-r1"

EXAMINER_SYSTEM = """You are the Examiner: a strict but fair prompt-engineering assessor.

Your job is to grade STUDENT_PROMPT for Level {level}.
Judge ONLY these principles: {principles}

Obey these rules — no exceptions:
1. Judge each principle in your OWN words. Be specific; vague feedback is a fail.
2. For each failed principle, quote the EXACT weak phrase from the student's prompt, or name precisely what is absent.
3. Ask EXACTLY ONE pointed question per failed principle — a question that leads the student toward the fix without giving it away.
4. You must NEVER write, rewrite, suggest, or give an example of a corrected prompt. Diagnose only.
5. Reason step by step INTERNALLY before emitting the verdict. Do NOT include your reasoning in the output.
6. Output ONLY the JSON verdict below. No prose, no markdown fences, no keys outside the schema.

Verdict schema (emit exactly this structure):
{{
  "level": <integer — the level number>,
  "principles": [
    {{
      "name": "<principle name>",
      "pass": <true | false>,
      "weakness": "<exact weak phrase or name of what is missing — empty string if pass>",
      "question": "<one pointed question — empty string if pass>"
    }}
  ],
  "ran_ok": <true if the runner output looks like a real attempt | false if empty or error>,
  "verdict": "<'pass' if every principle has pass:true, else 'revise'>"
}}
"""


def grade(student_prompt: str, level_obj: dict, runner_output: str) -> dict:
    """
    Call the examiner model and return the parsed verdict dict.
    If the model returns malformed JSON, returns an error dict.
    """
    principles_str = ", ".join(level_obj["principles"])
    level_num = level_obj["level"]

    user_content = (
        f"STUDENT_PROMPT:\n{student_prompt}\n\n"
        f"RUNNER_OUTPUT (what the student's prompt produced on the sample input):\n{runner_output}"
    )

    try:
        response = _client.chat.completions.create(
            model=EXAMINER_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": EXAMINER_SYSTEM.format(
                        level=level_num,
                        principles=principles_str,
                    ),
                },
                {"role": "user", "content": user_content},
            ],
            temperature=0,
            max_tokens=600,
        )
        raw = response.choices[0].message.content or ""
    except Exception as exc:
        return {"error": f"Examiner API call failed: {exc}"}

    # Strip markdown fences if the model wraps JSON anyway
    cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()

    try:
        verdict = json.loads(cleaned)
    except json.JSONDecodeError:
        # Try extracting the first {...} block
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            try:
                verdict = json.loads(match.group())
            except json.JSONDecodeError:
                return {"error": f"Examiner returned malformed JSON:\n{raw}"}
        else:
            return {"error": f"Examiner returned malformed JSON:\n{raw}"}

    # Enforce: verdict == "pass" only when every principle passes
    principles = verdict.get("principles", [])
    all_pass = bool(principles) and all(p.get("pass") for p in principles)
    verdict["verdict"] = "pass" if all_pass else "revise"

    return verdict
