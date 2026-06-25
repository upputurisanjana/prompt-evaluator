"""Prompt Doctor — two-panel Streamlit app. All LLM calls live in runner.py and examiner.py."""

import streamlit as st
from levels import LEVELS
from runner import run
from examiner import grade

st.set_page_config(page_title="Prompt Doctor", layout="wide")
st.title("🩺 Prompt Doctor")

# ── Session state defaults ─────────────────────────────────────────────────────
if "current_level" not in st.session_state:
    st.session_state.current_level = 0          # index into LEVELS
if "domain" not in st.session_state:
    st.session_state.domain = "customer support"
if "history" not in st.session_state:
    st.session_state.history = []               # list of {level, verdict, prompt}
if "last_verdict" not in st.session_state:
    st.session_state.last_verdict = None
if "last_output" not in st.session_state:
    st.session_state.last_output = None

# ── Helpers ────────────────────────────────────────────────────────────────────
def level_badge(idx: int) -> str:
    if idx < st.session_state.current_level:
        return "✅"
    if idx == st.session_state.current_level:
        return "▶️"
    return "🔒"


# ── Layout ─────────────────────────────────────────────────────────────────────
left, right = st.columns([1, 1], gap="large")

with left:
    st.subheader("Settings")
    st.session_state.domain = st.text_input("Domain", value=st.session_state.domain)

    st.subheader("Level Tracker")
    for i, lvl in enumerate(LEVELS):
        st.write(f"{level_badge(i)} Level {lvl['level']}: {lvl['name']} — *{lvl['technique']}*")

    st.divider()

    active = LEVELS[st.session_state.current_level]

    st.subheader(f"Level {active['level']}: {active['name']}")
    st.caption(f"Technique: **{active['technique']}**")

    st.markdown("**Task**")
    st.info(active["task_description"])

    st.markdown("**Sample Input**")
    st.code(active["sample_input"], language=None)

    st.markdown("**Pass Condition**")
    st.success(active["pass_condition"])

    st.divider()
    student_prompt = st.text_area(
        "Your Prompt",
        height=200,
        placeholder="Write your prompt here. The sample input will be sent as the user message.",
        key=f"prompt_l{st.session_state.current_level}",
    )

    submitted = st.button("Submit ▶", type="primary", disabled=not student_prompt.strip())

    if submitted and student_prompt.strip():
        with st.spinner("Running your prompt…"):
            output = run(student_prompt, active["sample_input"])
        with st.spinner("Examiner is grading…"):
            verdict = grade(student_prompt, active, output)

        st.session_state.last_output = output
        st.session_state.last_verdict = verdict
        st.session_state.history.append({
            "level": active["level"],
            "prompt": student_prompt,
            "verdict": verdict.get("verdict", "error"),
        })

        # Advance level on pass
        if (
            verdict.get("verdict") == "pass"
            and st.session_state.current_level < len(LEVELS) - 1
        ):
            st.session_state.current_level += 1
            st.rerun()

with right:
    st.subheader("Results")

    verdict = st.session_state.last_verdict
    output = st.session_state.last_output

    if verdict is None:
        st.info("Submit a prompt on the left to see results here.")
    elif "error" in verdict:
        st.error(f"⚠️ Examiner error — could not parse verdict.\n\n{verdict['error']}")
    else:
        overall = verdict.get("verdict", "revise")
        if overall == "pass":
            st.success("### ✅ PASS — Level cleared!")
        else:
            st.warning("### 🔁 REVISE — Keep going.")

        st.markdown("**Principle Breakdown**")
        for p in verdict.get("principles", []):
            icon = "✅" if p.get("pass") else "❌"
            with st.expander(f"{icon} {p['name']}", expanded=not p.get("pass")):
                if not p.get("pass"):
                    st.markdown(f"**Weakness:** {p.get('weakness', '—')}")
                    st.markdown(f"**Question for you:** _{p.get('question', '—')}_")
                else:
                    st.markdown("All good on this principle.")

    if output is not None:
        st.divider()
        st.subheader("Live Model Output")
        st.markdown(output)

    if st.session_state.history:
        st.divider()
        st.subheader("Submission History")
        for entry in reversed(st.session_state.history):
            icon = "✅" if entry["verdict"] == "pass" else ("⚠️" if entry["verdict"] == "error" else "🔁")
            st.write(f"{icon} Level {entry['level']} — `{entry['prompt'][:60]}{'…' if len(entry['prompt']) > 60 else ''}`")
