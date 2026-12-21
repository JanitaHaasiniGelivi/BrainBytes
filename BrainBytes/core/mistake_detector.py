"""Core mistake detection engine for BrainBytes.

Takes a student's question, attempted working, and optional image/PDF upload,
sends it to Gemini via `BrainBytesAIEngine`, and returns a validated,
structured diagnosis of the first incorrect step and underlying misconception.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from core.ai_engine import AIEngineError, BrainBytesAIEngine
from prompts.system_prompt import SYSTEM_INSTRUCTION, build_mistake_analysis_prompt
from utils.file_processor import ProcessedImage, ProcessedPDF
from utils.validators import extract_json_object, validate_mistake_analysis


def parse_mistake_analysis_response(
    raw_response: str | dict[str, Any],
    fallback_question: str = "",
    fallback_answer: str = "",
    subject: str = "General / Other",
) -> dict[str, Any]:
    """Parse and validate a raw Gemini mistake-analysis response.

    Accepts either a JSON string or an already-parsed dictionary so this
    function can be reused cleanly in unit tests and live app calls.
    """
    if isinstance(raw_response, str):
        parsed = extract_json_object(raw_response)
    elif isinstance(raw_response, dict):
        parsed = raw_response
    else:
        raise ValueError("AI response must be a JSON string or dictionary.")

    return validate_mistake_analysis(
        data=parsed,
        fallback_question=fallback_question,
        fallback_answer=fallback_answer,
        subject=subject,
    )


def analyse_mistake(
    engine: BrainBytesAIEngine,
    subject: str,
    question: str,
    student_answer: str,
    processed_image: ProcessedImage | None = None,
    processed_pdf: ProcessedPDF | None = None,
) -> dict[str, Any]:
    """Run full AI mistake detection on a student's submission.

    Handles:
    - Typed question + working
    - JPG/PNG images via Gemini vision input
    - Text-based PDFs via PyPDF extracted text
    - Scanned/handwritten PDFs via raw PDF bytes sent to Gemini
    """
    pdf_text: str | None = None
    pdf_bytes: bytes | None = None
    has_scanned_pdf = False

    if processed_pdf is not None:
        if processed_pdf.is_scanned_or_empty:
            pdf_bytes = processed_pdf.data
            has_scanned_pdf = True
        else:
            pdf_text = processed_pdf.extracted_text

    prompt = build_mistake_analysis_prompt(
        subject=subject,
        question=question,
        student_answer=student_answer,
        pdf_extracted_text=pdf_text,
        has_image=processed_image is not None,
        has_scanned_pdf=has_scanned_pdf,
    )

    raw_data = engine.generate_json(
        prompt=prompt,
        system_instruction=SYSTEM_INSTRUCTION,
        image_bytes=processed_image.data if processed_image else None,
        image_mime_type=processed_image.mime_type if processed_image else None,
        pdf_bytes=pdf_bytes,
        pdf_mime_type=processed_pdf.mime_type if processed_pdf else "application/pdf",
        temperature=0.15,
    )

    try:
        analysis = parse_mistake_analysis_response(
            raw_response=raw_data,
            fallback_question=question,
            fallback_answer=student_answer,
            subject=subject,
        )
    except ValueError as exc:
        raise AIEngineError(
            f"The AI analysis was incomplete or malformed: {exc}",
            error_type="invalid_response",
        ) from exc

    analysis["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    analysis["model_used"] = engine.model
    return analysis
