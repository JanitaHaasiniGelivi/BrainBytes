"""Personalized practice question generator and evaluator for BrainBytes.

Generates 3 targeted practice questions progressing from Easy -> Medium -> Hard,
keeps answers hidden until the student attempts them, and evaluates whether
the original misconception is still present.
"""

from __future__ import annotations

from typing import Any

from core.ai_engine import AIEngineError, BrainBytesAIEngine
from prompts.system_prompt import (
    SYSTEM_INSTRUCTION,
    build_practice_evaluation_prompt,
    build_practice_generation_prompt,
)
from utils.validators import extract_json_object

DIFFICULTY_ORDER = {"easy": 0, "medium": 1, "hard": 2}
VALID_RESOLUTION_STATES = ("yes", "partially", "no", "unclear")


def _clean_steps(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [line.strip() for line in value.splitlines() if line.strip()]
    return []


def parse_practice_questions_response(
    raw_response: str | dict[str, Any],
    default_concept: str = "",
) -> list[dict[str, Any]]:
    """Parse and sort generated practice questions (Easy -> Medium -> Hard)."""
    if isinstance(raw_response, str):
        data = extract_json_object(raw_response)
    elif isinstance(raw_response, dict):
        data = raw_response
    else:
        raise ValueError("Practice response must be a JSON string or dictionary.")

    raw_questions = data.get("questions")
    if not isinstance(raw_questions, list) or not raw_questions:
        raise ValueError("AI response did not include a non-empty 'questions' list.")

    normalized: list[dict[str, Any]] = []
    fallback_difficulties = ["Easy", "Medium", "Hard"]

    for index, item in enumerate(raw_questions, start=1):
        if not isinstance(item, dict):
            continue
        q_text = str(item.get("question", "")).strip()
        if not q_text:
            continue

        raw_diff = str(item.get("difficulty", "")).strip().title()
        if raw_diff.lower() not in DIFFICULTY_ORDER:
            raw_diff = fallback_difficulties[min(index - 1, 2)]

        normalized.append(
            {
                "id": index,
                "difficulty": raw_diff,
                "question": q_text,
                "hint": str(item.get("hint", "")).strip() or "Break the problem down one small step at a time.",
                "focus_concept": str(item.get("focus_concept", default_concept)).strip()
                or default_concept
                or "Core concept",
                "expected_answer": str(item.get("expected_answer", "")).strip() or "Not provided",
                "solution_steps": _clean_steps(item.get("solution_steps")),
            }
        )

    if not normalized:
        raise ValueError("No valid practice questions could be parsed from the AI response.")

    normalized.sort(key=lambda q: DIFFICULTY_ORDER.get(q["difficulty"].lower(), 99))
    for new_id, item in enumerate(normalized, start=1):
        item["id"] = new_id

    return normalized


def parse_practice_evaluation_response(
    raw_response: str | dict[str, Any],
    fallback_correct_answer: str = "",
) -> dict[str, Any]:
    """Parse and validate Gemini's evaluation of a student's practice attempt."""
    if isinstance(raw_response, str):
        data = extract_json_object(raw_response)
    elif isinstance(raw_response, dict):
        data = raw_response
    else:
        raise ValueError("Evaluation response must be a JSON string or dictionary.")

    raw_is_correct = data.get("is_correct")
    if isinstance(raw_is_correct, bool):
        is_correct: bool | None = raw_is_correct
    elif isinstance(raw_is_correct, str) and raw_is_correct.strip().lower() in ("true", "yes"):
        is_correct = True
    elif isinstance(raw_is_correct, str) and raw_is_correct.strip().lower() in ("false", "no"):
        is_correct = False
    else:
        is_correct = None

    resolved = str(data.get("misconception_resolved", "unclear")).strip().lower()
    if resolved not in VALID_RESOLUTION_STATES:
        resolved = "yes" if is_correct is True else ("no" if is_correct is False else "unclear")

    return {
        "is_correct": is_correct,
        "feedback": str(data.get("feedback", "")).strip() or "Thanks for giving this a try!",
        "mistake_explanation": str(data.get("mistake_explanation", "")).strip(),
        "misconception_resolved": resolved,
        "misconception_check_note": str(data.get("misconception_check_note", "")).strip(),
        "correct_answer": str(data.get("correct_answer", fallback_correct_answer)).strip()
        or fallback_correct_answer
        or "Not provided",
        "solution_steps": _clean_steps(data.get("solution_steps")),
        "next_tip": str(data.get("next_tip", "")).strip(),
    }


def generate_practice_questions(
    engine: BrainBytesAIEngine,
    subject: str,
    question: str,
    underlying_concept: str,
    what_went_wrong: str = "",
    num_questions: int = 3,
) -> list[dict[str, Any]]:
    """Generate 3 progressive practice questions targeting the student's misconception."""
    prompt = build_practice_generation_prompt(
        subject=subject,
        question=question,
        underlying_concept=underlying_concept,
        what_went_wrong=what_went_wrong,
        num_questions=num_questions,
    )

    raw_data = engine.generate_json(
        prompt=prompt,
        system_instruction=SYSTEM_INSTRUCTION,
        temperature=0.35,
    )

    try:
        return parse_practice_questions_response(
            raw_response=raw_data,
            default_concept=underlying_concept,
        )
    except ValueError as exc:
        raise AIEngineError(
            f"Could not generate valid practice questions: {exc}",
            error_type="invalid_response",
        ) from exc


def evaluate_practice_answer(
    engine: BrainBytesAIEngine,
    subject: str,
    practice_question: str,
    student_attempt: str,
    expected_answer: str,
    original_misconception: str,
) -> dict[str, Any]:
    """Evaluate a student's answer on a generated practice question."""
    prompt = build_practice_evaluation_prompt(
        subject=subject,
        practice_question=practice_question,
        student_attempt=student_attempt,
        expected_answer=expected_answer,
        original_misconception=original_misconception,
    )

    raw_data = engine.generate_json(
        prompt=prompt,
        system_instruction=SYSTEM_INSTRUCTION,
        temperature=0.15,
    )

    try:
        return parse_practice_evaluation_response(
            raw_response=raw_data,
            fallback_correct_answer=expected_answer,
        )
    except ValueError as exc:
        raise AIEngineError(
            f"Could not evaluate your practice attempt: {exc}",
            error_type="invalid_response",
        ) from exc
