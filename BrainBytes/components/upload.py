"""Student question, working, and file-upload UI component for BrainBytes."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from utils.file_processor import FileProcessingError, ProcessedImage, ProcessedPDF, process_image, process_pdf
from utils.validators import MAX_FILE_SIZE_MB, SUPPORTED_SUBJECTS

SAMPLE_QUESTION = "Solve 2x + 5 = 15."
SAMPLE_WORKING = "2x + 5 = 15\n2x = 10\nx = 10"


def _apply_sample_problem() -> None:
    """Populate the form with the classic algebra example (still uses real AI to analyse)."""
    st.session_state["input_subject"] = "Mathematics"
    st.session_state["input_question"] = SAMPLE_QUESTION
    st.session_state["input_answer"] = SAMPLE_WORKING


def _clear_form() -> None:
    """Clear typed inputs in the mistake analysis form."""
    st.session_state["input_question"] = ""
    st.session_state["input_answer"] = ""


def render_submission_form() -> dict[str, Any]:
    """Render the Analyse My Mistake input panel and return validated payload.

    Returns a dict with:
        submitted (bool), subject, question, student_answer,
        processed_image (ProcessedImage | None),
        processed_pdf (ProcessedPDF | None),
        file_errors (list[str])
    """
    st.session_state.setdefault("input_subject", SUPPORTED_SUBJECTS[0])
    st.session_state.setdefault("input_question", "")
    st.session_state.setdefault("input_answer", "")

    # Helpful quick-fill controls (does NOT fake any AI result)
    ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([2.2, 1.1, 0.9])
    with ctrl_col1:
        st.markdown(
            "<p style='color:#94A3B8; font-size:0.9rem; margin:0.35rem 0;'>"
            "Type your question and step-by-step working, or upload a photo/PDF of your work."
            "</p>",
            unsafe_allow_html=True,
        )
    with ctrl_col2:
        st.button(
            "Load Sample Problem",
            on_click=_apply_sample_problem,
            use_container_width=True,
            help="Fills in the example: Solve 2x + 5 = 15 (still analysed by Gemini).",
        )
    with ctrl_col3:
        st.button(
            "Clear Text",
            on_click=_clear_form,
            use_container_width=True,
        )

    left_col, right_col = st.columns([1.35, 1.0], gap="large")

    with left_col:
        st.markdown("<div class='bb-section-label'>1. Subject & Your Work</div>", unsafe_allow_html=True)
        subject = st.selectbox(
            "Subject",
            options=SUPPORTED_SUBJECTS,
            key="input_subject",
        )
        question = st.text_area(
            "Question",
            key="input_question",
            height=105,
            placeholder="Example: Solve 2x + 5 = 15. (Leave blank if clearly shown in your uploaded photo or PDF.)",
        )
        student_answer = st.text_area(
            "Your Attempted Answer / Working Steps",
            key="input_answer",
            height=160,
            placeholder=(
                "Write each step you took so BrainBytes can spot the exact first mistake:\n"
                "2x + 5 = 15\n"
                "2x = 10\n"
                "x = 10"
            ),
        )

    processed_image: ProcessedImage | None = None
    processed_pdf: ProcessedPDF | None = None
    file_errors: list[str] = []

    with right_col:
        st.markdown(
            f"<div class='bb-section-label'>2. Optional Uploads (Max {MAX_FILE_SIZE_MB} MB each)</div>",
            unsafe_allow_html=True,
        )

        image_file = st.file_uploader(
            "Upload Image (JPG, JPEG, PNG)",
            type=["jpg", "jpeg", "png"],
            key="upload_image",
            help="Snap a clear photo of handwritten or printed math/science work.",
        )

        if image_file is not None:
            try:
                raw_bytes = image_file.getvalue()
                processed_image = process_image(raw_bytes, image_file.name)
                st.image(
                    processed_image.data,
                    caption=f"{processed_image.filename} ({processed_image.width}×{processed_image.height} px)",
                    use_container_width=True,
                )
            except FileProcessingError as exc:
                file_errors.append(str(exc))
                st.error(str(exc))

        st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

        pdf_file = st.file_uploader(
            "Upload PDF Document",
            type=["pdf"],
            key="upload_pdf",
            help="Text-based PDFs are read with PyPDF; scanned/handwritten PDFs are sent directly to Gemini.",
        )

        if pdf_file is not None:
            try:
                raw_bytes = pdf_file.getvalue()
                processed_pdf = process_pdf(raw_bytes, pdf_file.name)
                safe_name = html.escape(processed_pdf.filename)
                if processed_pdf.is_scanned_or_empty:
                    st.markdown(
                        f"""
                        <div class='bb-info-chip'>
                            <strong>{safe_name}</strong> · {processed_pdf.page_count} page(s)<br/>
                            <span style='color:#22D3EE;'>Scanned / handwritten PDF detected — will be sent directly to Gemini for visual reading.</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                else:
                    preview = processed_pdf.extracted_text[:350]
                    if len(processed_pdf.extracted_text) > 350:
                        preview += "..."
                    st.markdown(
                        f"""
                        <div class='bb-info-chip'>
                            <strong>{safe_name}</strong> · {processed_pdf.page_count} page(s) · Text extracted with PyPDF
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    with st.expander("Preview extracted PDF text"):
                        st.text(preview)
            except FileProcessingError as exc:
                file_errors.append(str(exc))
                st.error(str(exc))

        st.markdown(
            """
            <div class='bb-privacy-note'>
                🔒 <strong>Privacy:</strong> Uploaded images and PDFs are processed strictly in memory
                and are not permanently saved by BrainBytes.
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:0.75rem'></div>", unsafe_allow_html=True)
    btn_col1, btn_col2, btn_col3 = st.columns([1, 1.4, 1])
    with btn_col2:
        submitted = st.button(
            "🔍 Analyse My Answer",
            type="primary",
            use_container_width=True,
        )

    return {
        "submitted": submitted,
        "subject": subject,
        "question": question,
        "student_answer": student_answer,
        "processed_image": processed_image,
        "processed_pdf": processed_pdf,
        "file_errors": file_errors,
    }
