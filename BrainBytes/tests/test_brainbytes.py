"""Pytest test suite for BrainBytes.

Tests cover:
1. Input validation & empty answer submissions.
2. File validation & in-memory image/PDF error handling.
3. API key validation.
4. AI JSON response extraction & parsing.
5. Mistake analysis output structure (including the 2x + 5 = 15 sample case).
6. Practice question & evaluation parsing.

NOTE: These tests validate parsing, validation, and data-structure logic locally
using sample JSON payloads. They do NOT make live network calls to Gemini.
"""

from __future__ import annotations

import io
import json

import pytest
from PIL import Image

from core.explanation import parse_explanation_response
from core.mistake_detector import parse_mistake_analysis_response
from core.practice_generator import (
    parse_practice_evaluation_response,
    parse_practice_questions_response,
)
from utils.file_processor import FileProcessingError, process_image, process_pdf
from utils.validators import (
    MAX_FILE_SIZE_BYTES,
    REQUIRED_ANALYSIS_FIELDS,
    extract_json_object,
    is_valid_api_key,
    validate_practice_answer,
    validate_submission,
    validate_uploaded_file,
)


# ---------------------------------------------------------------------------
# 1. Input validation & empty answer submissions
# ---------------------------------------------------------------------------

def test_validate_submission_accepts_complete_text():
    is_valid, errors = validate_submission(
        subject="Mathematics",
        question="Solve 2x + 5 = 15.",
        student_answer="2x + 5 = 15\n2x = 10\nx = 10",
    )
    assert is_valid is True
    assert errors == []


def test_validate_submission_rejects_empty_question_and_answer():
    is_valid, errors = validate_submission(
        subject="Mathematics",
        question="   ",
        student_answer="",
    )
    assert is_valid is False
    assert len(errors) == 2


def test_validate_submission_rejects_empty_student_answer():
    is_valid, errors = validate_submission(
        subject="Physics",
        question="What is F = ma?",
        student_answer="   \n  ",
    )
    assert is_valid is False
    assert any("attempted answer" in err.lower() for err in errors)


def test_validate_submission_allows_file_only_upload():
    is_valid, errors = validate_submission(
        subject="Mathematics",
        question="",
        student_answer="",
        has_image=True,
    )
    assert is_valid is True
    assert errors == []


def test_validate_practice_answer_rejects_blank():
    ok, error = validate_practice_answer("   ")
    assert ok is False
    assert error is not None

    ok2, error2 = validate_practice_answer("x = 5")
    assert ok2 is True
    assert error2 is None


# ---------------------------------------------------------------------------
# 2. File validation & processing
# ---------------------------------------------------------------------------

def test_validate_uploaded_file_valid_types():
    assert validate_uploaded_file("work.png", 1024, expected_kind="image") == (True, None)
    assert validate_uploaded_file("notes.JPG", 2048, expected_kind="image") == (True, None)
    assert validate_uploaded_file("homework.pdf", 4096, expected_kind="pdf") == (True, None)


def test_validate_uploaded_file_rejects_unsupported_extension():
    ok, err = validate_uploaded_file("malware.exe", 512)
    assert ok is False
    assert "unsupported" in (err or "").lower()


def test_validate_uploaded_file_rejects_empty_and_oversized():
    ok_empty, err_empty = validate_uploaded_file("blank.png", 0, expected_kind="image")
    assert ok_empty is False
    assert "empty" in (err_empty or "").lower()

    ok_big, err_big = validate_uploaded_file(
        "huge.pdf",
        MAX_FILE_SIZE_BYTES + 1,
        expected_kind="pdf",
    )
    assert ok_big is False
    assert "too large" in (err_big or "").lower()


def test_process_image_in_memory_valid_png():
    buf = io.BytesIO()
    img = Image.new("RGB", (64, 48), color=(10, 25, 60))
    img.save(buf, format="PNG")

    processed = process_image(buf.getvalue(), "sample.png")
    assert processed.mime_type == "image/png"
    assert processed.width == 64
    assert processed.height == 48
    assert processed.size_bytes > 0


def test_process_image_and_pdf_reject_corrupt_bytes():
    with pytest.raises(FileProcessingError):
        process_image(b"not an image", "broken.png")

    with pytest.raises(FileProcessingError):
        process_pdf(b"not a pdf", "broken.pdf")


# ---------------------------------------------------------------------------
# 3. API key validation
# ---------------------------------------------------------------------------

def test_is_valid_api_key_checks_empty_and_placeholders():
    assert is_valid_api_key(None) is False
    assert is_valid_api_key("") is False
    assert is_valid_api_key("your_api_key_here") is False
    assert is_valid_api_key("abc") is False
    assert is_valid_api_key("TEST_VALID_FORMAT_KEY_123456") is True


# ---------------------------------------------------------------------------
# 4. AI response JSON extraction
# ---------------------------------------------------------------------------

def test_extract_json_object_handles_markdown_fences_and_prose():
    fenced = 'Here is the analysis:\n```json\n{"correct_answer": "x = 5"}\n```\nHope this helps!'
    result = extract_json_object(fenced)
    assert result == {"correct_answer": "x = 5"}


def test_extract_json_object_rejects_invalid_json():
    with pytest.raises(ValueError):
        extract_json_object("Sorry, I cannot help with that.")

    with pytest.raises(ValueError):
        extract_json_object("")


# ---------------------------------------------------------------------------
# 5. Mistake analysis structure & required sample case (2x + 5 = 15)
# ---------------------------------------------------------------------------

def test_sample_linear_equation_mistake_analysis_structure():
    """Required sample test case:
    Question: Solve 2x + 5 = 15.
    Student working:
        2x + 5 = 15
        2x = 10
        x = 10
    """
    sample_question = "Solve 2x + 5 = 15."
    sample_working = "2x + 5 = 15\n2x = 10\nx = 10"

    simulated_ai_json = json.dumps(
        {
            "original_question": sample_question,
            "student_answer": sample_working,
            "correct_answer": "x = 5",
            "is_correct": False,
            "is_complete": True,
            "clarification_needed": "",
            "mistake_type": "careless_error",
            "confidence_level": "high",
            "confidence_note": "",
            "working_steps": [
                {
                    "step": "2x + 5 = 15",
                    "status": "correct",
                    "feedback": "Equation copied correctly.",
                },
                {
                    "step": "2x = 10",
                    "status": "correct",
                    "feedback": "Great job subtracting 5 from both sides.",
                },
                {
                    "step": "x = 10",
                    "status": "incorrect",
                    "feedback": "Forgot to divide both sides by 2 to undo multiplication.",
                },
            ],
            "first_incorrect_step": "x = 10",
            "what_went_wrong": (
                "You correctly subtracted 5 from both sides to get 2x = 10, "
                "but forgot to divide 10 by 2 to isolate x."
            ),
            "underlying_concept": "Inverse operations when solving linear equations",
            "why_approach_does_not_work": (
                "2x means 2 multiplied by x. Dropping the 2 without dividing the other side "
                "breaks the balance of the equation (2 × 10 = 20, not 10)."
            ),
            "correct_step_by_step": [
                "Step 1: Start with 2x + 5 = 15.",
                "Step 2: Subtract 5 from both sides -> 2x = 10.",
                "Step 3: Divide both sides by 2 -> x = 5.",
                "Step 4: Check: 2(5) + 5 = 15. Correct!",
            ],
            "simple_explanation": (
                "An equation is like a balanced scale. Whatever you do to one side, "
                "do to the other. After subtracting 5, undo 'times 2' by doing 'divide by 2'."
            ),
            "helpful_example": "If 2 identical bags weigh 10 kg together, each bag weighs 10 ÷ 2 = 5 kg.",
        }
    )

    parsed = parse_mistake_analysis_response(
        raw_response=simulated_ai_json,
        fallback_question=sample_question,
        fallback_answer=sample_working,
        subject="Mathematics",
    )

    # Confirm all 11 required BrainBytes fields are present
    for field in REQUIRED_ANALYSIS_FIELDS:
        assert field in parsed, f"Missing required field: {field}"

    assert parsed["original_question"] == sample_question
    assert parsed["student_answer"] == sample_working
    assert parsed["correct_answer"] == "x = 5"
    assert parsed["is_correct"] is False
    assert parsed["first_incorrect_step"] == "x = 10"
    assert "divide" in parsed["what_went_wrong"].lower()
    assert "inverse operations" in parsed["underlying_concept"].lower()
    assert len(parsed["correct_step_by_step"]) >= 3
    assert parsed["working_steps"][2]["status"] == "incorrect"


def test_mistake_analysis_parser_rejects_missing_core_fields():
    with pytest.raises(ValueError):
        parse_mistake_analysis_response({"is_correct": False})


# ---------------------------------------------------------------------------
# 6. Explanation & practice parsing
# ---------------------------------------------------------------------------

def test_parse_explanation_response_valid():
    data = {
        "concept_title": "Balancing Equations",
        "one_line_summary": "Undo operations in reverse order on both sides.",
        "analogy": "Think of a seesaw staying level when both sides change equally.",
        "step_by_step_guide": ["Undo + or - first.", "Undo × or ÷ next."],
        "mini_example": "3x = 12 -> x = 12 ÷ 3 = 4.",
        "common_trap": "Forgetting to divide the right side by the coefficient.",
        "memory_tip": "Same to both sides keeps the balance!",
    }
    parsed = parse_explanation_response(data)
    assert parsed["concept_title"] == "Balancing Equations"
    assert len(parsed["step_by_step_guide"]) == 2


def test_parse_practice_questions_sorts_easy_medium_hard():
    raw = {
        "target_concept": "Inverse operations",
        "questions": [
            {"id": 1, "difficulty": "Hard", "question": "Solve 5x - 3 = 2x + 12", "expected_answer": "x = 5"},
            {"id": 2, "difficulty": "Easy", "question": "Solve 2x = 8", "expected_answer": "x = 4"},
            {"id": 3, "difficulty": "Medium", "question": "Solve 3x + 4 = 19", "expected_answer": "x = 5"},
        ],
    }
    questions = parse_practice_questions_response(raw, default_concept="Inverse operations")
    assert [q["difficulty"] for q in questions] == ["Easy", "Medium", "Hard"]
    assert [q["id"] for q in questions] == [1, 2, 3]


def test_parse_practice_evaluation_response_checks_misconception_resolution():
    eval_data = parse_practice_evaluation_response(
        {
            "is_correct": True,
            "feedback": "Great job dividing both sides by 3!",
            "mistake_explanation": "",
            "misconception_resolved": "yes",
            "misconception_check_note": "You applied the inverse operation correctly.",
            "correct_answer": "x = 5",
            "solution_steps": ["3x = 15", "x = 5"],
            "next_tip": "Try the Hard question next!",
        },
        fallback_correct_answer="x = 5",
    )
    assert eval_data["is_correct"] is True
    assert eval_data["misconception_resolved"] == "yes"
    assert eval_data["correct_answer"] == "x = 5"
