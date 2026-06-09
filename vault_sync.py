from __future__ import annotations

import db
import debug_log
import vault_reader


def _friendly_title(unit_name: str, materials: list[dict]) -> str:
    for m in materials:
        if m.get("unit") == unit_name:
            return str(m.get("file_name") or unit_name)
    return unit_name.replace("_", " ")


def sync_course_topics(course_id: int, course_name: str) -> int:
    materials = vault_reader.list_vault_materials(course_name)
    if not materials:
        return 0

    existing = db.list_topics(course_id=course_id)
    by_name = {t["name"]: t for t in existing}
    created = 0

    for m in materials:
        title = str(m.get("file_name") or m.get("unit") or "Lecture").strip()
        unit_key = str(m.get("unit") or "")
        if title in by_name:
            topic = by_name[title]
        else:
            topic = db.create_topic(course_id, title)
            by_name[title] = topic
            created += 1

        subs = db.list_subtopics(topic_id=topic["id"])
        sub_names = {s["name"] for s in subs}
        if "Übungen" not in sub_names:
            db.create_subtopic(topic["id"], "Übungen", keywords=[unit_key, "exercise", "übung"])
        if "Lecture" not in sub_names:
            db.create_subtopic(topic["id"], "Lecture", keywords=[unit_key, "lecture", "notes"])

    if created:
        debug_log.debug_log(
            "vault_sync.py:sync_course_topics",
            "topics_synced",
            {"course_id": course_id, "course": course_name, "created": created, "units": len(materials)},
            "E",
        )
    return created


def sync_all_courses() -> None:
    for course in db.fetch_all_courses():
        sync_course_topics(int(course["id"]), str(course["name"]))


def lecture_topics(course_id: int, course_name: str) -> list[dict]:
    sync_course_topics(course_id, course_name)
    materials = vault_reader.list_vault_materials(course_name)
    if not materials:
        return db.list_topics(course_id=course_id)

    vault_titles = {str(m.get("file_name") or "") for m in materials}
    topics = db.list_topics(course_id=course_id)
    lecture = [t for t in topics if t["name"] in vault_titles]
    return lecture if lecture else topics
