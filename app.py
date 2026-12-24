from __future__ import annotations

import html
import json
import os
import tempfile
import streamlit as st

from parser import extract_skills, extract_text
from prolog_bridge import (
    PrologBridgeError,
    evaluate_all_jobs,
    get_job_explanation,
    get_jobs,
    get_known_skills,
    validate_knowledge_base,
)

st.set_page_config(
    page_title="Explainable ATS Studio",
    page_icon="📄",
    layout="wide",
)

# --- Navy & Crisp White CV / ATS Theme ---
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');

    :root {
        --navy-abyss: #050f1f;
        --navy-core: #0a1d37;
        --navy-elevated: #0f294d;
        --navy-glass: rgba(15, 41, 77, 0.84);
        --ice-white: #f8fbff;
        --pure-white: #ffffff;
        --silver-mist: #cfe0f5;
        --sky-beam: #5ec8f8;
        --azure-glow: #3a86ff;
        --border-subtle: rgba(207, 224, 245, 0.20);
        --border-bright: rgba(248, 251, 255, 0.58);
    }

    .stApp {
        background-color: var(--navy-abyss);
        background-image:
            radial-gradient(ellipse 65% 42% at 18% 4%, rgba(94, 200, 248, 0.22), transparent 65%),
            radial-gradient(ellipse 55% 38% at 85% 10%, rgba(248, 251, 255, 0.11), transparent 60%),
            linear-gradient(180deg, var(--navy-abyss) 0%, var(--navy-core) 52%, var(--navy-abyss) 100%),
            linear-gradient(to right, rgba(248, 251, 255, 0.025) 1px, transparent 1px),
            linear-gradient(to bottom, rgba(248, 251, 255, 0.025) 1px, transparent 1px);
        background-size: 100% 100%, 100% 100%, 100% 100%, 28px 28px, 28px 28px;
        color: var(--ice-white);
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #040c18 0%, #08172c 100%);
        border-right: 1px solid var(--border-subtle);
        box-shadow: 10px 0 32px rgba(0, 0, 0, 0.45);
    }

    [data-testid="stSidebar"] * {
        color: var(--ice-white);
    }

    .cv-ribbon {
        display: inline-flex;
        align-items: center;
        gap: 9px;
        padding: 6px 14px;
        border-radius: 999px;
        background: rgba(248, 251, 255, 0.08);
        border: 1px solid rgba(248, 251, 255, 0.26);
        color: var(--ice-white);
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.74rem;
        letter-spacing: 0.06em;
        margin-bottom: 8px;
        box-shadow: 0 0 22px rgba(94, 200, 248, 0.20);
    }

    .cv-pulse {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: var(--pure-white);
        box-shadow: 0 0 12px var(--sky-beam), 0 0 4px var(--pure-white);
        animation: cvPulse 2.2s infinite ease-in-out;
    }

    @keyframes cvPulse {
        0%, 100% { transform: scale(1); opacity: 1; }
        50% { transform: scale(1.38); opacity: 0.58; }
    }

    @keyframes floatSlow {
        0%, 100% { transform: translateY(0px); }
        50% { transform: translateY(-2px); }
    }

    h1, h2, h3 {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        color: var(--pure-white) !important;
        letter-spacing: -0.02em;
        text-shadow: 0 0 26px rgba(94, 200, 248, 0.26);
    }

    code, pre, .stCode {
        font-family: 'JetBrains Mono', monospace !important;
    }

    /* Top KPI Strip */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
        gap: 12px;
        margin: 10px 0 18px 0;
    }

    .kpi-box {
        background: rgba(15, 41, 77, 0.72);
        border: 1px solid var(--border-subtle);
        border-radius: 14px;
        padding: 14px 16px;
        backdrop-filter: blur(10px);
        box-shadow: 0 8px 22px rgba(2, 8, 18, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.12);
        transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
        animation: sheetReveal 0.4s ease both;
    }

    .kpi-box:hover {
        transform: translateY(-3px);
        border-color: var(--sky-beam);
        box-shadow: 0 12px 26px rgba(2, 10, 26, 0.55), 0 0 18px rgba(94, 200, 248, 0.22);
    }

    .kpi-label {
        font-size: 0.76rem;
        color: var(--silver-mist);
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 4px;
    }

    .kpi-val {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.35rem;
        font-weight: 700;
        color: var(--pure-white);
        text-shadow: 0 0 14px rgba(94, 200, 248, 0.3);
    }

    /* Resume-style Elevated Cards */
    .cv-sheet-card {
        position: relative;
        overflow: hidden;
        background: var(--navy-glass);
        border: 1px solid var(--border-subtle);
        border-top: 3px solid var(--pure-white);
        border-radius: 16px;
        padding: 18px 22px;
        margin-bottom: 14px;
        backdrop-filter: blur(12px);
        box-shadow:
            0 12px 28px rgba(2, 8, 18, 0.5),
            inset 0 1px 0 rgba(255, 255, 255, 0.16);
        transition: transform 0.24s ease, box-shadow 0.24s ease, border-color 0.24s ease;
        animation: sheetReveal 0.42s ease both;
    }

    .cv-sheet-card.top-match {
        border-top: 3px solid var(--sky-beam);
        box-shadow:
            0 14px 34px rgba(2, 10, 26, 0.62),
            0 0 24px rgba(94, 200, 248, 0.22),
            inset 0 1px 0 rgba(255, 255, 255, 0.22);
        animation: sheetReveal 0.42s ease both, floatSlow 4.5s ease-in-out infinite;
    }

    .cv-sheet-card::after {
        content: "";
        position: absolute;
        top: 0;
        left: -120%;
        width: 60%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.06), transparent);
        transform: skewX(-20deg);
        transition: left 0.65s ease;
        pointer-events: none;
    }

    .cv-sheet-card:hover::after {
        left: 140%;
    }

    .cv-sheet-card:hover {
        transform: translateY(-4px);
        border-color: var(--border-bright);
        border-top-color: var(--sky-beam);
        box-shadow:
            0 18px 38px rgba(2, 10, 26, 0.72),
            0 0 24px rgba(94, 200, 248, 0.26),
            inset 0 1px 0 rgba(255, 255, 255, 0.26);
    }

    @keyframes sheetReveal {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }

    .match-bar-bg {
        width: 100%;
        height: 8px;
        border-radius: 999px;
        background: rgba(248, 251, 255, 0.12);
        overflow: hidden;
        margin: 10px 0 14px 0;
    }

    .match-bar-fill {
        height: 100%;
        border-radius: 999px;
        background: linear-gradient(90deg, var(--azure-glow) 0%, var(--sky-beam) 55%, var(--pure-white) 100%);
        box-shadow: 0 0 14px rgba(94, 200, 248, 0.55);
        transition: width 0.5s ease;
    }

    .skill-chip-ok {
        display: inline-block;
        background: rgba(248, 251, 255, 0.14);
        color: var(--pure-white);
        border: 1px solid rgba(248, 251, 255, 0.35);
        padding: 4px 11px;
        border-radius: 999px;
        font-size: 0.79rem;
        font-weight: 600;
        margin: 3px 4px 3px 0;
        transition: all 0.2s ease;
    }

    .skill-chip-ok:hover {
        background: var(--pure-white);
        color: var(--navy-abyss);
        box-shadow: 0 0 14px rgba(255, 255, 255, 0.45);
    }

    .skill-chip-gap {
        display: inline-block;
        background: rgba(94, 200, 248, 0.08);
        color: var(--silver-mist);
        border: 1px dashed rgba(207, 224, 245, 0.42);
        padding: 4px 11px;
        border-radius: 999px;
        font-size: 0.79rem;
        font-weight: 500;
        margin: 3px 4px 3px 0;
    }

    .decision-tag {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.74rem;
        font-weight: 700;
        text-transform: uppercase;
        padding: 3px 10px;
        border-radius: 999px;
        border: 1px solid rgba(248, 251, 255, 0.35);
        background: rgba(248, 251, 255, 0.12);
        color: var(--pure-white);
    }

    .decision-tag.accepted {
        background: rgba(94, 200, 248, 0.22);
        border-color: var(--sky-beam);
        box-shadow: 0 0 12px rgba(94, 200, 248, 0.25);
    }

    .decision-tag.close_match {
        background: rgba(248, 251, 255, 0.14);
        border-color: rgba(248, 251, 255, 0.55);
    }

    .decision-tag.rejected {
        background: rgba(15, 41, 77, 0.65);
        border-color: rgba(207, 224, 245, 0.28);
        color: var(--silver-mist);
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 1px solid var(--border-subtle);
        padding-bottom: 6px;
    }

    .stTabs [data-baseweb="tab"] {
        background: rgba(15, 41, 77, 0.55);
        color: var(--silver-mist);
        border-radius: 10px 10px 0 0;
        border: 1px solid transparent;
        padding: 8px 16px;
        font-weight: 600;
        transition: all 0.2s ease;
    }

    .stTabs [aria-selected="true"] {
        background: rgba(248, 251, 255, 0.14) !important;
        color: var(--pure-white) !important;
        border-color: var(--border-subtle) !important;
        border-bottom-color: var(--pure-white) !important;
        box-shadow: 0 -4px 16px rgba(94, 200, 248, 0.16);
    }
    .stTabs [data-baseweb="tab-highlight"] {
    background: linear-gradient(90deg, var(--sky-beam), var(--pure-white)) !important;
    height: 3px !important;
    box-shadow: 0 0 12px rgba(94, 200, 248, 0.65) !important;}

    /* Buttons — High Contrast & Clear Text */
    .stButton > button,
    .stDownloadButton > button,
    [data-testid="stSidebar"] .stButton > button {
        background: linear-gradient(135deg, #123566 0%, #1d4ed8 100%) !important;
        color: #ffffff !important;
        font-weight: 700 !important;
        border: 1px solid rgba(248, 251, 255, 0.45) !important;
        border-radius: 12px !important;
        padding: 0.55rem 1.2rem !important;
        box-shadow: 0 6px 20px rgba(58, 134, 255, 0.35), 0 0 14px rgba(94, 200, 248, 0.20) !important;
        transition: transform 0.2s ease, box-shadow 0.2s ease, filter 0.2s ease !important;
    }

    .stButton > button *,
    .stDownloadButton > button *,
    [data-testid="stSidebar"] .stButton > button * {
        color: #ffffff !important;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover,
    [data-testid="stSidebar"] .stButton > button:hover {
        background: linear-gradient(135deg, #1b4b8c 0%, #2563eb 100%) !important;
        border-color: #ffffff !important;
        transform: translateY(-2px) !important;
        box-shadow: 0 10px 26px rgba(94, 200, 248, 0.48) !important;
    }

    .stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] > div {
        background-color: rgba(5, 15, 31, 0.78) !important;
        color: var(--pure-white) !important;
        border: 1px solid var(--border-subtle) !important;
        border-radius: 11px !important;
    }

    .stTextInput input:focus, .stTextArea textarea:focus {
        border-color: var(--sky-beam) !important;
        box-shadow: 0 0 0 2px rgba(94, 200, 248, 0.22) !important;
    }

    [data-testid="stMetricValue"] {
        color: var(--pure-white) !important;
        text-shadow: 0 0 18px rgba(94, 200, 248, 0.3);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="cv-ribbon"><span class="cv-pulse"></span>RESUME INTELLIGENCE &bull; EXPLAINABLE ATS STUDIO</div>',
    unsafe_allow_html=True,
)
st.title("Explainable ATS")
st.caption("Intelligent Resume Screening & Career Match Studio")


def _read_uploaded_cv(uploaded_file) -> str:
    suffix = os.path.splitext(uploaded_file.name)[1].lower()
    if suffix in {".txt", ".md"}:
        return uploaded_file.getvalue().decode("utf-8", errors="ignore")

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.getvalue())
        tmp_path = tmp.name

    try:
        return extract_text(tmp_path)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@st.cache_data(show_spinner=False)
def load_catalog() -> tuple[list[str], list[dict[str, str]]]:
    skills = get_known_skills()
    jobs = get_jobs()
    if not (skills and jobs):
        raise PrologBridgeError("Empty catalog returned by Prolog.")
    return skills, jobs


try:
    known_skills, jobs_list = load_catalog()
except PrologBridgeError as exc:
    st.error(f"Failed to load Prolog data from the current directory: {exc}")
    st.info(
        "Make sure SWI-Prolog (`swipl`) is installed and added to PATH, "
        "and that all `.pl` files are in the same directory as `app.py`."
    )
    st.stop()

if "parsed_cv_skills" not in st.session_state:
    st.session_state.parsed_cv_skills = []
if "extracted_cv_text" not in st.session_state:
    st.session_state.extracted_cv_text = ""

# --- Sidebar ---
with st.sidebar:
    st.header("Candidate CV Settings")

    with st.expander("CV Parser (PDF / DOCX / TXT / Text)", expanded=True):
        uploaded_cv = st.file_uploader(
            "Upload CV file:",
            type=["pdf", "docx", "txt", "md"],
        )
        cv_text_input = st.text_area(
            "Or paste CV / resume text:",
            height=120,
            placeholder="e.g., Python, SQL, Pandas, Docker, Git, Linux...",
        )

        if st.button("Extract Skills from CV", use_container_width=True):
            try:
                if uploaded_cv is not None:
                    cv_content = _read_uploaded_cv(uploaded_cv)
                else:
                    cv_content = cv_text_input.strip()

                if not cv_content:
                    st.warning("Please upload a CV file or paste CV text first.")
                else:
                    st.session_state.extracted_cv_text = cv_content
                    detected = extract_skills(cv_content)
                    st.session_state.parsed_cv_skills = detected
                    st.session_state.eval_results = None
                    st.success(f"Detected {len(detected)} skill(s) from CV.")
            except (ValueError, FileNotFoundError) as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Failed to parse CV: {exc}")

        if st.session_state.parsed_cv_skills:
            st.caption("Detected CV skills:")
            st.write(st.session_state.parsed_cv_skills)

    active_defaults = list(
        dict.fromkeys(
            [s for s in st.session_state.parsed_cv_skills if s in known_skills]
        )
    )

    selected_skills = st.multiselect(
        "Select / refine candidate skills:",
        options=known_skills,
        default=active_defaults,
    )

    custom_raw = st.text_input(
        "Additional skills (comma-separated):",
        placeholder="e.g., oop, git, docker",
    )
    extra_skills = [x.strip().lower() for x in custom_raw.split(",") if x.strip()]

    candidate_skills = list(dict.fromkeys(selected_skills + extra_skills))

    st.divider()
    decision_filter = st.multiselect(
        "Filter by decision:",
        options=["accepted", "close_match", "rejected"],
        default=["accepted", "close_match", "rejected"],
    )

    run_eval = st.button("Run Evaluation & Ranking", type="primary", use_container_width=True)

if "eval_results" not in st.session_state:
    st.session_state.eval_results = None
    st.session_state.evaluated_skills = []

if run_eval and not candidate_skills:
    st.session_state.eval_results = None
    st.warning("Add at least one skill or extract skills from a CV first.")
    st.stop()

if run_eval:
    try:
        st.session_state.eval_results = evaluate_all_jobs(candidate_skills)
        st.session_state.evaluated_skills = candidate_skills
    except PrologBridgeError as exc:
        st.error(f"Error while executing Prolog query: {exc}")
        st.stop()

if st.session_state.eval_results is None:
    st.info("Upload a CV or select skills from the sidebar, then click Run Evaluation & Ranking.")
    st.stop()

results = st.session_state.eval_results
active_skills = st.session_state.evaluated_skills
top_score = max((int(r.get("score", 0)) for r in results), default=0)

st.markdown(
    f"""
    <div class="kpi-grid">
        <div class="kpi-box">
            <div class="kpi-label">Roles Screened</div>
            <div class="kpi-val">{len(results)}</div>
        </div>
        <div class="kpi-box">
            <div class="kpi-label">Top CV Match</div>
            <div class="kpi-val">{top_score}%</div>
        </div>
        <div class="kpi-box">
            <div class="kpi-label">Active Skills</div>
            <div class="kpi-val">{len(active_skills)}</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

active_chips = "".join(
    f'<span class="skill-chip-ok">{html.escape(s)}</span>' for s in active_skills
) or '<span class="skill-chip-gap">No skills selected</span>'

st.markdown(
    f"""
    <div class="cv-sheet-card" style="padding:14px 20px;">
        <div style="font-size:0.85rem; color:#cfe0f5; margin-bottom:6px;">
            <strong style="color:#ffffff;">Candidate Profile Skills ({len(active_skills)}):</strong>
        </div>
        <div>{active_chips}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- Tabs ---
tab1, tab2, tab3, tab4 = st.tabs([
    "1. Ranked Jobs",
    "2. Skill Explanation",
    "3. Learning Path",
    "4. KB Health",
])

with tab1:
    col_head1, col_head2 = st.columns([3, 1])
    with col_head1:
        st.subheader("Job Evaluation & Ranking")
    with col_head2:
        st.download_button(
            label="Export Match Report",
            data=json.dumps(results, indent=2),
            file_name="cv_match_report.json",
            mime="application/json",
            use_container_width=True,
        )

    filtered = [r for r in results if r.get("decision") in decision_filter]

    if not filtered:
        st.warning("No jobs match the selected decision filter.")
    else:
        for idx, row in enumerate(filtered):
            score_val = max(0, min(100, int(row.get("score", 0))))
            decision_val = str(row.get("decision", "n/a"))
            matched_req = row.get("matched_required", [])
            missing_req = row.get("missing_required", [])
            req_html = "".join(f'<span class="skill-chip-ok">✓ {s}</span>' for s in matched_req) or '<span class="skill-chip-gap">—</span>'
            miss_html = "".join(f'<span class="skill-chip-gap">+ {s}</span>' for s in missing_req) or '<span class="skill-chip-ok">All met</span>'
            top_class = " top-match" if idx == 0 else ""

            st.markdown(
                f"""
                <div class="cv-sheet-card{top_class}">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                        <div>
                            <span style="font-family:'JetBrains Mono',monospace; color:#5ec8f8; font-weight:700; margin-right:8px;">#{idx + 1}</span>
                            <strong style="font-size:1.12rem; color:#ffffff;">{row['title']}</strong>
                            <span style="font-family:'JetBrains Mono',monospace; color:#cfe0f5; font-size:0.8rem; margin-left:8px;">({row['job']})</span>
                        </div>
                        <div style="display:flex; align-items:center; gap:10px;">
                            <span class="decision-tag {decision_val}">{decision_val}</span>
                            <span style="font-family:'JetBrains Mono',monospace; font-size:1.08rem; font-weight:700; color:#ffffff;">{score_val}%</span>
                        </div>
                    </div>
                    <div class="match-bar-bg">
                        <div class="match-bar-fill" style="width:{score_val}%;"></div>
                    </div>
                    <div style="font-size:0.82rem; color:#cfe0f5; margin-bottom:4px;">Matched Required:</div>
                    <div style="margin-bottom:8px;">{req_html}</div>
                    <div style="font-size:0.82rem; color:#cfe0f5; margin-bottom:4px;">Missing Required:</div>
                    <div>{miss_html}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        table_rows = [
            {
                "Rank": idx + 1,
                "Job Title": row["title"],
                "Job Code": row["job"],
                "Score (%)": row["score"],
                "Decision": row["decision"],
                "Missing Required": ", ".join(row.get("missing_required", [])) or "—",
            }
            for idx, row in enumerate(filtered)
        ]
        with st.expander("View Summary Table"):
            st.dataframe(table_rows, use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Skill Breakdown & Explanation")
    job_options = {f"{j['title']} ({j['code']})": j["code"] for j in jobs_list}
    chosen_label = st.selectbox("Select a job to inspect:", options=list(job_options.keys()))
    chosen_code = job_options[chosen_label]

    try:
        detail = get_job_explanation(chosen_code, active_skills)
    except PrologBridgeError as exc:
        st.error(f"Failed to load job details: {exc}")
        detail = None

    if detail:
        c1, c2, c3 = st.columns(3)
        c1.metric("Score", f"{detail['score']}%")
        c2.metric("Decision", detail["decision"])
        c3.metric("Missing Required Count", len(detail.get("missing_required", [])))

        col_a, col_b, col_c = st.columns(3)
        with col_a:
            st.markdown("**Matched Required Skills:**")
            st.write(detail.get("matched_required") or ["None"])
        with col_b:
            st.markdown("**Missing Required Skills:**")
            st.write(detail.get("missing_required") or ["None (All met)"])
        with col_c:
            st.markdown("**Matched Optional Skills:**")
            st.write(detail.get("matched_optional") or ["None"])

with tab3:
    st.subheader("Recommended Learning Path")
    lp_label = st.selectbox(
        "Select a job to view its learning path:",
        options=list(job_options.keys()),
        key="lp_job_select",
    )
    lp_code = job_options[lp_label]

    try:
        lp_detail = get_job_explanation(lp_code, active_skills)
        path = lp_detail.get("learning_path", [])
    except PrologBridgeError as exc:
        st.error(f"Failed to load learning path: {exc}")
        path = []

    if path:
        st.markdown("**Logical Learning Order (Fundamentals to Target):**")
        steps_html = "".join(
            f'<span class="skill-chip-ok">{i + 1}. {step}</span>'
            + (' <span style="color:#5ec8f8; font-weight:700;">➜</span> ' if i < len(path) - 1 else "")
            for i, step in enumerate(path)
        )
        st.markdown(f'<div class="cv-sheet-card">{steps_html}</div>', unsafe_allow_html=True)
    else:
        st.info("No learning path available for this job.")

with tab4:
    st.subheader("Knowledge Base Integrity Check")
    if st.button("Validate jobs.pl & prereqs.pl"):
        try:
            health = validate_knowledge_base()
            st.markdown("**Circular Dependencies (Cycles):**")
            st.write(health.get("cycles") or "No circular dependencies found")

            st.markdown("**Skills in Prerequisites Missing from `known_skill/1`:**")
            st.write(health.get("unknown_skills") or "All skills are declared")

            with st.expander("View `check_jobs` and `check_prereqs` logs"):
                st.code(health.get("jobs_log", ""), language="text")
                st.code(health.get("prereqs_log", ""), language="text")
        except PrologBridgeError as exc:
            st.error(f"Failed to validate knowledge base: {exc}")
