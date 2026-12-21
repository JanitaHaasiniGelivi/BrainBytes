"""Input, file, and AI-response validation helpers for BrainBytes.

All functions in this module are pure Python (no Streamlit imports), which
makes them simple to understand and easy to test with pytest.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

# Supported upload types and size limit
ALLOWED_IMAGE_EXTENSIONS: tuple[str, ...] = ("png", "jpg", "jpeg")
ALLOWED_PDF_EXTENSIONS: tuple[str, ...] = ("pdf",)
ALLOWED_EXTENSIONS: tuple[str, ...] = ALLOWED_IMAGE_EXTENSIONS + ALLOWED_PDF_EXTENSIONS
MAX_FILE_SIZE_MB: int = 5
MAX_FILE_SIZE_BYTES: int = MAX_FILE_SIZE_MB * 1024 * 1024

# Input length limits
MAX_TEXT_LENGTH: int = 8000

# Subject choices shown in the UI
SUPPORTED_SUBJECTS: list[str] = [
    "Mathematics",
    "Physics",
    "Chemistry",
    "Biology",
    "Computer Science",
    "Economics",
    "English / Grammar",
    "General / Other",
]

# Mistake categories used across AI parsing and dashboard charts
VALID_MISTAKE_TYPES: tuple[str, ...] = (
    "none",
    "calculation_error",
    "conceptual_misunderstanding",
    "careless_error",
    "incomplete_work",
)

# All 11 required fields from the BrainBytes specification
REQUIRED_ANALYSIS_FIELDS: tuple[str, ...] = (
    "original_question",
    "student_answer",
    "correct_answer",
    "is_correct",
    "first_incorrect_step",
    "what_went_wrong",
    "underlying_concept",
    "why_approach_does_not_work",
    "correct_step_by_step",
    "simple_explanation",
    "helpful_example",
)

PLACEHOLDER_KEY_MARKERS: tuple[str, ...] = (
    "your_api_key",
    "your-api-key",
    "replace_me",
    "enter_key",
    "placeholder",
    "<api_key>",
)


def is_valid_api_key(api_key: str | None) -> bool:
    """Return True if the provided API key looks usable (non-empty, non-placeholder)."""
    if not api_key or not isinstance(api_key, str):
        return False
    cleaned = api_key.strip()
    if len(cleaned) < 10:
        return False
    lowered = cleaned.lower()
    return not any(marker in lowered for marker in PLACEHOLDER_KEY_MARKERS)


def validate_submission(
    subject: str,
    question: str,
    student_answer: str,
    has_image: bool = False,
    has_pdf: bool = False,
) -> tuple[bool, list[str]]:
    """Validate a student's mistake-analysis submission.

    Returns:
        (is_valid, list_of_error_messages)
    """
    errors: list[str] = []
    clean_subject = (subject or "").strip()
    clean_question = (question or "").strip()
    clean_answer = (student_answer or "").strip()
    has_file = bool(has_image or has_pdf)

    if not clean_subject:
        errors.append("Please select a subject.")

    if not clean_question and not has_file:
        errors.append(
            "Please type your question or upload an image/PDF containing the question."
        )

    if not clean_answer and not has_file:
        errors.append(
            "Please enter your attempted answer or working (or upload an image/PDF of your work)."
        )

    if len(clean_question) > MAX_TEXT_LENGTH:
        errors.append(
            f"Your question is too long ({len(clean_question)} characters). "
            f"Please keep it under {MAX_TEXT_LENGTH} characters."
        )

    if len(clean_answer) > MAX_TEXT_LENGTH:
        errors.append(
            f"Your attempted answer is too long ({len(clean_answer)} characters). "
            f"Please keep it under {MAX_TEXT_LENGTH} characters."
        )

    return len(errors) == 0, errors


def validate_practice_answer(answer_text: str) -> tuple[bool, str | None]:
    """Validate a student's submitted answer inside the Practice Zone."""
    cleaned = (answer_text or "").strip()
    if not cleaned:
        return False, "Please type your answer before submitting."
    if len(cleaned) > MAX_TEXT_LENGTH:
        return (
            False,
            f"Your answer exceeds the {MAX_TEXT_LENGTH}-character limit. Please shorten it.",
        )
    return True, None


def validate_uploaded_file(
    filename: str,
    file_size_bytes: int,
    expected_kind: str | None = None,
) -> tuple[bool, str | None]:
    """Validate file extension, emptiness, and file size.

    Args:
        filename: Original name of the uploaded file.
        file_size_bytes: File length in bytes.
        expected_kind: Optional 'image' or 'pdf' to enforce upload slot type.

    Returns:
        (is_valid, error_message_or_None)
    """
    if not filename or not filename.strip():
        return False, "Uploaded file is missing a filename."

    ext = Path(filename).suffix.lower().lstrip(".")
    if not ext:
        return False, "Uploaded file must have a file extension (.jpg, .jpeg, .png, or .pdf)."

    if expected_kind == "image" and ext not in ALLOWED_IMAGE_EXTENSIONS:
        return (
            False,
            f"Unsupported image format '.{ext}'. Please upload a JPG, JPEG, or PNG image.",
        )
    if expected_kind == "pdf" and ext not in ALLOWED_PDF_EXTENSIONS:
        return (
            False,
            f"Unsupported document format '.{ext}'. Please upload a PDF file.",
        )
    if ext not in ALLOWED_EXTENSIONS:
        return (
            False,
            f"Unsupported file type '.{ext}'. Allowed formats: JPG, JPEG, PNG, PDF.",
        )

    if file_size_bytes <= 0:
        return False, "The uploaded file is empty. Please choose a valid file."

    if file_size_bytes > MAX_FILE_SIZE_BYTES:
        size_mb = file_size_bytes / (1024 * 1024)
        return (
            False,
            f"File is too large ({size_mb:.1f} MB). Maximum allowed size is {MAX_FILE_SIZE_MB} MB.",
        )

    return True, None


def extract_json_object(raw_text: str) -> dict[str, Any]:
    """Extract and parse a JSON object from an AI response string.

    Handles:
    - Clean JSON strings
    - JSON wrapped in Markdown code fences (```json ... ```)
    - Extra text accidentally placed before or after the JSON object
    """
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise ValueError("The AI returned an empty response.")

    cleaned = raw_text.strip()

    # Attempt 1: direct parse
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
        raise ValueError("Expected a JSON object from the AI, not a list or value.")
    except json.JSONDecodeError:
        pass

    # Attempt 2: extract content from markdown code fences
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, re.IGNORECASE)
    if fence_match:
        candidate = fence_match.group(1).strip()
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    # Attempt 3: extract from first '{' to last '}'
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = cleaned[start : end + 1]
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Could not parse the AI response as valid JSON: {exc}"
            ) from exc

    raise ValueError("The AI response did not contain a valid JSON object.")


def _to_clean_string_list(value: Any) -> list[str]:
    """Normalize a JSON field into a clean list of non-empty strings."""
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [line.strip() for line in value.splitlines() if line.strip()]
    return []


def _to_optional_bool(value: Any) -> bool | None:
    """Safely convert JSON boolean-like values while keeping None intact."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("true", "yes", "correct"):
            return True
        if lowered in ("false", "no", "incorrect"):
            return False
        if lowered in ("null", "none", "unclear", "incomplete", ""):
            return None
    return None


def validate_mistake_analysis(
    data: dict[str, Any],
    fallback_question: str = "",
    fallback_answer: str = "",
    subject: str = "General / Other",
) -> dict[str, Any]:
    """Validate and normalize a mistake-analysis dictionary.

    Ensures all 11 required BrainBytes fields are present with consistent types.
    Raises ValueError if the input is not a dict or lacks essential analysis text.
    """
    if not isinstance(data, dict):
        raise ValueError("Mistake analysis data must be a dictionary.")

    # Require at least core substantive fields so garbage dicts are caught
    core_keys = ("correct_answer", "what_went_wrong", "underlying_concept")
    missing_core = [k for k in core_keys if k not in data]
    if missing_core:
        raise ValueError(
            "AI analysis response is missing required field(s): "
            + ", ".join(missing_core)
        )

    is_correct = _to_optional_bool(data.get("is_correct"))
    is_complete = _to_optional_bool(data.get("is_complete"))
    if is_complete is None:
        is_complete = is_correct is not None

    mistake_type = str(data.get("mistake_type", "")).strip().lower()
    if mistake_type not in VALID_MISTAKE_TYPES:
        if is_correct is True:
            mistake_type = "none"
        elif is_correct is None:
            mistake_type = "incomplete_work"
        else:
            mistake_type = "conceptual_misunderstanding"

    confidence = str(data.get("confidence_level", "medium")).strip().lower()
    if confidence not in ("high", "medium", "low"):
        confidence = "medium"

    raw_steps = data.get("working_steps", [])
    normalized_steps: list[dict[str, str]] = []
    if isinstance(raw_steps, list):
        for entry in raw_steps:
            if isinstance(entry, dict):
                step_text = str(entry.get("step", "")).strip()
                if not step_text:
                    continue
                status = str(entry.get("status", "unclear")).strip().lower()
                if status not in ("correct", "incorrect", "unclear"):
                    status = "unclear"
                normalized_steps.append(
                    {
                        "step": step_text,
                        "status": status,
                        "feedback": str(entry.get("feedback", "")).strip(),
                    }
                )

    original_question = str(data.get("original_question", "")).strip() or fallback_question.strip()
    student_answer = str(data.get("student_answer", "")).strip() or fallback_answer.strip()
    correct_answer = str(data.get("correct_answer", "")).strip() or "Not provided"
    first_incorrect_step = str(data.get("first_incorrect_step", "")).strip()
    if not first_incorrect_step:
        if is_correct is True:
            first_incorrect_step = "None — all shown steps are correct."
        elif is_correct is None:
            first_incorrect_step = "Cannot determine yet — more working needed."
        else:
            first_incorrect_step = "Not explicitly isolated."

    return {
        "subject": subject.strip() if subject else "General / Other",
        "original_question": original_question or "(From uploaded file)",
        "student_answer": student_answer or "(From uploaded file)",
        "correct_answer": correct_answer,
        "is_correct": is_correct,
        "is_complete": is_complete,
        "clarification_needed": str(data.get("clarification_needed", "")).strip(),
        "mistake_type": mistake_type,
        "confidence_level": confidence,
        "confidence_note": str(data.get("confidence_note", "")).strip(),
        "working_steps": normalized_steps,
        "first_incorrect_step": first_incorrect_step,
        "what_went_wrong": str(data.get("what_went_wrong", "")).strip() or "No explanation provided.",
        "underlying_concept": str(data.get("underlying_concept", "")).strip() or "General concept",
        "why_approach_does_not_work": (
            str(data.get("why_approach_does_not_work", "")).strip()
            or "See the step-by-step solution for the valid reasoning."
        ),
        "correct_step_by_step": _to_clean_string_list(data.get("correct_step_by_step")),
        "simple_explanation": (
            str(data.get("simple_explanation", "")).strip()
            or "Review the step-by-step solution above carefully."
        ),
        "helpful_example": (
            str(data.get("helpful_example", "")).strip()
            or "Try a similar small example to verify the rule."
        ),
    }
