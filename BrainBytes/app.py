"""BrainBytes — AI-Powered Student Mistake Analysis Agent.

Run this application from the BrainBytes project root using:
    streamlit run app.py
"""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from components.analysis_display import render_analysis_result
from components.dashboard import render_dashboard
from components.upload import render_submission_form
from core.ai_engine import AIEngineError, BrainBytesAIEngine
from core.explanation import generate_simpler_explanation
from core.mistake_detector import analyse_mistake
from core.practice_generator import evaluate_practice_answer, generate_practice_questions
from utils.validators import SUPPORTED_SUBJECTS, validate_practice_answer, validate_submission

NAV_OPTIONS = [
    "🏠 Home",
    "🔍 Analyse My Mistake",
    "📊 My Learning",
    "🏋️ Practice Zone",
    "ℹ️ About BrainBytes",
]

PAGE_HOME, PAGE_ANALYSE, PAGE_LEARNING, PAGE_PRACTICE, PAGE_ABOUT = NAV_OPTIONS


def inject_custom_css() -> None:
    """Apply the BrainBytes dark-navy, electric-blue, and cyan design system."""
    st.markdown(
        """
        <style>
        /* Global Dark Navy Background with subtle electric gradients */
        .stApp {
            background:
                radial-gradient(circle at 12% 10%, rgba(37, 99, 235, 0.16), transparent 34%),
                radial-gradient(circle at 88% 8%, rgba(6, 182, 212, 0.14), transparent 32%),
                linear-gradient(180deg, #050B18 0%, #071124 55%, #050B18 100%);
            color: #F1F5F9;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }

        /* Sidebar Styling */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #071022 0%, #0A1730 100%);
            border-right: 1px solid rgba(56, 189, 248, 0.16);
        }
        section[data-testid="stSidebar"] .stRadio label {
            border-radius: 10px;
            padding: 0.35rem 0.5rem;
            transition: background 0.18s ease;
        }
        section[data-testid="stSidebar"] .stRadio label:hover {
            background: rgba(56, 189, 248, 0.08);
        }

        /* Main container breathing room */
        .block-container {
            max-width: 1180px;
            padding-top: 1.75rem;
            padding-bottom: 3rem;
        }

        /* Buttons */
        div.stButton > button {
            border-radius: 12px;
            font-weight: 600;
            border: 1px solid rgba(56, 189, 248, 0.35);
            background: rgba(15, 29, 56, 0.85);
            color: #F8FAFC;
            transition: all 0.2s ease;
            padding: 0.55rem 1.05rem;
        }
        div.stButton > button:hover {
            border-color: #22D3EE;
            box-shadow: 0 0 18px rgba(34, 211, 238, 0.22);
            transform: translateY(-1px);
        }
        div.stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #2563EB 0%, #06B6D4 100%);
            border: none;
            color: #FFFFFF;
            box-shadow: 0 6px 20px rgba(37, 99, 235, 0.35);
        }
        div.stButton > button[kind="primary"]:hover {
            box-shadow: 0 8px 26px rgba(6, 182, 212, 0.45);
            filter: brightness(1.06);
        }

        /* Form Inputs */
        .stTextArea textarea, .stTextInput input, .stSelectbox div[data-baseweb="select"] > div {
            background-color: rgba(10, 22, 46, 0.92) !important;
            border: 1px solid rgba(56, 189, 248, 0.24) !important;
            border-radius: 12px !important;
            color: #F1F5F9 !important;
        }
        .stTextArea textarea:focus, .stTextInput input:focus {
            border-color: #22D3EE !important;
            box-shadow: 0 0 0 2px rgba(34, 211, 238, 0.18) !important;
        }

        /* Hero Banner */
        .bb-hero {
            background: linear-gradient(135deg, rgba(15, 34, 72, 0.92) 0%, rgba(10, 28, 58, 0.88) 55%, rgba(8, 51, 82, 0.78) 100%);
            border: 1px solid rgba(34, 211, 238, 0.28);
            border-radius: 22px;
            padding: 2.6rem 2.4rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 20px 50px rgba(0, 0, 0, 0.35);
        }
        .bb-pill {
            display: inline-block;
            padding: 0.28rem 0.85rem;
            border-radius: 999px;
            background: rgba(34, 211, 238, 0.14);
            border: 1px solid rgba(34, 211, 238, 0.38);
            color: #67E8F9;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-bottom: 1rem;
        }
        .bb-hero-title {
            font-size: clamp(2rem, 4vw, 3.1rem);
            font-weight: 800;
            line-height: 1.12;
            margin: 0 0 0.65rem;
            background: linear-gradient(90deg, #F8FAFC 0%, #93C5FD 50%, #22D3EE 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .bb-hero-tagline {
            font-size: 1.25rem;
            color: #67E8F9;
            font-weight: 600;
            margin: 0 0 0.75rem;
        }
        .bb-hero-desc {
            font-size: 1rem;
            color: #CBD5E1;
            max-width: 720px;
            line-height: 1.65;
            margin: 0;
        }

        /* Standard & Feature Cards */
        .bb-card {
            background: rgba(13, 25, 50, 0.84);
            border: 1px solid rgba(56, 189, 248, 0.18);
            border-radius: 16px;
            padding: 1.25rem 1.35rem;
            margin-bottom: 0.9rem;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.22);
            transition: border-color 0.2s ease, transform 0.2s ease;
        }
        .bb-card:hover {
            border-color: rgba(34, 211, 238, 0.36);
        }
        .bb-card-compact {
            min-height: 118px;
        }
        .bb-card-accent {
            border-color: rgba(34, 211, 238, 0.42);
            background: linear-gradient(145deg, rgba(13, 32, 62, 0.92), rgba(8, 47, 73, 0.65));
        }
        .bb-card-glow {
            border-color: rgba(34, 211, 238, 0.48);
            background: linear-gradient(145deg, rgba(14, 34, 68, 0.95), rgba(8, 52, 82, 0.78));
            box-shadow: 0 0 28px rgba(6, 182, 212, 0.14);
        }
        .bb-card-kicker {
            font-size: 0.72rem;
            font-weight: 800;
            letter-spacing: 0.08em;
            color: #94A3B8;
            text-transform: uppercase;
            margin-bottom: 0.4rem;
        }
        .bb-card-body {
            color: #E2E8F0;
            font-size: 0.96rem;
            line-height: 1.6;
        }
        .bb-mono {
            font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
            font-size: 0.9rem;
        }

        /* Section Labels */
        .bb-section-label {
            font-size: 0.85rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            color: #38BDF8;
            margin: 1rem 0 0.55rem;
        }
        .bb-page-title {
            font-size: 1.85rem;
            font-weight: 800;
            color: #F8FAFC;
            margin: 0 0 0.25rem;
        }
        .bb-page-subtitle {
            color: #94A3B8;
            font-size: 0.98rem;
            margin: 0 0 1.2rem;
        }

        /* Verdict & Spotlight */
        .bb-verdict-banner {
            border: 1px solid #38BDF8;
            border-radius: 16px;
            padding: 1.15rem 1.4rem;
            margin-bottom: 1rem;
        }
        .bb-spotlight-card {
            background: rgba(16, 30, 58, 0.92);
            border: 1px solid rgba(56, 189, 248, 0.28);
            border-left: 4px solid #22D3EE;
            border-radius: 14px;
            padding: 1rem 1.25rem;
            margin: 0.35rem 0 1rem;
        }
        .bb-step-row {
            background: rgba(11, 22, 44, 0.82);
            border: 1px solid rgba(148, 163, 184, 0.14);
            border-left: 4px solid #38BDF8;
            border-radius: 10px;
            padding: 0.72rem 1rem;
            margin-bottom: 0.5rem;
        }
        .bb-badge {
            display: inline-block;
            padding: 0.22rem 0.72rem;
            border-radius: 999px;
            border: 1px solid;
            font-size: 0.78rem;
            font-weight: 700;
            background: rgba(5, 11, 24, 0.55);
        }

        /* Metric Cards */
        .bb-metric-card {
            background: rgba(13, 25, 50, 0.88);
            border: 1px solid rgba(56, 189, 248, 0.2);
            border-radius: 14px;
            padding: 0.95rem 0.9rem;
            text-align: center;
        }
        .bb-metric-label {
            font-size: 0.72rem;
            font-weight: 700;
            color: #94A3B8;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        .bb-metric-value {
            font-size: 1.75rem;
            font-weight: 800;
            margin: 0.25rem 0 0.15rem;
            line-height: 1.1;
        }
        .bb-metric-sub {
            font-size: 0.75rem;
            color: #64748B;
        }

        /* Upload Helpers */
        .bb-info-chip {
            background: rgba(15, 32, 62, 0.9);
            border: 1px solid rgba(34, 211, 238, 0.28);
            border-radius: 10px;
            padding: 0.65rem 0.85rem;
            font-size: 0.86rem;
            color: #E2E8F0;
            margin-top: 0.35rem;
        }
        .bb-privacy-note {
            margin-top: 0.85rem;
            padding: 0.65rem 0.85rem;
            border-radius: 10px;
            background: rgba(37, 99, 235, 0.1);
            border: 1px solid rgba(96, 165, 250, 0.24);
            color: #CBD5E1;
            font-size: 0.82rem;
            line-height: 1.45;
        }

        /* Sidebar Brand */
        .bb-brand {
            display: flex;
            align-items: center;
            gap: 0.65rem;
            padding: 0.3rem 0 0.9rem;
            border-bottom: 1px solid rgba(56, 189, 248, 0.16);
            margin-bottom: 0.85rem;
        }
        .bb-brand-logo {
            width: 38px;
            height: 38px;
            border-radius: 11px;
            background: linear-gradient(135deg, #2563EB, #06B6D4);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.25rem;
            box-shadow: 0 4px 16px rgba(6, 182, 212, 0.35);
        }
        .bb-brand-name {
            font-size: 1.2rem;
            font-weight: 800;
            color: #F8FAFC;
            line-height: 1.1;
        }
        .bb-brand-sub {
            font-size: 0.72rem;
            color: #38BDF8;
            letter-spacing: 0.04em;
        }
        .bb-status-box {
            border-radius: 12px;
            padding: 0.75rem 0.85rem;
            font-size: 0.82rem;
            margin-top: 0.75rem;
            line-height: 1.45;
        }

        /* Responsive adjustments */
        @media (max-width: 768px) {
            .bb-hero { padding: 1.65rem 1.35rem; }
            .bb-card-compact { min-height: auto; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_session_state() -> None:
    """Initialize session-scoped learning state (ready to swap for a DB later)."""
    defaults: dict[str, Any] = {
        "nav_page": PAGE_HOME,
        "analysis_history": [],         # List of validated mistake analysis dicts
        "current_analysis": None,       # Currently displayed analysis dict
        "current_explanation": None,    # Extra simpler explanation for current_analysis
        "practice_set": [],             # Active list of 3 generated practice questions
        "practice_context": None,       # {subject, question, concept, what_went_wrong}
        "practice_evaluations": {},     # {question_id: evaluation dict}
        "practice_history": [],         # Every completed practice evaluation record
        "practice_hints_open": {},      # {question_id: bool}
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def navigate_to(page: str) -> None:
    """Safely schedule a navigation transition before widgets are instantiated."""
    st.session_state["pending_nav"] = page
    st.rerun()


def render_setup_instructions() -> None:
    """Show beginner-friendly setup instructions when GEMINI_API_KEY is missing."""
    st.markdown(
        """
        <div class='bb-card' style='border-color:rgba(245,158,11,0.5); background:rgba(120,53,15,0.18);'>
            <div class='bb-card-kicker' style='color:#FBBF24;'>⚙️ GEMINI API SETUP REQUIRED</div>
            <h4 style='margin:0.2rem 0 0.5rem; color:#F8FAFC;'>Connect Your Gemini API Key to Enable Live AI Analysis</h4>
            <p style='color:#E2E8F0; font-size:0.93rem; margin:0 0 0.55rem;'>
                BrainBytes never fakes AI responses or hardcodes API keys. To analyse answers and generate
                personalized practice questions:
            </p>
            <ol style='color:#E2E8F0; font-size:0.9rem; margin:0 0 0.55rem 1.25rem; line-height:1.6;'>
                <li>Get a free-tier API key from Google AI Studio.</li>
                <li>Copy <code>.env.example</code> to a new file named <code>.env</code> in the <code>BrainBytes/</code> folder.</li>
                <li>Set <code>GEMINI_API_KEY=your_real_key_here</code> (and optionally <code>GEMINI_MODEL=gemini-2.5-flash</code>).</li>
                <li>Stop and restart Streamlit: <code>streamlit run app.py</code>.</li>
            </ol>
            <p style='color:#94A3B8; font-size:0.83rem; margin:0;'>
                You can still explore the full interface, load the sample problem, upload/validate images & PDFs,
                and inspect how everything works while your key is being configured.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar(engine: BrainBytesAIEngine) -> str:
    """Render sidebar brand header, navigation, session counters, and AI status."""
    with st.sidebar:
        st.markdown(
            """
            <div class='bb-brand'>
                <div class='bb-brand-logo'>🧠</div>
                <div>
                    <div class='bb-brand-name'>BrainBytes</div>
                    <div class='bb-brand-sub'>MISTAKE ANALYSIS AGENT</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Apply any pending navigation switch BEFORE creating the radio widget
        if "pending_nav" in st.session_state:
            st.session_state["nav_page"] = st.session_state.pop("pending_nav")

        selected = st.radio(
            "Navigation",
            options=NAV_OPTIONS,
            key="nav_page",
            label_visibility="collapsed",
        )

        # Live session quick stats (strictly real counts)
        analysed_count = len(st.session_state["analysis_history"])
        practice_count = len(st.session_state["practice_history"])
        st.markdown(
            f"""
            <div style='margin-top:1.1rem; padding:0.75rem 0.85rem; border-radius:12px;
                        background:rgba(15,29,56,0.7); border:1px solid rgba(56,189,248,0.16);'>
                <div style='font-size:0.72rem; text-transform:uppercase; letter-spacing:0.06em; color:#94A3B8; font-weight:700;'>
                    Current Session
                </div>
                <div style='display:flex; justify-content:space-between; margin-top:0.45rem; font-size:0.86rem; color:#E2E8F0;'>
                    <span>Questions Analysed</span>
                    <strong style='color:#22D3EE;'>{analysed_count}</strong>
                </div>
                <div style='display:flex; justify-content:space-between; margin-top:0.25rem; font-size:0.86rem; color:#E2E8F0;'>
                    <span>Practice Attempts</span>
                    <strong style='color:#60A5FA;'>{practice_count}</strong>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Gemini API status indicator (never prints the key itself)
        status = engine.get_status()
        if status["configured"]:
            model_note = (
                "from GEMINI_MODEL"
                if status["model_explicit"]
                else "default (set GEMINI_MODEL to override)"
            )
            st.markdown(
                f"""
                <div class='bb-status-box' style='background:rgba(16,185,129,0.12); border:1px solid rgba(16,185,129,0.38); color:#A7F3D0;'>
                    <strong>● Gemini Connected</strong><br/>
                    Model: <code>{html.escape(status['model'])}</code><br/>
                    <span style='color:#94A3B8; font-size:0.75rem;'>{model_note}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div class='bb-status-box' style='background:rgba(245,158,11,0.12); border:1px solid rgba(245,158,11,0.42); color:#FDE68A;'>
                    <strong>● API Key Missing</strong><br/>
                    Add <code>GEMINI_API_KEY</code> to <code>.env</code> and restart the app.
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown(
            "<p style='font-size:0.74rem; color:#64748B; margin-top:1.1rem; line-height:1.4;'>"
            "Built with Python, Streamlit & Google Gemini SDK. Uploaded files are never saved to disk."
            "</p>",
            unsafe_allow_html=True,
        )

    return selected


def _trigger_practice_generation(engine: BrainBytesAIEngine, analysis: dict[str, Any]) -> None:
    """Generate 3 targeted practice questions from an analysed mistake."""
    if not engine.is_configured():
        render_setup_instructions()
        return

    with st.spinner("Generating 3 personalized practice questions (Easy → Medium → Hard)..."):
        try:
            questions = generate_practice_questions(
                engine=engine,
                subject=analysis.get("subject", "General / Other"),
                question=analysis.get("original_question", ""),
                underlying_concept=analysis.get("underlying_concept", "Core concept"),
                what_went_wrong=analysis.get("what_went_wrong", ""),
                num_questions=3,
            )
        except AIEngineError as exc:
            st.error(str(exc))
            return

    st.session_state["practice_set"] = questions
    st.session_state["practice_context"] = {
        "subject": analysis.get("subject", "General / Other"),
        "question": analysis.get("original_question", ""),
        "concept": analysis.get("underlying_concept", "Core concept"),
        "what_went_wrong": analysis.get("what_went_wrong", ""),
    }
    st.session_state["practice_evaluations"] = {}
    st.session_state["practice_hints_open"] = {}
    navigate_to(PAGE_PRACTICE)


def render_home_page() -> None:
    """Render the BrainBytes landing / home view."""
    st.markdown(
        """
        <div class='bb-hero'>
            <div class='bb-pill'>AI-Powered Educational Agent</div>
            <h1 class='bb-hero-title'>BrainBytes</h1>
            <p class='bb-hero-tagline'>“Don’t just know the answer. Understand your mistake.”</p>
            <p class='bb-hero-desc'>
                Most learning apps only show the final answer. BrainBytes reads your actual step-by-step
                working—typed, photographed, or uploaded as a PDF—pinpoints the <strong>first incorrect step</strong>,
                uncovers the underlying misconception, explains it in plain beginner-friendly language, and builds
                targeted practice questions so the concept truly sticks.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cta1, cta2, cta3 = st.columns([1.2, 1.2, 2.0])
    with cta1:
        if st.button("🚀 Start Learning", type="primary", use_container_width=True):
            navigate_to(PAGE_ANALYSE)
    with cta2:
        if st.button("📊 View My Learning", use_container_width=True):
            navigate_to(PAGE_LEARNING)

    st.markdown("<div class='bb-section-label' style='margin-top:1.75rem;'>Core Features</div>", unsafe_allow_html=True)
    f1, f2, f3, f4 = st.columns(4, gap="medium")
    features = [
        (
            "🎯",
            "Pinpoint the First Mistake",
            "Inspects every line of your working to isolate the exact step where things went off track.",
        ),
        (
            "🧠",
            "Detect Misconceptions",
            "Distinguishes calculation slips from deeper conceptual misunderstandings—without guessing.",
        ),
        (
            "💡",
            "Simple Explanations",
            "Re-explains tricky rules with everyday language, clear analogies, and relatable mini-examples.",
        ),
        (
            "🏋️",
            "Targeted Practice Zone",
            "Builds 3 progressive questions (Easy → Medium → Hard) and checks if the mistake is fixed.",
        ),
    ]
    for col, (icon, title, desc) in zip((f1, f2, f3, f4), features):
        with col:
            st.markdown(
                f"""
                <div class='bb-card' style='height:100%;'>
                    <div style='font-size:1.75rem; margin-bottom:0.45rem;'>{icon}</div>
                    <div style='font-size:1rem; font-weight:700; color:#F8FAFC; margin-bottom:0.35rem;'>{title}</div>
                    <div style='font-size:0.88rem; color:#94A3B8; line-height:1.55;'>{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div class='bb-section-label' style='margin-top:1.5rem;'>How BrainBytes Works</div>", unsafe_allow_html=True)
    s1, s2, s3, s4 = st.columns(4, gap="medium")
    steps = [
        ("01", "Submit Your Work", "Type a question and your steps, snap a photo, or upload a PDF worksheet."),
        ("02", "AI Checks Every Step", "Gemini reviews your logic carefully, accepting valid alternative methods."),
        ("03", "Understand the Why", "See the first wrong step, the underlying concept, and a beginner-friendly analogy."),
        ("04", "Master With Practice", "Try 3 similar questions and track real progress inside My Learning."),
    ]
    for col, (num, title, desc) in zip((s1, s2, s3, s4), steps):
        with col:
            st.markdown(
                f"""
                <div class='bb-card' style='border-top:3px solid #22D3EE; height:100%;'>
                    <div style='font-size:0.78rem; font-weight:800; color:#22D3EE; letter-spacing:0.08em;'>STEP {num}</div>
                    <div style='font-size:0.98rem; font-weight:700; color:#F8FAFC; margin:0.25rem 0 0.35rem;'>{title}</div>
                    <div style='font-size:0.86rem; color:#94A3B8; line-height:1.5;'>{desc}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_analyse_page(engine: BrainBytesAIEngine) -> None:
    """Render the Analyse My Mistake workflow."""
    st.markdown("<h2 class='bb-page-title'>🔍 Analyse My Mistake</h2>", unsafe_allow_html=True)
    st.markdown(
        "<p class='bb-page-subtitle'>Submit your question and working steps so BrainBytes can identify where and why an error happened.</p>",
        unsafe_allow_html=True,
    )

    if not engine.is_configured():
        render_setup_instructions()

    form_data = render_submission_form()

    if form_data["submitted"]:
        if form_data["file_errors"]:
            st.error("Please fix the file upload error(s) above before analysing.")
        else:
            is_valid, validation_errors = validate_submission(
                subject=form_data["subject"],
                question=form_data["question"],
                student_answer=form_data["student_answer"],
                has_image=form_data["processed_image"] is not None,
                has_pdf=form_data["processed_pdf"] is not None,
            )
            if not is_valid:
                for err in validation_errors:
                    st.warning(err)
            elif not engine.is_configured():
                st.error(
                    "Cannot run AI analysis yet because `GEMINI_API_KEY` is missing. "
                    "Follow the setup box at the top of this page, then restart BrainBytes."
                )
            else:
                with st.spinner("BrainBytes is checking every step of your work with Gemini..."):
                    try:
                        analysis = analyse_mistake(
                            engine=engine,
                            subject=form_data["subject"],
                            question=form_data["question"],
                            student_answer=form_data["student_answer"],
                            processed_image=form_data["processed_image"],
                            processed_pdf=form_data["processed_pdf"],
                        )
                    except AIEngineError as exc:
                        st.error(str(exc))
                    else:
                        st.session_state["current_analysis"] = analysis
                        st.session_state["current_explanation"] = None
                        st.session_state["analysis_history"].append(analysis)
                        st.success("Analysis complete! Review the breakdown below.")

    current = st.session_state.get("current_analysis")
    if current:
        st.markdown("<div style='height:1.1rem'></div>", unsafe_allow_html=True)
        st.markdown("---")
        action = render_analysis_result(
            analysis=current,
            simpler_explanation=st.session_state.get("current_explanation"),
            show_actions=True,
            key_prefix="main_analysis",
        )
        if action == "explain_simpler":
            if not engine.is_configured():
                render_setup_instructions()
            else:
                with st.spinner("Creating an even simpler explanation with an analogy..."):
                    try:
                        explanation = generate_simpler_explanation(
                            engine=engine,
                            subject=current.get("subject", "General / Other"),
                            question=current.get("original_question", ""),
                            concept=current.get("underlying_concept", "Core concept"),
                            what_went_wrong=current.get("what_went_wrong", ""),
                        )
                    except AIEngineError as exc:
                        st.error(str(exc))
                    else:
                        st.session_state["current_explanation"] = explanation
                        st.rerun()
        elif action == "generate_practice":
            _trigger_practice_generation(engine, current)


def render_learning_page(engine: BrainBytesAIEngine) -> None:
    """Render the My Learning progress dashboard."""
    st.markdown("<h2 class='bb-page-title'>📊 My Learning</h2>", unsafe_allow_html=True)
    st.markdown(
        "<p class='bb-page-subtitle'>Track your real session progress, recurring misconceptions, and practice accuracy.</p>",
        unsafe_allow_html=True,
    )

    action = render_dashboard(
        analysis_history=st.session_state["analysis_history"],
        practice_history=st.session_state["practice_history"],
    )

    if action:
        idx = action["index"]
        record = st.session_state["analysis_history"][idx]
        if action["action"] == "open_analysis":
            st.session_state["current_analysis"] = record
            st.session_state["current_explanation"] = None
            navigate_to(PAGE_ANALYSE)
        elif action["action"] == "practice_from_history":
            _trigger_practice_generation(engine, record)

    if st.session_state["analysis_history"] or st.session_state["practice_history"]:
        st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)
        if st.button("Clear Current Session History"):
            st.session_state["analysis_history"] = []
            st.session_state["practice_history"] = []
            st.session_state["current_analysis"] = None
            st.session_state["current_explanation"] = None
            st.session_state["practice_set"] = []
            st.session_state["practice_context"] = None
            st.session_state["practice_evaluations"] = {}
            st.rerun()


def render_practice_page(engine: BrainBytesAIEngine) -> None:
    """Render the personalized Practice Zone with hidden answers until attempted."""
    st.markdown("<h2 class='bb-page-title'>🏋️ Practice Zone</h2>", unsafe_allow_html=True)
    st.markdown(
        "<p class='bb-page-subtitle'>Strengthen your weak concepts with 3 progressive questions—from Easy to Hard.</p>",
        unsafe_allow_html=True,
    )

    if not engine.is_configured():
        render_setup_instructions()

    # Custom Practice Generator expander so students can also start practice directly here
    with st.expander(
        "➕ Generate a New 3-Question Practice Set",
        expanded=not bool(st.session_state["practice_set"]),
    ):
        past_concepts = list(
            dict.fromkeys(
                str(item.get("underlying_concept", "")).strip()
                for item in st.session_state["analysis_history"]
                if str(item.get("underlying_concept", "")).strip()
            )
        )
        p_col1, p_col2 = st.columns([1, 2])
        with p_col1:
            p_subject = st.selectbox("Subject", SUPPORTED_SUBJECTS, key="practice_gen_subject")
        with p_col2:
            default_concept = past_concepts[-1] if past_concepts else ""
            p_concept = st.text_input(
                "Concept or Misconception to Practice",
                value=default_concept,
                placeholder="Example: Inverse operations in linear equations",
                key="practice_gen_concept",
            )
        if past_concepts:
            st.caption("Recent concepts from this session: " + " · ".join(past_concepts[-3:]))

        if st.button("Generate 3 Practice Questions", type="primary", key="practice_gen_btn"):
            if not p_concept.strip():
                st.warning("Please enter a concept or analyse a question first.")
            elif not engine.is_configured():
                st.error("Please configure `GEMINI_API_KEY` in `.env` and restart BrainBytes.")
            else:
                synthetic_analysis = {
                    "subject": p_subject,
                    "original_question": f"Targeted practice on: {p_concept.strip()}",
                    "underlying_concept": p_concept.strip(),
                    "what_went_wrong": "",
                }
                _trigger_practice_generation(engine, synthetic_analysis)

    practice_set: list[dict[str, Any]] = st.session_state["practice_set"]
    context = st.session_state.get("practice_context") or {}
    evaluations: dict[int, dict[str, Any]] = st.session_state["practice_evaluations"]

    if not practice_set:
        st.markdown(
            """
            <div class='bb-card' style='text-align:center; padding:2rem 1.4rem;'>
                <div style='font-size:2rem; margin-bottom:0.45rem;'>🧩</div>
                <h3 style='margin:0 0 0.45rem; color:#F8FAFC;'>No Active Practice Set Yet</h3>
                <p style='color:#94A3B8; max-width:520px; margin:0 auto;'>
                    Analyse a mistake first and click <strong>Practice This Concept</strong>,
                    or enter any topic in the box above to generate 3 tailored questions.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    st.markdown(
        f"""
        <div class='bb-spotlight-card'>
            <div class='bb-card-kicker' style='color:#22D3EE;'>TARGETED CONCEPT</div>
            <div style='color:#F8FAFC; font-weight:700; font-size:1.05rem;'>
                {html.escape(context.get('concept', 'Core Concept'))}
            </div>
            <div style='color:#94A3B8; font-size:0.86rem; margin-top:0.2rem;'>
                Subject: {html.escape(context.get('subject', 'General'))} ·
                Completed: {len(evaluations)} / {len(practice_set)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    difficulty_colors = {
        "Easy": "#10B981",
        "Medium": "#F59E0B",
        "Hard": "#F43F5E",
    }

    for q in practice_set:
        q_id = q["id"]
        difficulty = q.get("difficulty", "Medium")
        diff_color = difficulty_colors.get(difficulty, "#38BDF8")

        st.markdown(
            f"""
            <div class='bb-card'>
                <div style='display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem; margin-bottom:0.45rem;'>
                    <span style='font-size:0.78rem; font-weight:800; color:#38BDF8; letter-spacing:0.06em;'>
                        PRACTICE QUESTION {q_id}
                    </span>
                    <span class='bb-badge' style='border-color:{diff_color}; color:{diff_color};'>
                        {html.escape(difficulty)}
                    </span>
                </div>
                <div style='font-size:1.05rem; font-weight:600; color:#F8FAFC; line-height:1.55;'>
                    {html.escape(q.get('question', ''))}
                </div>
                <div style='font-size:0.82rem; color:#94A3B8; margin-top:0.35rem;'>
                    Focus: {html.escape(q.get('focus_concept', ''))}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Optional hint toggle (never reveals final answer!)
        with st.expander(f"Need a hint for Question {q_id}?"):
            st.info(q.get("hint", "Try breaking the problem into smaller steps."))

        attempt_key = f"practice_attempt_{q_id}_{hash(q.get('question', ''))}"
        student_attempt = st.text_area(
            f"Your answer & working for Question {q_id}",
            key=attempt_key,
            height=90,
            placeholder="Write your working steps and final answer here...",
        )

        already_evaluated = evaluations.get(q_id)
        submit_label = "Re-check My Answer" if already_evaluated else f"Check Answer for Q{q_id}"

        if st.button(submit_label, key=f"check_q_{q_id}", type="primary"):
            is_valid, err = validate_practice_answer(student_attempt)
            if not is_valid:
                st.warning(err)
            elif not engine.is_configured():
                st.error("Please configure `GEMINI_API_KEY` in `.env` and restart BrainBytes.")
            else:
                with st.spinner(f"Evaluating your attempt for Question {q_id}..."):
                    try:
                        evaluation = evaluate_practice_answer(
                            engine=engine,
                            subject=context.get("subject", "General / Other"),
                            practice_question=q.get("question", ""),
                            student_attempt=student_attempt,
                            expected_answer=q.get("expected_answer", ""),
                            original_misconception=context.get("concept", ""),
                        )
                    except AIEngineError as exc:
                        st.error(str(exc))
                    else:
                        evaluations[q_id] = evaluation
                        st.session_state["practice_history"].append(
                            {
                                "subject": context.get("subject", "General / Other"),
                                "concept": context.get("concept", ""),
                                "difficulty": difficulty,
                                "question": q.get("question", ""),
                                "student_attempt": student_attempt,
                                "is_correct": evaluation.get("is_correct"),
                                "misconception_resolved": evaluation.get("misconception_resolved"),
                            }
                        )
                        st.rerun()

        # Reveal answer & feedback ONLY after the student submits an attempt
        if already_evaluated:
            is_ok = already_evaluated.get("is_correct")
            if is_ok is True:
                st.success(f"**Correct!** {already_evaluated.get('feedback', '')}")
            elif is_ok is False:
                st.error(f"**Not quite yet.** {already_evaluated.get('feedback', '')}")
            else:
                st.warning(f"**Needs a little more detail.** {already_evaluated.get('feedback', '')}")

            if already_evaluated.get("mistake_explanation"):
                st.markdown(f"**What to fix:** {already_evaluated['mistake_explanation']}")

            res_status = already_evaluated.get("misconception_resolved", "unclear")
            res_map = {
                "yes": ("🟢 Original misconception appears resolved!", "#10B981"),
                "partially": ("🟡 Partial progress — almost there!", "#F59E0B"),
                "no": ("🔴 Original misconception is still showing up.", "#F43F5E"),
                "unclear": ("🔵 Unable to tell yet — show more steps next time.", "#38BDF8"),
            }
            res_label, res_color = res_map.get(res_status, res_map["unclear"])
            res_note = already_evaluated.get("misconception_check_note", "")
            st.markdown(
                f"""
                <div class='bb-step-row' style='border-left-color:{res_color};'>
                    <strong style='color:{res_color};'>{res_label}</strong>
                    <div style='color:#CBD5E1; font-size:0.9rem; margin-top:0.2rem;'>
                        {html.escape(res_note)}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.expander(f"View Verified Answer & Solution Steps (Q{q_id})"):
                st.markdown(f"**Expected Answer:** `{already_evaluated.get('correct_answer', q.get('expected_answer', ''))}`")
                steps = already_evaluated.get("solution_steps") or q.get("solution_steps") or []
                for step in steps:
                    st.markdown(f"- {step}")
                if already_evaluated.get("next_tip"):
                    st.info(f"**Next tip:** {already_evaluated['next_tip']}")

        st.markdown("<div style='height:0.65rem'></div>", unsafe_allow_html=True)


def render_about_page() -> None:
    """Render the About BrainBytes overview."""
    st.markdown("<h2 class='bb-page-title'>ℹ️ About BrainBytes</h2>", unsafe_allow_html=True)
    st.markdown(
        "<p class='bb-page-subtitle'>Don’t just know the answer. Understand your mistake.</p>",
        unsafe_allow_html=True,
    )

    a1, a2 = st.columns(2, gap="large")
    with a1:
        st.markdown(
            """
            <div class='bb-card' style='height:100%;'>
                <div class='bb-card-kicker' style='color:#F43F5E;'>THE PROBLEM</div>
                <h4 style='margin:0.25rem 0 0.5rem; color:#F8FAFC;'>Correct Answers Don't Always Teach</h4>
                <p class='bb-card-body'>
                    Most homework tools give students the final solution right away. When a student memorizes
                    an answer without knowing <em>which</em> step went wrong or <em>why</em>, the same mistake
                    comes back on the next exam.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with a2:
        st.markdown(
            """
            <div class='bb-card' style='height:100%;'>
                <div class='bb-card-kicker' style='color:#10B981;'>THE BRAINBYTES APPROACH</div>
                <h4 style='margin:0.25rem 0 0.5rem; color:#F8FAFC;'>Diagnose First, Practice Second</h4>
                <p class='bb-card-body'>
                    BrainBytes acts like a patient tutor: it examines the student's actual work, isolates the
                    first incorrect step, separates careless arithmetic slips from conceptual gaps, explains
                    things simply with analogies, and creates progressive practice to confirm mastery.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div class='bb-section-label'>How AI Helps Students Learn Responsibly</div>", unsafe_allow_html=True)
    st.markdown(
        """
        <div class='bb-card'>
            <ul style='color:#E2E8F0; line-height:1.75; margin:0; padding-left:1.25rem;'>
                <li><strong>Doesn't invent your working:</strong> Only analyses steps you actually wrote or photographed.</li>
                <li><strong>Accepts valid alternatives:</strong> Different methods and equivalent formats (like <code>1/2</code> vs <code>0.5</code>) are respected.</li>
                <li><strong>Admits uncertainty:</strong> Flags blurry images or incomplete work and asks for clarification instead of guessing.</li>
                <li><strong>Protects privacy:</strong> Uploaded images and PDFs stay in memory only and are never saved permanently by default.</li>
                <li><strong>Honest progress tracking:</strong> Every chart in <em>My Learning</em> reflects real session attempts only.</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div class='bb-section-label'>Technology Stack</div>", unsafe_allow_html=True)
    t1, t2, t3 = st.columns(3, gap="medium")
    stack_cards = [
        ("Frontend & Dashboard", "Python + Streamlit + Altair dark-theme charts"),
        ("AI Reasoning", "Google Gemini via the official google-genai SDK"),
        ("Document Processing", "PyPDF for PDF text · Pillow for image handling · python-dotenv for config"),
    ]
    for col, (title, detail) in zip((t1, t2, t3), stack_cards):
        with col:
            st.markdown(
                f"""
                <div class='bb-card'>
                    <div class='bb-card-kicker' style='color:#22D3EE;'>{title}</div>
                    <div class='bb-card-body'>{detail}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def main() -> None:
    """Entry point for the BrainBytes Streamlit application."""
    st.set_page_config(
        page_title="BrainBytes — AI Student Mistake Analysis",
        page_icon="🧠",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    inject_custom_css()
    init_session_state()

    engine = BrainBytesAIEngine()
    current_page = render_sidebar(engine)

    if current_page == PAGE_HOME:
        render_home_page()
    elif current_page == PAGE_ANALYSE:
        render_analyse_page(engine)
    elif current_page == PAGE_LEARNING:
        render_learning_page(engine)
    elif current_page == PAGE_PRACTICE:
        render_practice_page(engine)
    elif current_page == PAGE_ABOUT:
        render_about_page()


if __name__ == "__main__":
    main()
