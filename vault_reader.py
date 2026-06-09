from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import db
import debug_log
import text_extractor

DEFAULT_VAULT = Path.home() / "Documents" / "CourseDashboard"
VAULT_COURSE_MAP = {
    "mathe": "Mathe",
    "python": "GPT",
}
EXTRACTED_GLOBS = ("extracted.txt", "exercise_extracted.txt", "exercise_*_extracted.txt")


def vault_root() -> Path:
    custom = db.get_setting("course_dashboard_vault", "").strip()
    if custom:
        return Path(custom).expanduser()
    return DEFAULT_VAULT


def vault_folder_for_course(course_name: str) -> str | None:
    return VAULT_COURSE_MAP.get(course_name.strip().lower())


def _read_text_file(path: Path, max_chars: int) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")[:max_chars].strip()
    except OSError:
        return ""


def _load_json(path: Path) -> dict[str, Any] | list[Any] | None:
    try:
        raw = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
        return raw if isinstance(raw, (dict, list)) else None
    except (OSError, json.JSONDecodeError):
        return None


def _extract_lecture_notes(path: Path, per_note_limit: int = 900) -> str:
    raw = _load_json(path)
    if not isinstance(raw, dict):
        return ""
    notes = raw.get("notes") or []
    if not isinstance(notes, list):
        return ""
    parts: list[str] = []
    for note in notes[:15]:
        if not isinstance(note, dict):
            continue
        title = str(note.get("title") or note.get("topicTitle") or "Lecture note").strip()
        body = (
            note.get("refinedNote")
            or note.get("highlightedText")
            or note.get("note")
            or note.get("preview")
            or ""
        )
        if isinstance(body, str) and body.strip():
            parts.append(f"### {title}\n{body.strip()[:per_note_limit]}")
    return "\n\n".join(parts)


def _walk_subtopics(topics: list[Any], per_section: int, parts: list[str]) -> None:
    for topic in topics:
        if not isinstance(topic, dict):
            continue
        topic_title = str(topic.get("title") or "").strip()
        if topic_title:
            parts.append(f"## {topic_title}")
        for sub in topic.get("subtopics") or []:
            if not isinstance(sub, dict):
                continue
            sub_title = str(sub.get("title") or "").strip()
            body = sub.get("deepMarkdown") or sub.get("summary") or ""
            if isinstance(body, str) and body.strip():
                parts.append(f"### {sub_title}\n{body.strip()[:per_section]}")


def _extract_lecture_json(path: Path, per_section: int = 700) -> str:
    raw = _load_json(path)
    if not isinstance(raw, dict):
        return ""
    parts: list[str] = []
    for key in ("title", "lectureSummary", "summary"):
        val = raw.get(key)
        if isinstance(val, str) and val.strip():
            parts.append(val.strip())
    _walk_subtopics(raw.get("topics") or [], per_section, parts)
    for sheet in raw.get("exercises") or []:
        if not isinstance(sheet, dict):
            continue
        title = str(sheet.get("title") or sheet.get("name") or "Exercise sheet").strip()
        body = sheet.get("extractedText") or sheet.get("text") or sheet.get("summary") or ""
        if isinstance(body, str) and body.strip():
            parts.append(f"## Exercise: {title}\n{body.strip()[:per_section]}")
    return "\n\n".join(parts)


def _extract_study_unit(path: Path, per_section: int = 700) -> str:
    raw = _load_json(path)
    if not isinstance(raw, dict):
        return ""
    parts: list[str] = []
    for key in ("title", "lectureSummary", "summary"):
        val = raw.get(key)
        if isinstance(val, str) and val.strip():
            parts.append(val.strip())
    _walk_subtopics(raw.get("topics") or [], per_section, parts)
    return "\n\n".join(parts)


def _has_extracted_for_pdf(unit_dir: Path, pdf: Path) -> bool:
    stem = pdf.stem
    for pattern in EXTRACTED_GLOBS:
        for hit in unit_dir.glob(pattern):
            if stem in hit.name or hit.name in ("extracted.txt", "exercise_extracted.txt"):
                return True
    return False


def _extract_pdfs(unit_dir: Path, per_file_limit: int) -> list[tuple[str, str]]:
    chunks: list[tuple[str, str]] = []
    for pdf in sorted(unit_dir.glob("*.pdf")):
        if _has_extracted_for_pdf(unit_dir, pdf):
            continue
        try:
            text = text_extractor.extract_text(pdf)
        except Exception:
            text = ""
        if text.strip():
            chunks.append((pdf.name, text[:per_file_limit]))
    return chunks


def _collect_unit_chunks(unit_dir: Path, per_file_limit: int = 1500) -> list[dict[str, str]]:
    label = unit_dir.name.replace("_", " ")
    chunks: list[dict[str, str]] = []

    for pattern in EXTRACTED_GLOBS:
        for path in sorted(unit_dir.glob(pattern)):
            text = _read_text_file(path, per_file_limit)
            if text:
                kind = "exercise" if "exercise" in path.name else "lecture"
                chunks.append({
                    "label": f"{label} — {path.name}",
                    "kind": kind,
                    "text": text,
                })

    for pdf_name, text in _extract_pdfs(unit_dir, per_file_limit):
        kind = "exercise" if "exercise" in pdf_name.lower() or "blatt" in pdf_name.lower() else "lecture"
        chunks.append({"label": f"{label} — {pdf_name}", "kind": kind, "text": text})

    notes_path = unit_dir / "lecture_notes.json"
    if notes_path.exists():
        text = _extract_lecture_notes(notes_path, per_note_limit=900)
        if text:
            chunks.append({"label": f"{label} — lecture notes", "kind": "notes", "text": text})

    lecture_path = unit_dir / "lecture.json"
    if lecture_path.exists():
        text = _extract_lecture_json(lecture_path, per_section=700)
        if text:
            chunks.append({"label": f"{label} — lecture", "kind": "lecture", "text": text})

    unit_path = unit_dir / "study_unit.json"
    if unit_path.exists():
        text = _extract_study_unit(unit_path, per_section=700)
        if text:
            chunks.append({"label": f"{label} — study unit", "kind": "lecture", "text": text})

    return chunks


def _course_dir(course_name: str) -> Path | None:
    folder = vault_folder_for_course(course_name)
    if not folder:
        return None
    course_dir = vault_root() / folder
    return course_dir if course_dir.is_dir() else None


def list_vault_materials(course_name: str) -> list[dict[str, Any]]:
    course_dir = _course_dir(course_name)
    if not course_dir:
        return []

    materials: list[dict[str, Any]] = []
    for unit_dir in sorted(course_dir.iterdir()):
        if not unit_dir.is_dir() or unit_dir.name.startswith("."):
            continue
        if unit_dir.name.endswith(".json"):
            continue

        unit_chunks = _collect_unit_chunks(unit_dir)
        if not unit_chunks:
            continue

        combined = "\n\n".join(c["text"] for c in unit_chunks)
        kinds = sorted({c["kind"] for c in unit_chunks})
        materials.append({
            "id": f"vault:{course_name}:{unit_dir.name}",
            "source": "course_dashboard",
            "file_name": unit_dir.name.replace("_", " "),
            "file_type": kinds[0] if len(kinds) == 1 else "mixed",
            "unit": unit_dir.name,
            "kinds": kinds,
            "chunk_count": len(unit_chunks),
            "size_bytes": len(combined.encode("utf-8")),
            "extracted_text": combined,
            "text_excerpt": combined[:1200],
            "created_at": "",
            "stored_path": str(unit_dir),
        })
    return materials


def list_vault_sources(course_name: str) -> list[dict[str, Any]]:
    return [
        {"unit": m["unit"], "path": m["stored_path"], "chars": len(m.get("extracted_text") or "")}
        for m in list_vault_materials(course_name)
    ]


def _topic_matches_unit(topic: str, subtopic: str, unit_label: str, unit_key: str) -> bool:
    if not topic and not subtopic:
        return True
    hay = f"{unit_label} {unit_key}".lower()
    needles = [w.lower() for w in f"{topic} {subtopic}".split() if len(w) > 2]
    if not needles:
        return True
    return any(n in hay for n in needles)


def vault_context_for_topic(
    course_name: str,
    topic: str = "",
    subtopic: str = "",
    limit: int = 10000,
    per_file_limit: int = 2000,
) -> str:
    course_dir = _course_dir(course_name)
    if not course_dir:
        return ""

    materials = list_vault_materials(course_name)
    matched_units = {
        m["unit"]
        for m in materials
        if _topic_matches_unit(topic, subtopic, str(m.get("file_name") or ""), str(m.get("unit") or ""))
    }
    if topic.strip() and not matched_units:
        matched_units = {m["unit"] for m in materials}

    priority = {"exercise": 0, "notes": 1, "lecture": 2, "mixed": 3}
    all_chunks: list[tuple[int, str]] = []

    for unit_dir in sorted(course_dir.iterdir()):
        if not unit_dir.is_dir() or unit_dir.name not in matched_units:
            continue
        for chunk in _collect_unit_chunks(unit_dir, per_file_limit):
            order = priority.get(chunk["kind"], 3)
            all_chunks.append((order, f"[{chunk['label']}]\n{chunk['text']}"))

    all_chunks.sort(key=lambda item: item[0])
    result = "\n\n".join(text for _, text in all_chunks)[:limit]
    debug_log.debug_log(
        "vault_reader.py:vault_context_for_topic",
        "topic_context",
        {
            "course": course_name,
            "topic": topic,
            "subtopic": subtopic,
            "matched_units": list(matched_units),
            "context_len": len(result),
        },
        "E",
    )
    return result


def vault_context(course_name: str, limit: int = 8000, per_file_limit: int = 1500) -> str:
    course_dir = _course_dir(course_name)
    if not course_dir:
        return ""

    # Prioritize exercises, then notes, then lecture content.
    priority = {"exercise": 0, "notes": 1, "lecture": 2, "mixed": 3}
    all_chunks: list[tuple[int, str]] = []

    for unit_dir in sorted(course_dir.iterdir()):
        if not unit_dir.is_dir():
            continue
        for chunk in _collect_unit_chunks(unit_dir, per_file_limit):
            order = priority.get(chunk["kind"], 3)
            all_chunks.append((order, f"[{chunk['label']}]\n{chunk['text']}"))

    all_chunks.sort(key=lambda item: item[0])
    combined = "\n\n".join(text for _, text in all_chunks)
    result = combined[:limit]
    # #region agent log
    debug_log.debug_log(
        "vault_reader.py:vault_context",
        "context_built",
        {
            "course": course_name,
            "chunk_count": len(all_chunks),
            "context_len": len(result),
            "units": len(list_vault_materials(course_name)),
        },
        "D",
    )
    # #endregion
    return result


def vault_stats(course_name: str) -> dict[str, Any]:
    materials = list_vault_materials(course_name)
    context = vault_context(course_name, limit=12000)
    note_chars = sum(
        len(c["text"])
        for m in materials
        for c in _collect_unit_chunks(Path(m["stored_path"]))
        if c["kind"] == "notes"
    )
    exercise_chars = sum(
        len(c["text"])
        for m in materials
        for c in _collect_unit_chunks(Path(m["stored_path"]))
        if c["kind"] == "exercise"
    )
    return {
        "vault_path": str(vault_root()),
        "vault_folder": vault_folder_for_course(course_name),
        "unit_count": len(materials),
        "context_chars": len(context),
        "lecture_note_chars": note_chars,
        "exercise_chars": exercise_chars,
        "units": [m["unit"] for m in materials[:8]],
    }
