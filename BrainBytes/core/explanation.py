"""Beginner-friendly concept explanation engine for BrainBytes.

Turns any tricky concept or misconception into a simple, step-by-step
explanation with a real-world analogy and a tiny example.
"""

from __future__ import annotations

from typing import Any

from core.ai_engine import AIEngineError, BrainBytesAIEngine
from prompts.system_prompt import SYSTEM_INSTRUCTION, build_simple_explanation_prompt
from utils.validators import extract_json_object


def parse_explanation_response(raw_response: str | dict[str, Any]) -> dict[str, Any]:
    """Parse and validate a simpler-explanation response from Gemini."""
    if isinstance(raw_response, str):
        data = extract_json_object(raw_response)
    elif isinstance(raw_response, dict):
        data = raw_response
    else:
        raise ValueError("Explanation response must be a JSON string or dictionary.")

    steps_raw = data.get("step_by_step_guide", [])
    if isinstance(steps_raw, list):
        steps = [str(s).strip() for s in steps_raw if str(s).strip()]
    elif isinstance(steps_raw, str) and steps_raw.strip():
        steps = [line.strip() for line in steps_raw.splitlines() if line.strip()]
    else:
        steps = []

    one_line = str(data.get("one_line_summary", "")).strip()
    analogy = str(data.get("analogy", "")).strip()
    if not one_line and not analogy and not steps:
        raise ValueError("Explanation response did not contain usable explanation content.")

    return {
        "concept_title": str(data.get("concept_title", "Core Concept")).strip() or "Core Concept",
        "one_line_summary": one_line or "Let's break this idea down into simple steps.",
        "analogy": analogy or "Think of this like following a clear recipe one step at a time.",
        "step_by_step_guide": steps,
        "mini_example": str(data.get("mini_example", "")).strip(),
        "common_trap": str(data.get("common_trap", "")).strip(),
        "memory_tip": str(data.get("memory_tip", "")).strip(),
    }


def generate_simpler_explanation(
    engine: BrainBytesAIEngine,
    subject: str,
    question: str,
    concept: str,
    what_went_wrong: str = "",
    difficulty_level: str = "Beginner",
) -> dict[str, Any]:
    """Ask Gemini for an even simpler, analogy-driven explanation."""
    prompt = build_simple_explanation_prompt(
        subject=subject,
        question=question,
        concept=concept,
        what_went_wrong=what_went_wrong,
        difficulty_level=difficulty_level,
    )

    raw_data = engine.generate_json(
        prompt=prompt,
        system_instruction=SYSTEM_INSTRUCTION,
        temperature=0.35,
    )

    try:
        return parse_explanation_response(raw_data)
    except ValueError as exc:
        raise AIEngineError(
            f"Could not read the explanation returned by Gemini: {exc}",
            error_type="invalid_response",
        ) from exc
