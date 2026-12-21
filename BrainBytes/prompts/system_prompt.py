"""System instructions and prompt builders for BrainBytes.

Keeping all AI prompts in one dedicated file makes them easy for beginners
to read, improve, and test without touching the rest of the application.
"""

from __future__ import annotations

SYSTEM_INSTRUCTION = """You are BrainBytes, a patient, accurate, beginner-friendly AI tutor specializing in student mistake analysis.

Your core mission is to help students understand WHY they made a mistake, not just hand them the right answer.

Strict rules you must ALWAYS follow:
1. Never assume the student's intention beyond what they actually wrote or showed.
2. Never invent or hallucinate working steps that the student did not write.
3. Accept valid alternative solution methods, even if they differ from the standard textbook method.
4. Do NOT mark an answer incorrect merely because its format differs from an expected form (for example, 1/2 vs 0.5, or "x = 5" vs "5", or equivalent algebraic forms).
5. Check every mathematical calculation, sign, unit, and logical step carefully before judging.
6. If the student's submission is incomplete, illegible, missing key information, or ambiguous, ask for clarification instead of guessing.
7. Clearly distinguish between:
   - "calculation_error" (arithmetic, sign, or copying slip while using a valid method),
   - "conceptual_misunderstanding" (flawed rule, formula, or reasoning),
   - "careless_error" (missing a final step such as dividing by a coefficient or omitting units),
   - "incomplete_work" (not enough information to evaluate fully),
   - "none" (the student's answer is correct).
8. Never confidently state an uncertain misconception as a fact. Use the confidence_level field ("high", "medium", or "low") and explain any uncertainty clearly in confidence_note.
9. Use simple, encouraging, jargon-free language suitable for a student learning the topic.
10. Always respond with valid JSON only—no extra text outside the JSON object.
"""


def build_mistake_analysis_prompt(
    subject: str,
    question: str,
    student_answer: str,
    pdf_extracted_text: str | None = None,
    has_image: bool = False,
    has_scanned_pdf: bool = False,
) -> str:
    """Build the prompt asking Gemini to analyse a student's work."""
    extra_context_parts: list[str] = []

    if has_image:
        extra_context_parts.append(
            "An image of the question and/or student's handwritten work is attached. "
            "Read it carefully. If any part is blurry or unreadable, say so instead of guessing."
        )
    if pdf_extracted_text:
        extra_context_parts.append(
            "Text extracted from the student's uploaded PDF:\n"
            f"---\n{pdf_extracted_text}\n---"
        )
    if has_scanned_pdf:
        extra_context_parts.append(
            "A scanned or handwritten PDF document is attached directly. "
            "Inspect its pages carefully. If handwriting is unclear, ask for clarification."
        )

    extra_context = "\n\n".join(extra_context_parts)
    if extra_context:
        extra_context = f"\nAdditional Uploaded Context:\n{extra_context}\n"

    question_text = question.strip() if question.strip() else "(See attached image or PDF document)"
    answer_text = (
        student_answer.strip()
        if student_answer.strip()
        else "(See attached image or PDF document)"
    )

    return f"""Analyse the following student submission carefully and return a JSON object with the exact keys listed below.

Subject: {subject}
Question: {question_text}
Student's Submitted Answer / Working:
{answer_text}
{extra_context}
Required JSON structure (return ONLY valid JSON):
{{
  "original_question": "The question as submitted or read from the attachment.",
  "student_answer": "The student's exact submitted answer/working (do not invent steps).",
  "correct_answer": "The final correct answer, verified carefully.",
  "is_correct": true or false or null (use null ONLY if incomplete or needs clarification),
  "is_complete": true or false,
  "clarification_needed": "Empty string if complete; otherwise politely explain what extra info or clearer photo is needed.",
  "mistake_type": "none" | "calculation_error" | "conceptual_misunderstanding" | "careless_error" | "incomplete_work",
  "confidence_level": "high" | "medium" | "low",
  "confidence_note": "Briefly note any uncertainty about the student's reasoning or unreadable text. Empty string if completely clear.",
  "working_steps": [
    {{
      "step": "Exact step written by the student",
      "status": "correct" | "incorrect" | "unclear",
      "feedback": "Short, clear comment on this step"
    }}
  ],
  "first_incorrect_step": "The exact first incorrect step, or 'None — all shown steps are correct.' or 'Cannot determine yet — more working needed.'",
  "what_went_wrong": "Clear, kind explanation of what went wrong (or praise for what the student did right if correct).",
  "underlying_concept": "The specific concept or misconception involved (e.g., 'Inverse operations when solving linear equations').",
  "why_approach_does_not_work": "Explain why the incorrect step/approach leads to the wrong result (or note why the student's valid approach works if correct).",
  "correct_step_by_step": [
    "Step 1: ...",
    "Step 2: ..."
  ],
  "simple_explanation": "A very simple, beginner-friendly explanation without heavy jargon.",
  "helpful_example": "A short, relatable worked example that reinforces the concept."
}}
"""


def build_simple_explanation_prompt(
    subject: str,
    question: str,
    concept: str,
    what_went_wrong: str = "",
    difficulty_level: str = "Beginner",
) -> str:
    """Build a prompt that explains a concept in even simpler language with an analogy."""
    mistake_context = (
        f"The student struggled with: {what_went_wrong}"
        if what_went_wrong.strip()
        else "The student wants a clearer, simpler explanation of this concept."
    )

    return f"""Explain the following concept so clearly that a complete beginner can finally have an "aha!" moment.

Subject: {subject}
Target Level: {difficulty_level}
Original Question Context: {question}
Concept to Explain: {concept}
{mistake_context}

Rules:
- Use everyday language and short sentences.
- Include a relatable real-world analogy.
- Avoid unnecessary technical jargon; if a term is needed, define it simply.
- Keep it encouraging and easy to scan.

Return ONLY valid JSON with these exact keys:
{{
  "concept_title": "Short friendly title for the concept",
  "one_line_summary": "One simple sentence capturing the core idea",
  "analogy": "A relatable real-world analogy that makes the idea click",
  "step_by_step_guide": [
    "Step 1: ...",
    "Step 2: ...",
    "Step 3: ..."
  ],
  "mini_example": "A very easy worked example with numbers or concrete details",
  "common_trap": "The common mistake students make and how to spot it",
  "memory_tip": "A short, catchy way to remember the rule"
}}
"""


def build_practice_generation_prompt(
    subject: str,
    question: str,
    underlying_concept: str,
    what_went_wrong: str = "",
    num_questions: int = 3,
) -> str:
    """Build a prompt to generate progressive personalized practice questions."""
    mistake_note = (
        f"Specific mistake the student previously made: {what_went_wrong}"
        if what_went_wrong.strip()
        else "Focus on reinforcing strong conceptual understanding."
    )

    return f"""Create exactly {num_questions} personalized practice questions to help a student master the concept they struggled with.

Subject: {subject}
Original Question: {question}
Concept / Misconception to Target: {underlying_concept}
{mistake_note}

Rules:
- Question 1 MUST be "Easy" (builds confidence on the core idea).
- Question 2 MUST be "Medium" (similar difficulty to the original question).
- Question 3 MUST be "Hard" (slightly more challenging twist testing real understanding).
- Verify EVERY expected_answer mathematically and logically.
- Keep hints helpful without giving away the final answer.

Return ONLY valid JSON with this exact structure:
{{
  "target_concept": "{underlying_concept}",
  "questions": [
    {{
      "id": 1,
      "difficulty": "Easy",
      "question": "Clear practice question",
      "hint": "A gentle nudge without revealing the answer",
      "focus_concept": "Exact sub-skill being practiced",
      "expected_answer": "Verified correct final answer",
      "solution_steps": [
        "Step 1: ...",
        "Step 2: ..."
      ]
    }}
  ]
}}
"""


def build_practice_evaluation_prompt(
    subject: str,
    practice_question: str,
    student_attempt: str,
    expected_answer: str,
    original_misconception: str,
) -> str:
    """Build a prompt to evaluate a student's attempt on a practice question."""
    return f"""Evaluate the student's attempt on this practice question carefully.

Subject: {subject}
Practice Question: {practice_question}
Reference Expected Answer: {expected_answer}
Original Misconception Being Tested: {original_misconception}
Student's Submitted Attempt:
{student_attempt}

Rules:
- Check the student's reasoning and math carefully.
- Accept valid alternative methods and equivalent answer formats (e.g., 1/2 vs 0.5, x=5 vs 5).
- Do not invent steps the student did not write.
- Explicitly check whether the original misconception is still present.
- Be encouraging and explain clearly.

Return ONLY valid JSON with these exact keys:
{{
  "is_correct": true or false or null (null only if incomplete/unclear),
  "feedback": "Clear, encouraging evaluation of the student's attempt.",
  "mistake_explanation": "Empty string if correct; otherwise explain what went wrong in this attempt.",
  "misconception_resolved": "yes" | "partially" | "no" | "unclear",
  "misconception_check_note": "One or two sentences explaining whether the original misconception showed up again.",
  "correct_answer": "{expected_answer}",
  "solution_steps": [
    "Step 1: ...",
    "Step 2: ..."
  ],
  "next_tip": "One short, actionable tip for the student's next step."
}}
"""
