from __future__ import annotations

from statistics import mean
from typing import Any


def clamp_difficulty(value: int) -> int:
    return max(1, min(5, int(value)))


def next_difficulty(current: int, recent_scores: list[float]) -> int:
    current = clamp_difficulty(current)
    if not recent_scores:
        return current
    avg = mean(recent_scores[-5:])
    if avg >= 85:
        return clamp_difficulty(current + 1)
    if avg <= 45:
        return clamp_difficulty(current - 1)
    return current


def should_mark_mistake(score: float) -> bool:
    return score < 60


def _subtopic_attempt_scores(
    subtopic_id: int,
    tasks: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
) -> list[float]:
    task_ids = {t["id"] for t in tasks if t.get("subtopic_id") == subtopic_id}
    return [float(a["score"]) for a in attempts if a.get("task_id") in task_ids]


def subtopic_progress(
    subtopics: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    result = []
    for sub in subtopics:
        scores = _subtopic_attempt_scores(sub["id"], tasks, attempts)
        if not scores:
            status = "not_started"
            progress = 0
            avg = None
        else:
            avg = round(mean(scores), 1)
            progress = min(100, int(avg))
            status = "complete" if avg >= 80 else "in_progress"
        result.append(
            {
                **sub,
                "status": status,
                "progress": progress,
                "avg_score": avg,
                "attempt_count": len(scores),
            }
        )
    return result


def weakest_subtopics(
    subtopics: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
    topics: list[dict[str, Any]],
    limit: int = 3,
) -> list[dict[str, Any]]:
    topic_by_id = {t["id"]: t for t in topics}
    enriched = subtopic_progress(subtopics, tasks, attempts)
    weak = [s for s in enriched if s["status"] != "complete"]
    weak.sort(key=lambda s: (s["avg_score"] is None, s.get("avg_score") or 0, s["name"]))
    out = []
    for s in weak[:limit]:
        topic = topic_by_id.get(s.get("topic_id"))
        out.append(
            {
                "subtopic_id": s["id"],
                "subtopic_name": s["name"],
                "topic_id": s.get("topic_id"),
                "topic_name": topic["name"] if topic else "",
                "avg_score": s.get("avg_score"),
                "status": s["status"],
            }
        )
    return out


def recommend_next_step(
    course_name: str,
    materials_count: int,
    attempts_count: int,
    mistakes_open: int,
    subtopics: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
    topics: list[dict[str, Any]],
) -> dict[str, Any]:
    if materials_count == 0:
        return {
            "action": "upload",
            "label": f"Upload Übungsblatt for {course_name}",
            "description": "Import your exam materials to personalize practice tasks.",
        }
    if attempts_count == 0:
        return {
            "action": "practice",
            "label": "Start your first practice session",
            "description": "Generate an Aufgabe based on your uploaded materials.",
        }
    if mistakes_open > 0:
        return {
            "action": "mistakes",
            "label": f"Review {mistakes_open} open mistake{'s' if mistakes_open != 1 else ''}",
            "description": "Fix weak areas before moving to harder topics.",
        }
    weak = weakest_subtopics(subtopics, tasks, attempts, topics, limit=1)
    if weak:
        w = weak[0]
        return {
            "action": "practice",
            "label": f"Practice {w['subtopic_name']}",
            "description": f"Weakest area in {w['topic_name'] or course_name}.",
            "topic_id": w.get("topic_id"),
            "subtopic_id": w.get("subtopic_id"),
        }
    return {
        "action": "practice",
        "label": "Generate exam-level Aufgabe",
        "description": "You're on track — try a harder question.",
    }


def course_progress_pct(
    subtopics: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
) -> int:
    if not subtopics:
        return 0
    enriched = subtopic_progress(subtopics, tasks, attempts)
    practiced = sum(1 for s in enriched if s["status"] != "not_started")
    return int(round(100 * practiced / len(enriched)))
