from __future__ import annotations

import json
import math
import re
from typing import Any

import db
import debug_log
import vault_reader
from llm import complete_json, complete_text, llm_enabled
from prompts import TASK_GENERATION_PROMPT, TASK_GRADING_PROMPT

CONTEXT_LIMIT = 10000


def material_context(
    course_id: int,
    topic: str = "",
    subtopic: str = "",
    limit: int = CONTEXT_LIMIT,
) -> str:
    chunks: list[str] = []
    for m in db.list_materials(course_id=course_id):
        text = (m.get("extracted_text") or m.get("text_excerpt") or "").strip()
        if not text:
            continue
        label = m.get("file_name") or "material"
        kind = m.get("file_type") or "file"
        chunks.append(f"[Uploaded: {label} ({kind})]\n{text[:1500]}")

    course = db.get_course(course_id)
    if course:
        vault_text = vault_reader.vault_context_for_topic(
            course["name"], topic=topic, subtopic=subtopic, limit=limit
        )
        if not vault_text.strip():
            vault_text = vault_reader.vault_context(course["name"], limit=limit)
        if vault_text.strip():
            chunks.append(f"[Course Dashboard — {topic or 'all lectures'}]\n{vault_text}")

    combined = "\n\n".join(chunks)
    return combined[:limit]


def _parse_json_loose(text: str) -> dict[str, Any]:
    text = text.strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                return {}
    return {}


def _fallback_task(course: str, topic: str, subtopic: str, difficulty: int, context: str = "") -> dict[str, str]:
    material_block = ""
    if context.strip():
        excerpt = context.strip()[:2000]
        material_block = (
            "\n\nUse concepts from these uploaded materials (match their style and topics):\n"
            f"{excerpt}"
        )
    if course.lower() == "python":
        prompt = (
            f"Write a Python function for {subtopic or topic} (difficulty {difficulty}/5). "
            f"Include docstring and one edge case.{material_block}"
        )
        expected = "A correct Python function with clear handling of edge cases."
    else:
        prompt = (
            f"Löse eine Mathe-Aufgabe zu {subtopic or topic} (Schwierigkeit {difficulty}/5). "
            f"Zeige den Rechenweg.{material_block}"
        )
        expected = "Correct setup, intermediate steps, and final result with brief justification."
    rubric = "Accuracy 60%, reasoning 25%, clarity 15%."
    return {"prompt": prompt, "expected_answer": expected, "rubric": rubric}


def generate_task(
    course: str,
    topic: str,
    subtopic: str,
    difficulty: int,
    course_id: int | None = None,
) -> dict[str, str]:
    context = material_context(course_id, topic=topic, subtopic=subtopic) if course_id else ""
    mat_count = len(db.list_materials(course_id=course_id)) if course_id else 0
    vault_stats = vault_reader.vault_stats(course) if course_id else {}
    llm_on = llm_enabled()
    # #region agent log
    debug_log.debug_log(
        "practice_engine.py:generate_task",
        "entry",
        {
            "course": course,
            "course_id": course_id,
            "topic": topic,
            "subtopic": subtopic,
            "uploaded_count": mat_count,
            "vault_units": vault_stats.get("unit_count", 0),
            "vault_chars": vault_stats.get("context_chars", 0),
            "context_len": len(context),
            "llm_enabled": llm_on,
        },
        "A",
    )
    # #endregion
    if not llm_on:
        # #region agent log
        debug_log.debug_log(
            "practice_engine.py:generate_task",
            "fallback_no_llm",
            {"course_id": course_id, "context_len": len(context)},
            "A",
        )
        # #endregion
        return _fallback_task(course, topic, subtopic, difficulty, context)

    materials_block = context if context else "(No extracted material text yet — use standard exam style.)"
    prompt = TASK_GENERATION_PROMPT.format(
        course=course,
        topic=topic,
        subtopic=subtopic or topic,
        difficulty=difficulty,
        materials=materials_block,
    )
    data = complete_json(prompt)
    fallback_text = ""
    if not data:
        fallback_text = complete_text(prompt)
        data = _parse_json_loose(fallback_text)
    if data.get("prompt"):
        prompt_text = str(data["prompt"]).strip()
        # #region agent log
        debug_log.debug_log(
            "practice_engine.py:generate_task",
            "llm_json_ok",
            {
                "course_id": course_id,
                "materials_block_len": len(materials_block),
                "prompt_len": len(prompt_text),
                "prompt_preview": prompt_text[:200],
            },
            "C",
        )
        # #endregion
        return {
            "prompt": prompt_text,
            "expected_answer": str(data.get("model_answer") or data.get("expected_answer") or "").strip()
            or "See feedback after submission.",
            "rubric": str(data.get("rubric") or "Correctness, method, and clarity."),
        }
    if fallback_text.strip():
        return {
            "prompt": fallback_text.strip(),
            "expected_answer": "See feedback after submission.",
            "rubric": "Correctness, method, and clarity.",
        }
    # #region agent log
    debug_log.debug_log(
        "practice_engine.py:generate_task",
        "fallback_after_llm_fail",
        {"course_id": course_id, "context_len": len(context)},
        "C",
    )
    # #endregion
    return _fallback_task(course, topic, subtopic, difficulty, context)


def grade_answer(task_prompt: str, expected_answer: str, user_answer: str) -> dict[str, Any]:
    if llm_enabled():
        prompt = TASK_GRADING_PROMPT.format(
            task=task_prompt, expected=expected_answer, answer=user_answer
        )
        data = complete_json(prompt)
        if not data:
            feedback_text = complete_text(prompt)
            data = _parse_json_loose(feedback_text)
        if data:
            score_raw = data.get("score", 0)
            try:
                score = float(score_raw)
            except (TypeError, ValueError):
                score = _heuristic_score(user_answer, expected_answer)
            score = float(max(0.0, min(100.0, score)))
            feedback = str(data.get("feedback") or "").strip() or "Graded."
            return {"score": score, "feedback": feedback}
    score = _heuristic_score(user_answer, expected_answer)
    status = "Strong answer." if score >= 80 else "Needs improvement."
    feedback = f"{status} Compare your reasoning against expected concepts."
    return {"score": score, "feedback": feedback}


def _heuristic_score(answer: str, expected: str) -> float:
    if not answer.strip():
        return 0.0
    answer_tokens = {t.lower() for t in answer.split() if len(t) > 2}
    expected_tokens = {t.lower() for t in expected.split() if len(t) > 2}
    if not expected_tokens:
        return min(100.0, 45.0 + len(answer_tokens) * 2.0)
    overlap = len(answer_tokens.intersection(expected_tokens)) / max(1, len(expected_tokens))
    coverage = min(1.0, len(answer_tokens) / max(8, len(expected_tokens)))
    raw = 100 * (0.7 * overlap + 0.3 * coverage)
    return float(max(0.0, min(100.0, math.floor(raw))))
