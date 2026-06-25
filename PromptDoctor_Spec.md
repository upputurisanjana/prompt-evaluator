# Prompt Doctor — Project Specification

**Course:** GenAI & Agentic AI Engineering · Day 2 Afternoon Lab  
**Duration:** 60 minutes  
**Stack:** Streamlit + OpenRouter  
**Paradigm:** Prompt-only (no RAG, no tools, no fine-tuning)

---

## 1. Project Overview

Prompt Doctor is a two-panel Streamlit app that turns prompt engineering into an active, escalating practice loop. The user writes prompts against a domain they choose; an AI examiner (also a prompt the user crafts) evaluates each attempt, names exactly what is weak, and refuses to fix it. Clearing a level unlocks a harder version of the same task, forcing a new technique each time.

The central inversion: the user is the patient; the AI is a doctor who only diagnoses.

---

## 2. Goals

- Give learners hands-on experience writing and iterating prompts under evaluation pressure.
- Isolate one prompting technique per level (role, structured output, few-shot, chain-of-thought, defensive constraints).
- Force the learner — not the model — to produce every fix.
- Produce a five-rung portfolio of prompts the learner iterated to a passing score.

---

## 3. Scope

### In scope
- Domain picker (user's choice: legal, healthcare, support, etc.)
- Five-level prompt ladder with one sample input per level
- Examiner that scores the user's prompt per level, returns structured JSON, and renders a ✓/✗ panel
- Live output panel showing the consequence of the user's current prompt
- Level unlock on pass

### Out of scope
- File uploads or document parsing
- Retrieval-augmented generation
- Custom fine-tuned models
- Real-time multi-user sessions

---

## 4. File Structure

```
prompt_doctor/
├── app.py        # Streamlit shell — provided. Two-panel layout; do not modify layout.
├── levels.py     # Five-level definitions + one sample input per level — provided.
├── runner.py     # Executes the student's prompt on the level's sample input — provided.
├── examiner.py   # ← YOU BUILD: examiner prompt + grading call + JSON parsing.
└── .env          # OPENROUTER_API_KEY=...
```

---

## 5. What Is Provided

| Provided | Details |
|---|---|
| `app.py` | Two-panel Streamlit shell; domain picker, level tracker, prompt editor (left); verdict panel + live output (right) |
| `levels.py` | Five level definitions: name, principles to check, sample input |
| `runner.py` | Calls OpenRouter with the student's prompt on the sample input; returns raw model output |
| Stubbed grading call | Placeholder in `examiner.py` where the grading call goes |

---

## 6. What You Build

Everything lives in `examiner.py`:

1. **The examiner system prompt** — a master-class prompt that encodes all Day-2 principles and grades the student's prompt against the active level's principles only.
2. **The grading call** — sends the student's prompt + the level's principles to OpenRouter; pin a single capable judge model for consistent grading.
3. **The JSON parser** — extracts the verdict object and hands it to `app.py` to render the ✓/✗ panel.

---

## 7. The Five-Level Ladder

| Level | Name | Technique Required | Pass Condition |
|---|---|---|---|
| 1 | Basic | Role + clear, complete instruction | Response is on-task and correct; no rambling |
| 2 | Structured | Explicit output format / schema | Output is valid JSON matching the schema on every run |
| 3 | Few-shot | Worked examples for an ambiguous case | Examples make the model nail a case it previously got wrong |
| 4 | Reasoning | Chain-of-thought on a multi-step version | Edge-case-laden task resolves correctly with visible reasoning |
| 5 | Robust | Defensive constraints | Prompt survives a messy/adversarial input thrown by the examiner |

Each level uses the **same domain task** — escalated so a new technique is required, not just refinement.

---

## 8. The Examiner Prompt — Requirements

The examiner prompt must encode every Day-2 principle:

| Requirement | Detail |
|---|---|
| **Role** | Strict-but-fair prompt-engineering assessor; set persona explicitly |
| **Scope** | Judge ONLY the principles for the current level; never bleed across levels |
| **Evidence** | For every failed principle, quote the exact weak phrase or name what is missing |
| **Coaching rule** | Exactly one pointed question per gap; never write, rewrite, or give an example fix |
| **Reasoning** | Think step by step before emitting the verdict (chain-of-thought internal) |
| **Structured output** | Return only the JSON verdict schema below; no prose outside it |

### Examiner System Prompt Skeleton

```python
EXAMINER_SYSTEM = """
You are the Examiner: a strict but fair prompt-engineering assessor.
Grade STUDENT_PROMPT for LEVEL {level}.
Judge ONLY these principles: {principles_for_this_level}

Obey these rules:
1. Judge against the principles in your OWN words — be specific.
2. For each failed principle, quote the exact weak phrase (or name what's missing).
3. Ask ONE pointed question that leads to the fix.
4. NEVER write, rewrite, or give an example of a corrected prompt. Diagnose only.
5. Reason step by step, THEN output ONLY the JSON verdict.
"""
# TODO: inject level principles + student's prompt before the call
# TODO: call OpenRouter (pin one capable judge model)
# TODO: parse JSON verdict and return to app.py
```

---

## 9. Verdict Schema

The examiner must return exactly this structure. No prose outside the JSON.

```json
{
  "level": 2,
  "principles": [
    {
      "name": "output_format",
      "pass": false,
      "weakness": "no schema given; 'just give the results' is open-ended",
      "question": "What exact fields and types must the model return every time?"
    }
  ],
  "ran_ok": true,
  "verdict": "revise"
}
```

`verdict` is `"pass"` only when every principle entry has `"pass": true`.

---

## 10. UI Layout

Two panels, side by side.

**Left panel**
- Domain picker
- Level tracker (current level, pass/fail history)
- Task description for the active level
- Sample input for the active level
- Prompt text area
- Submit button

**Right panel**
- Per-principle ✓/✗ rows (rendered from verdict JSON)
- Exact weakness quoted back per failed principle
- One pointed question per gap
- Live model output (what the student's prompt actually produced on the sample input)

Level N+1 unlocks only after `verdict == "pass"` for level N.

---

## 11. API Configuration

- **Provider:** OpenRouter (free tier)
- **Model:** Pin one capable judge model for the examiner; do not rotate models mid-session (grading consistency requirement).
- **Key:** `OPENROUTER_API_KEY` in `.env`
- **Calls per cycle:** Two — one to run the student's prompt (handled by `runner.py`), one to grade it (your examiner call in `examiner.py`).

---

## 12. The One Rule That Makes This Work

The examiner is **forbidden** from writing or rewriting the student's prompt. It may quote a weak phrase, name a missed principle, and ask one question. The words of every fix must come from the student. This constraint is what transfers skill from the model to the learner.

---

## 13. Done Criteria (End of Session)

- Domain chosen; Levels 1–3 cleared minimum.
- Examiner returns a clean JSON verdict on every submission; ✓/✗ panel updates correctly.
- One passing prompt per cleared level, each iterated from a failing state.
- Can explain — in Day-2 vocabulary — what the examiner checks at each level and why it refuses to write the fix.

---

## 14. Stretch Goals

| Goal | Description |
|---|---|
| Examiner on trial | Send the same prompt to two different judge models; surface disagreements |
| Running scorecard | Tag each gap to its Day-2 principle; keep a tally across levels |
| Temperature lab | Show the winning prompt's output at temperature 0 vs 1 |
| Leaderboard | Track fewest revisions to reach Level 5 |
