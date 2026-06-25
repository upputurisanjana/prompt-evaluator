"""Prompt Doctor — two-panel Streamlit app. All LLM calls live in runner.py and examiner.py."""

import html
import pathlib
import streamlit as st
from levels import LEVELS, DOMAINS
from runner import run, generate_level
from examiner import grade

st.set_page_config(page_title="Prompt Doctor", layout="wide")

# ── Inject fonts + stylesheet ──────────────────────────────────────────────────
_css = pathlib.Path("style.css").read_text(encoding="utf-8")
st.markdown(
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700'
    '&family=Roboto+Mono:wght@400;500&display=swap" rel="stylesheet">',
    unsafe_allow_html=True,
)
st.markdown(f"<style>{_css}</style>", unsafe_allow_html=True)

st.title("Prompt Doctor")

# ── Session state ──────────────────────────────────────────────────────────────
if "current_level" not in st.session_state:
    st.session_state.current_level = 0
if "domain" not in st.session_state:
    st.session_state.domain = DOMAINS[0]
if "domain_select" not in st.session_state:
    st.session_state.domain_select = DOMAINS[0]
if "generated_levels" not in st.session_state:
    st.session_state.generated_levels = {}   # domain -> list of level dicts
if "history" not in st.session_state:
    st.session_state.history = []
if "last_verdict" not in st.session_state:
    st.session_state.last_verdict = None
if "last_output" not in st.session_state:
    st.session_state.last_output = None

# ── Helpers ────────────────────────────────────────────────────────────────────
def _pills() -> str:
    cur = st.session_state.current_level
    items = []
    for i, lvl in enumerate(LEVELS):
        cls = "active" if i == cur else ("cleared" if i < cur else "locked")
        items.append(
            f'<span class="level-pill {cls}">L{lvl["level"]} {html.escape(lvl["name"])}</span>'
        )
    return f'<div class="level-pills">{"".join(items)}</div>'


def _verdict_card(p: dict) -> str:
    passed   = p.get("pass", False)
    cls      = "pass" if passed else "fail"
    label    = "PASS" if passed else "FAIL"
    name     = html.escape(p.get("name", ""))
    body     = ""
    if not passed:
        weakness = html.escape(p.get("weakness", "—"))
        question = html.escape(p.get("question", "—"))
        body = (
            f'<div class="vc-weakness"><strong>Weakness:</strong> {weakness}</div>'
            f'<div class="vc-question">{question}</div>'
        )
    return (
        f'<div class="verdict-card {cls}">'
        f'<div class="vc-header">'
        f'<span class="verdict-label {cls}">{label}</span>'
        f'<span class="vc-name">{name}</span>'
        f'</div>{body}</div>'
    )


# ── Layout ─────────────────────────────────────────────────────────────────────
left, right = st.columns([9, 11], gap="large")

# ── LEFT PANEL ─────────────────────────────────────────────────────────────────
with left:
    selected = st.selectbox("Domain", DOMAINS, key="domain_select")
    domain = selected

    # Regenerate levels when domain changes or not yet cached
    if domain not in st.session_state.generated_levels:
        # Reset progress when switching to a new domain
        if st.session_state.domain != domain:
            st.session_state.current_level = 0
            st.session_state.last_verdict = None
            st.session_state.last_output = None
            st.session_state.domain = domain
        st.session_state.generated_levels[domain] = {}  # level_index -> level dict

    st.session_state.domain = domain
    cache = st.session_state.generated_levels[domain]
    idx = st.session_state.current_level

    # Generate only the active level if not yet cached
    if idx not in cache:
        with st.spinner(f"Generating Level {idx + 1} for {domain}…"):
            cache[idx] = generate_level(domain, LEVELS[idx])

    active_levels = cache

    # Level tracker
    st.markdown(_pills(), unsafe_allow_html=True)

    # Active level info as compact HTML blocks (avoids Streamlit's bulky st.info/st.success)
    active = active_levels[st.session_state.current_level]
    st.markdown(
        f'<div class="section-label">Level {active["level"]} &mdash; {html.escape(active["name"])}</div>'
        f'<div class="section-label" style="margin-top:0">Technique: {html.escape(active["technique"])}</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="section-label">Task</div>'
        f'<div class="section-block">{html.escape(active["task_description"])}</div>'
        f'<div class="section-label">Sample Input</div>'
        f'<div class="section-block" style="font-family:\'Roboto Mono\',monospace;font-size:0.8rem">'
        f'{html.escape(active["sample_input"])}</div>'
        f'<div class="section-label">Pass Condition</div>'
        f'<div class="section-block pass-block">{html.escape(active["pass_condition"])}</div>',
        unsafe_allow_html=True,
    )

    student_prompt = st.text_area(
        "Your Prompt",
        height=200,
        placeholder="Write your prompt here. The sample input will be sent as the user message.",
        key=f"prompt_l{st.session_state.current_level}",
    )
    submitted = st.button("Submit Prompt →", type="primary", disabled=not student_prompt.strip())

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

        if (
            verdict.get("verdict") == "pass"
            and st.session_state.current_level < len(LEVELS) - 1
        ):
            st.session_state.current_level += 1
            st.rerun()

# ── RIGHT PANEL ────────────────────────────────────────────────────────────────
with right:
    st.subheader("Results")

    verdict = st.session_state.last_verdict
    output  = st.session_state.last_output

    if verdict is None:
        st.info("Submit a prompt on the left to see results here.")

    elif "error" in verdict:
        st.error(f"Examiner error — could not parse verdict.\n\n{verdict['error']}")

    else:
        overall = verdict.get("verdict", "revise")
        if overall == "pass":
            st.success("PASS — Level cleared!")
        else:
            st.warning("REVISE — Keep going.")

        cards_html = "".join(_verdict_card(p) for p in verdict.get("principles", []))
        st.markdown(cards_html, unsafe_allow_html=True)

    if output is not None:
        st.subheader("Live Model Output")
        st.markdown(
            f'<div class="output-card">{html.escape(output)}</div>',
            unsafe_allow_html=True,
        )

    if st.session_state.history:
        st.subheader("Submission History")
        for entry in reversed(st.session_state.history):
            status  = "PASS" if entry["verdict"] == "pass" else ("ERR" if entry["verdict"] == "error" else "REVISE")
            preview = html.escape(entry["prompt"][:55]) + ("…" if len(entry["prompt"]) > 55 else "")
            st.markdown(
                f'<div class="history-entry">'
                f'L{entry["level"]} <strong>{status}</strong> &mdash; <code>{preview}</code>'
                f'</div>',
                unsafe_allow_html=True,
            )
