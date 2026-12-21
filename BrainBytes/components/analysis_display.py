"""Structured UI display for BrainBytes mistake analysis & simple explanations."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

MISTAKE_TYPE_LABELS: dict[str, tuple[str, str]] = {
    "none": ("No Mistake Found", "#10B981"),
    "calculation_error": ("Calculation Mistake", "#F59E0B"),
    "conceptual_misunderstanding": ("Conceptual Misunderstanding", "#F43F5E"),
    "careless_error": ("Missed / Careless Step", "#FB923C"),
    "incomplete_work": ("Incomplete Work", "#38BDF8"),
}

CONFIDENCE_COLORS: dict[str, str] = {
    "high": "#10B981",
    "medium": "#F59E0B",
    "low": "#94A3B8",
}


def _esc(value: Any) -> str:
    """HTML-escape text and preserve newlines cleanly for safe HTML cards."""
    return html.escape(str(value or "")).replace("\n", "<br/>")


def render_analysis_result(
    analysis: dict[str, Any],
    simpler_explanation: dict[str, Any] | None = None,
    show_actions: bool = True,
    key_prefix: str = "analysis",
) -> str | None:
    """Display all 11 required mistake-analysis fields in modern dark cards.

    Returns an action string when a button is clicked:
        "explain_simpler" | "generate_practice" | None
    """
    is_correct = analysis.get("is_correct")
    mistake_type = str(analysis.get("mistake_type", "incomplete_work")).lower()
    mistake_label, mistake_color = MISTAKE_TYPE_LABELS.get(
        mistake_type, ("Analysis Complete", "#38BDF8")
    )
    confidence = str(analysis.get("confidence_level", "medium")).lower()
    conf_color = CONFIDENCE_COLORS.get(confidence, "#94A3B8")

    if is_correct is True:
        verdict_title = "Great Job! Your Answer Is Correct"
        verdict_color = "#10B981"
        verdict_bg = "rgba(16, 185, 129, 0.12)"
        verdict_icon = "✅"
    elif is_correct is False:
        verdict_title = "Mistake Detected — Let's Understand Why"
        verdict_color = "#F43F5E"
        verdict_bg = "rgba(244, 63, 94, 0.12)"
        verdict_icon = "🎯"
    else:
        verdict_title = "More Information Needed for a Fair Check"
        verdict_color = "#F59E0B"
        verdict_bg = "rgba(245, 158, 11, 0.12)"
        verdict_icon = "❓"

    subject_safe = _esc(analysis.get("subject", "General"))
    conf_label = confidence.title()

    # Verdict Header Banner
    st.markdown(
        f"""
        <div class='bb-verdict-banner' style='background:{verdict_bg}; border-color:{verdict_color};'>
            <div style='display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:0.75rem;'>
                <div>
                    <div style='font-size:1.35rem; font-weight:700; color:#F8FAFC;'>
                        {verdict_icon} {verdict_title}
                    </div>
                    <div style='color:#CBD5E1; font-size:0.9rem; margin-top:0.2rem;'>
                        Subject: <strong>{subject_safe}</strong>
                    </div>
                </div>
                <div style='display:flex; flex-wrap:wrap; gap:0.5rem;'>
                    <span class='bb-badge' style='border-color:{mistake_color}; color:{mistake_color};'>
                        {html.escape(mistake_label)}
                    </span>
                    <span class='bb-badge' style='border-color:{conf_color}; color:{conf_color};'>
                        Confidence: {conf_label}
                    </span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if analysis.get("clarification_needed"):
        st.warning(f"**Clarification needed:** {analysis['clarification_needed']}")

    if analysis.get("confidence_note"):
        st.info(f"**Note on certainty:** {analysis['confidence_note']}")

    # Row 1: Original Question | Student Answer | Correct Answer
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        st.markdown(
            f"""
            <div class='bb-card bb-card-compact'>
                <div class='bb-card-kicker'>1 · ORIGINAL QUESTION</div>
                <div class='bb-card-body'>{_esc(analysis.get('original_question'))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f"""
            <div class='bb-card bb-card-compact'>
                <div class='bb-card-kicker'>2 · YOUR SUBMITTED ANSWER</div>
                <div class='bb-card-body bb-mono'>{_esc(analysis.get('student_answer'))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f"""
            <div class='bb-card bb-card-compact bb-card-accent'>
                <div class='bb-card-kicker' style='color:#22D3EE;'>3 · CORRECT ANSWER</div>
                <div class='bb-card-body' style='font-size:1.15rem; font-weight:700; color:#F8FAFC;'>
                    {_esc(analysis.get('correct_answer'))}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # First Incorrect Step Spotlight
    st.markdown(
        f"""
        <div class='bb-spotlight-card'>
            <div class='bb-card-kicker' style='color:{verdict_color};'>
                4 · FIRST INCORRECT STEP
            </div>
            <div style='font-size:1.05rem; font-weight:600; color:#F8FAFC; margin-top:0.35rem;'>
                {_esc(analysis.get('first_incorrect_step'))}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Optional visual breakdown of every step the student wrote
    working_steps = analysis.get("working_steps") or []
    if working_steps:
        st.markdown("<div class='bb-section-label'>Step-by-Step Review of Your Working</div>", unsafe_allow_html=True)
        for idx, step in enumerate(working_steps, start=1):
            status = str(step.get("status", "unclear")).lower()
            if status == "correct":
                icon, color = "✓", "#10B981"
            elif status == "incorrect":
                icon, color = "✕", "#F43F5E"
            else:
                icon, color = "?", "#F59E0B"
            st.markdown(
                f"""
                <div class='bb-step-row' style='border-left-color:{color};'>
                    <div style='display:flex; gap:0.65rem; align-items:flex-start;'>
                        <span style='color:{color}; font-weight:800; font-size:1rem;'>{icon}</span>
                        <div>
                            <div style='color:#F1F5F9; font-weight:600;'>Step {idx}: {_esc(step.get('step'))}</div>
                            <div style='color:#94A3B8; font-size:0.9rem; margin-top:0.15rem;'>{_esc(step.get('feedback'))}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Row 2: What Went Wrong & Underlying Concept
    d1, d2 = st.columns(2, gap="medium")
    with d1:
        st.markdown(
            f"""
            <div class='bb-card'>
                <div class='bb-card-kicker' style='color:#38BDF8;'>5 · WHAT WENT WRONG</div>
                <div class='bb-card-body'>{_esc(analysis.get('what_went_wrong'))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with d2:
        st.markdown(
            f"""
            <div class='bb-card'>
                <div class='bb-card-kicker' style='color:#22D3EE;'>6 · UNDERLYING CONCEPT / MISCONCEPTION</div>
                <div class='bb-card-body' style='font-weight:600; color:#F8FAFC;'>
                    {_esc(analysis.get('underlying_concept'))}
                </div>
                <div class='bb-card-kicker' style='color:#94A3B8; margin-top:0.9rem;'>7 · WHY THIS APPROACH DOESN'T WORK</div>
                <div class='bb-card-body'>{_esc(analysis.get('why_approach_does_not_work'))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Row 3: Correct Step-by-Step Solution
    steps_list = analysis.get("correct_step_by_step") or []
    if steps_list:
        steps_html = "".join(
            f"<li style='margin-bottom:0.45rem; color:#E2E8F0;'>{_esc(item)}</li>"
            for item in steps_list
        )
        solution_inner = f"<ol style='margin:0.4rem 0 0 1.2rem; padding:0;'>{steps_html}</ol>"
    else:
        solution_inner = f"<div class='bb-card-body'>{_esc(analysis.get('correct_answer'))}</div>"

    st.markdown(
        f"""
        <div class='bb-card'>
            <div class='bb-card-kicker' style='color:#10B981;'>8 · CORRECT STEP-BY-STEP SOLUTION</div>
            {solution_inner}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Row 4: Simple Explanation & Helpful Example
    e1, e2 = st.columns(2, gap="medium")
    with e1:
        st.markdown(
            f"""
            <div class='bb-card'>
                <div class='bb-card-kicker' style='color:#60A5FA;'>9 · SIMPLER EXPLANATION</div>
                <div class='bb-card-body'>{_esc(analysis.get('simple_explanation'))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with e2:
        st.markdown(
            f"""
            <div class='bb-card'>
                <div class='bb-card-kicker' style='color:#22D3EE;'>10 · HELPFUL EXAMPLE</div>
                <div class='bb-card-body'>{_esc(analysis.get('helpful_example'))}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Extra "Explain Even Simpler" card if already generated
    if simpler_explanation:
        render_simpler_explanation(simpler_explanation)

    # Action Buttons
    triggered_action: str | None = None
    if show_actions:
        st.markdown("<div style='height:0.65rem'></div>", unsafe_allow_html=True)
        a1, a2 = st.columns(2, gap="medium")
        with a1:
            if st.button(
                "💡 Explain Even Simpler (With Analogy)",
                key=f"{key_prefix}_explain_btn",
                use_container_width=True,
            ):
                triggered_action = "explain_simpler"
        with a2:
            if st.button(
                "🏋️ Practice This Concept (3 Questions)",
                key=f"{key_prefix}_practice_btn",
                type="primary",
                use_container_width=True,
            ):
                triggered_action = "generate_practice"

    return triggered_action


def render_simpler_explanation(explanation: dict[str, Any]) -> None:
    """Render the extra beginner-friendly explanation card."""
    steps = explanation.get("step_by_step_guide") or []
    steps_html = "".join(
        f"<li style='margin-bottom:0.35rem; color:#E2E8F0;'>{_esc(s)}</li>" for s in steps
    )

    extras_html = ""
    if explanation.get("mini_example"):
        extras_html += (
            f"<p style='margin:0.65rem 0 0; color:#CBD5E1;'>"
            f"<strong style='color:#22D3EE;'>Mini Example:</strong> {_esc(explanation['mini_example'])}</p>"
        )
    if explanation.get("common_trap"):
        extras_html += (
            f"<p style='margin:0.5rem 0 0; color:#CBD5E1;'>"
            f"<strong style='color:#F59E0B;'>Watch Out For:</strong> {_esc(explanation['common_trap'])}</p>"
        )
    if explanation.get("memory_tip"):
        extras_html += (
            f"<p style='margin:0.5rem 0 0; color:#CBD5E1;'>"
            f"<strong style='color:#10B981;'>Memory Tip:</strong> {_esc(explanation['memory_tip'])}</p>"
        )

    st.markdown(
        f"""
        <div class='bb-card bb-card-glow'>
            <div class='bb-card-kicker' style='color:#22D3EE;'>💡 EXTRA SIMPLE EXPLANATION</div>
            <h4 style='margin:0.35rem 0 0.4rem; color:#F8FAFC;'>{_esc(explanation.get('concept_title'))}</h4>
            <p style='color:#E2E8F0; font-size:1.02rem; margin:0 0 0.65rem;'>
                {_esc(explanation.get('one_line_summary'))}
            </p>
            <div style='background:rgba(34,211,238,0.08); border-left:3px solid #22D3EE; padding:0.65rem 0.9rem; border-radius:8px; margin-bottom:0.75rem;'>
                <strong style='color:#22D3EE;'>Real-World Analogy:</strong>
                <span style='color:#E2E8F0;'> {_esc(explanation.get('analogy'))}</span>
            </div>
            {"<ol style='margin:0.35rem 0 0.35rem 1.2rem;'>" + steps_html + "</ol>" if steps_html else ""}
            {extras_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
