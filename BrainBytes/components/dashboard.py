"""Session-based student progress dashboard component for BrainBytes.

Strictly displays real session activity recorded in `st.session_state`—never
fabricates statistics or fake learning history.
"""

from __future__ import annotations

import html
from collections import Counter
from typing import Any

import altair as alt
import pandas as pd
import streamlit as st


def compute_learning_stats(
    analysis_history: list[dict[str, Any]],
    practice_history: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute real session metrics from recorded analyses and practice attempts."""
    total_attempted = len(analysis_history)
    correct_count = sum(1 for item in analysis_history if item.get("is_correct") is True)
    incorrect_count = sum(1 for item in analysis_history if item.get("is_correct") is False)
    unclear_count = total_attempted - correct_count - incorrect_count

    misconceptions = [
        str(item.get("underlying_concept", "")).strip()
        for item in analysis_history
        if item.get("is_correct") is False and str(item.get("underlying_concept", "")).strip()
    ]
    unique_misconceptions = len(set(misconceptions))
    misconception_counts = Counter(misconceptions)

    practice_completed = len(practice_history)
    practice_correct = sum(1 for item in practice_history if item.get("is_correct") is True)
    practice_accuracy = (
        round((practice_correct / practice_completed) * 100, 1)
        if practice_completed > 0
        else None
    )

    return {
        "total_attempted": total_attempted,
        "correct_count": correct_count,
        "incorrect_count": incorrect_count,
        "unclear_count": unclear_count,
        "unique_misconceptions": unique_misconceptions,
        "misconception_counts": misconception_counts,
        "practice_completed": practice_completed,
        "practice_correct": practice_correct,
        "practice_accuracy": practice_accuracy,
    }


def _metric_card(label: str, value: str, accent: str = "#22D3EE", subtext: str = "") -> str:
    return f"""
    <div class='bb-metric-card'>
        <div class='bb-metric-label'>{html.escape(label)}</div>
        <div class='bb-metric-value' style='color:{accent};'>{html.escape(value)}</div>
        <div class='bb-metric-sub'>{html.escape(subtext)}</div>
    </div>
    """


def render_dashboard(
    analysis_history: list[dict[str, Any]],
    practice_history: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Render the My Learning progress dashboard.

    Returns a dict describing a user action if they click a history button
    (for example, viewing a past analysis or jumping to Practice Zone).
    """
    stats = compute_learning_stats(analysis_history, practice_history)

    # Top KPI row
    m1, m2, m3, m4, m5, m6 = st.columns(6, gap="small")
    with m1:
        st.markdown(
            _metric_card("Analysed", str(stats["total_attempted"]), "#38BDF8", "This session"),
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            _metric_card("Correct", str(stats["correct_count"]), "#10B981", "Initial attempts"),
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            _metric_card("Mistakes", str(stats["incorrect_count"]), "#F43F5E", "Found & explained"),
            unsafe_allow_html=True,
        )
    with m4:
        st.markdown(
            _metric_card("Misconceptions", str(stats["unique_misconceptions"]), "#F59E0B", "Unique concepts"),
            unsafe_allow_html=True,
        )
    with m5:
        st.markdown(
            _metric_card("Practice Done", str(stats["practice_completed"]), "#60A5FA", "Graded attempts"),
            unsafe_allow_html=True,
        )
    with m6:
        acc_text = f"{stats['practice_accuracy']:.0f}%" if stats["practice_accuracy"] is not None else "—"
        acc_sub = (
            f"{stats['practice_correct']}/{stats['practice_completed']} right"
            if stats["practice_completed"] > 0
            else "No practice yet"
        )
        st.markdown(
            _metric_card("Practice Accuracy", acc_text, "#22D3EE", acc_sub),
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

    # Honest empty state
    if not analysis_history and not practice_history:
        st.markdown(
            """
            <div class='bb-card' style='text-align:center; padding:2.2rem 1.5rem;'>
                <div style='font-size:2.2rem; margin-bottom:0.5rem;'>📊</div>
                <h3 style='margin:0 0 0.5rem; color:#F8FAFC;'>Your Learning Dashboard Is Ready</h3>
                <p style='color:#94A3B8; max-width:540px; margin:0 auto;'>
                    No fake numbers here! Once you analyse a question or complete a practice attempt,
                    your real accuracy, mistake patterns, and identified misconceptions will appear here.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return None

    # Charts Row
    chart_col1, chart_col2 = st.columns(2, gap="large")

    with chart_col1:
        st.markdown("<div class='bb-section-label'>Attempt Outcomes Breakdown</div>", unsafe_allow_html=True)
        outcome_df = pd.DataFrame(
            [
                {"Outcome": "Correct", "Count": stats["correct_count"]},
                {"Outcome": "Incorrect", "Count": stats["incorrect_count"]},
                {"Outcome": "Needs Clarification", "Count": stats["unclear_count"]},
            ]
        )
        outcome_df = outcome_df[outcome_df["Count"] > 0]
        if not outcome_df.empty:
            bar_chart = (
                alt.Chart(outcome_df)
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, size=48)
                .encode(
                    x=alt.X("Outcome:N", sort=None, axis=alt.Axis(labelColor="#CBD5E1", title=None)),
                    y=alt.Y("Count:Q", axis=alt.Axis(labelColor="#CBD5E1", title="Questions", tickMinStep=1)),
                    color=alt.Color(
                        "Outcome:N",
                        scale=alt.Scale(
                            domain=["Correct", "Incorrect", "Needs Clarification"],
                            range=["#10B981", "#F43F5E", "#F59E0B"],
                        ),
                        legend=None,
                    ),
                    tooltip=["Outcome", "Count"],
                )
                .properties(height=240, background="transparent")
                .configure_view(strokeWidth=0)
                .configure_axis(gridColor="rgba(148,163,184,0.12)", domainColor="rgba(148,163,184,0.25)")
            )
            st.altair_chart(bar_chart, width="stretch")
        else:
            st.caption("Analyse a question to view outcome counts.")

    with chart_col2:
        st.markdown("<div class='bb-section-label'>Practice Accuracy Trend</div>", unsafe_allow_html=True)
        if practice_history:
            rows = []
            running_correct = 0
            for idx, attempt in enumerate(practice_history, start=1):
                if attempt.get("is_correct") is True:
                    running_correct += 1
                rows.append(
                    {
                        "Attempt": idx,
                        "Cumulative Accuracy (%)": round((running_correct / idx) * 100, 1),
                        "Result": "Correct" if attempt.get("is_correct") is True else "Needs Review",
                    }
                )
            trend_df = pd.DataFrame(rows)
            line_chart = (
                alt.Chart(trend_df)
                .mark_line(point=alt.OverlayMarkDef(color="#22D3EE", size=70), color="#38BDF8", strokeWidth=3)
                .encode(
                    x=alt.X("Attempt:Q", axis=alt.Axis(labelColor="#CBD5E1", tickMinStep=1)),
                    y=alt.Y(
                        "Cumulative Accuracy (%):Q",
                        scale=alt.Scale(domain=[0, 100]),
                        axis=alt.Axis(labelColor="#CBD5E1"),
                    ),
                    tooltip=["Attempt", "Cumulative Accuracy (%)", "Result"],
                )
                .properties(height=240, background="transparent")
                .configure_view(strokeWidth=0)
                .configure_axis(gridColor="rgba(148,163,184,0.12)", domainColor="rgba(148,163,184,0.25)")
            )
            st.altair_chart(line_chart, width="stretch")
        else:
            st.markdown(
                """
                <div class='bb-card' style='height:240px; display:flex; align-items:center; justify-content:center; text-align:center;'>
                    <p style='color:#94A3B8; margin:0;'>
                        Complete practice questions in the <strong>Practice Zone</strong><br/>
                        to track your accuracy over time.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Identified Misconceptions Section
    if stats["misconception_counts"]:
        st.markdown("<div class='bb-section-label'>Identified Misconceptions</div>", unsafe_allow_html=True)
        cols = st.columns(2, gap="small")
        for idx, (concept, count) in enumerate(stats["misconception_counts"].most_common()):
            with cols[idx % 2]:
                label = "time" if count == 1 else "times"
                st.markdown(
                    f"""
                    <div class='bb-step-row' style='border-left-color:#22D3EE; display:flex; justify-content:space-between; align-items:center;'>
                        <span style='color:#F1F5F9; font-weight:500;'>{html.escape(concept)}</span>
                        <span class='bb-badge' style='border-color:#22D3EE; color:#22D3EE;'>{count} {label}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # Session Analysis History
    requested_action: dict[str, Any] | None = None
    if analysis_history:
        st.markdown("<div class='bb-section-label'>Previously Analysed Questions (This Session)</div>", unsafe_allow_html=True)
        for rev_idx in range(len(analysis_history) - 1, -1, -1):
            record = analysis_history[rev_idx]
            is_correct = record.get("is_correct")
            badge_icon = "✅" if is_correct is True else ("🎯" if is_correct is False else "❓")
            question_preview = str(record.get("original_question", "")).strip()
            if len(question_preview) > 70:
                question_preview = question_preview[:70] + "..."
            subject = record.get("subject", "General")
            with st.expander(f"{badge_icon} [{subject}] {question_preview}"):
                st.markdown(f"**Your Answer:** `{record.get('student_answer', '')}`")
                st.markdown(f"**Correct Answer:** `{record.get('correct_answer', '')}`")
                st.markdown(f"**Concept / Misconception:** {record.get('underlying_concept', '')}")
                st.markdown(f"**Summary:** {record.get('what_went_wrong', '')}")
                b1, b2 = st.columns([1, 1])
                with b1:
                    if st.button("Open Full Analysis", key=f"hist_open_{rev_idx}", use_container_width=True):
                        requested_action = {"action": "open_analysis", "index": rev_idx}
                with b2:
                    if st.button(
                        "Practice This Concept",
                        key=f"hist_practice_{rev_idx}",
                        type="primary",
                        use_container_width=True,
                    ):
                        requested_action = {"action": "practice_from_history", "index": rev_idx}

    return requested_action
