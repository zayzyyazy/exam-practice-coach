from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import adaptive
import db
import debug_log
import file_store
import practice_engine
import python_runner
import seed
import study_map
import text_extractor
import vault_reader
import vault_sync

MATERIAL_TYPES = ["uebungsblatt", "lecture_file", "mock_exam", "solution", "other"]


class TaskGenerateRequest(BaseModel):
    course_id: int
    topic_id: int | None = None
    subtopic_id: int | None = None
    difficulty: int = Field(default=2, ge=1, le=5)


class GradeRequest(BaseModel):
    task_id: int
    user_answer: str


class SettingsSaveRequest(BaseModel):
    openai_api_key: str | None = None
    openai_model: str | None = None
    use_llm: bool | None = None


class ManualSubtopicRequest(BaseModel):
    topic_id: int
    name: str


app = FastAPI(title="Exam Practice Coach API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event() -> None:
    db.init_db()
    seed.seed_if_empty()
    file_store.ensure_upload_dir()
    key = db.get_setting("openai_api_key", "").strip()
    if key and not os.getenv("OPENAI_API_KEY"):
        os.environ["OPENAI_API_KEY"] = key
    vault_sync.sync_all_courses()


def _dashboard(course_id: int) -> dict[str, Any]:
    course = db.get_course(course_id)
    materials = db.list_materials(course_id=course_id)
    topics = db.list_topics(course_id=course_id)
    subtopics = db.list_subtopics(course_id=course_id)
    tasks = db.list_tasks(course_id=course_id)
    attempts = db.list_attempts(course_id=course_id)
    mistakes = db.list_mistakes(course_id=course_id, unresolved_only=True)
    avg = round(sum(a["score"] for a in attempts) / len(attempts), 1) if attempts else None
    progress_pct = adaptive.course_progress_pct(subtopics, tasks, attempts)
    next_step = adaptive.recommend_next_step(
        course_name=course["name"] if course else "Course",
        materials_count=len(materials),
        attempts_count=len(attempts),
        mistakes_open=len(mistakes),
        subtopics=subtopics,
        tasks=tasks,
        attempts=attempts,
        topics=topics,
    )
    vault = vault_reader.vault_stats(course["name"]) if course else {}
    vault_units = vault.get("unit_count", 0)
    return {
        "course": course,
        "materials_count": len(materials) + vault_units,
        "uploaded_materials_count": len(materials),
        "vault_units": vault_units,
        "vault_folder": vault.get("vault_folder"),
        "vault_units_preview": vault.get("units", []),
        "topics_count": len(topics),
        "subtopics_count": len(subtopics),
        "tasks_count": len(tasks),
        "attempts_count": len(attempts),
        "mistakes_open": len(mistakes),
        "avg_score": avg,
        "progress_pct": progress_pct,
        "next_step": next_step,
        "weakest_subtopics": adaptive.weakest_subtopics(subtopics, tasks, attempts, topics),
        "open_mistakes": mistakes[:5],
    }


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/meta")
def meta() -> dict[str, Any]:
    return {
        "material_types": {
            "uebungsblatt": "Übungsblatt",
            "lecture_file": "Lecture File",
            "mock_exam": "Mock Exam",
            "solution": "Solution",
            "other": "Other",
        },
        "difficulties": [1, 2, 3, 4, 5],
    }


@app.get("/api/courses")
def courses() -> list[dict[str, Any]]:
    return db.fetch_all_courses()


@app.get("/api/dashboard/overview")
def dashboard_overview(focused_id: int | None = None) -> dict[str, Any]:
    import time

    t0 = time.perf_counter()
    courses = db.fetch_all_courses()
    items = []
    focused = None
    for c in courses:
        dash = _dashboard(c["id"])
        item = {"course": c, **dash}
        items.append(item)
        if focused_id and c["id"] == focused_id:
            focused = item
    if not focused and items:
        focused = items[0]
    debug_log.debug_log(
        "api_server.py:dashboard_overview",
        "overview_built",
        {"courses": len(items), "ms": int((time.perf_counter() - t0) * 1000)},
        "A",
    )
    return {"courses": items, "focused": focused}


@app.get("/api/courses/{course_id}/dashboard")
def dashboard(course_id: int) -> dict[str, Any]:
    if not db.get_course(course_id):
        raise HTTPException(404, "Course not found")
    return _dashboard(course_id)


@app.get("/api/courses/{course_id}/materials")
def materials(course_id: int) -> dict[str, Any]:
    course = db.get_course(course_id)
    if not course:
        raise HTTPException(404, "Course not found")
    uploaded = db.list_materials(course_id=course_id)
    vault = vault_reader.list_vault_materials(course["name"])
    debug_log.debug_log(
        "api_server.py:materials",
        "materials_listed",
        {
            "course_id": course_id,
            "course": course["name"],
            "uploaded_count": len(uploaded),
            "vault_count": len(vault),
            "vault_chars": sum(len(m.get("extracted_text") or "") for m in vault),
        },
        "D",
    )
    return {
        "uploaded": uploaded,
        "vault": vault,
        "total_count": len(uploaded) + len(vault),
    }


@app.post("/api/materials/upload")
async def upload_material(
    course_id: int = Form(...),
    material_type: str = Form("other"),
    files: list[UploadFile] = File(...),
) -> dict[str, Any]:
    if not db.get_course(course_id):
        raise HTTPException(404, "Course not found")
    uploaded = []
    for f in files:
        saved = file_store.save_upload(f)
        ext = Path(str(saved["stored_path"])).suffix.lower()
        extract_error = ""
        try:
            text = text_extractor.extract_text(saved["stored_path"])
        except Exception as exc:
            text = ""
            extract_error = str(exc)
            debug_log.debug_log(
                "api_server.py:upload_material",
                "extract_failed",
                {"file": saved["file_name"], "error": extract_error, "ext": ext},
                "H",
            )
        ok = bool(text.strip())
        raw = text if ok else ""
        if not ok and not extract_error and ext == ".pdf":
            extract_error = "PDF returned no text (scanned/image PDFs need OCR)."
        topics = study_map.extract_topics(raw) if raw else []
        mat = db.create_material(
            course_id=course_id,
            file_name=str(saved["file_name"]),
            stored_path=str(saved["stored_path"]),
            file_type=material_type or str(saved["file_type"]),
            size_bytes=int(saved["size_bytes"]),
            extracted_text=raw,
            text_excerpt=raw[:1200],
            topics=topics,
        )
        debug_log.debug_log(
            "api_server.py:upload_material",
            "upload_done",
            {
                "file": mat["file_name"],
                "chars": len(raw),
                "status": "extracted" if ok else "failed",
                "error": extract_error or None,
            },
            "H",
        )
        uploaded.append({
            "id": mat["id"],
            "file_name": mat["file_name"],
            "status": "extracted" if ok else "failed",
            "error": extract_error or None,
            "text_chars": len(raw),
        })
    return {"uploaded": uploaded}


@app.delete("/api/materials/{material_id}")
def delete_material(material_id: int) -> dict[str, Any]:
    mat = db.delete_material(material_id)
    if not mat:
        raise HTTPException(404, "Material not found")
    path = Path(mat["stored_path"])
    if path.exists():
        path.unlink(missing_ok=True)
    return {"ok": True}


@app.get("/api/courses/{course_id}/study-map")
def study_map_tree(course_id: int) -> dict[str, Any]:
    topics = db.list_topics(course_id=course_id)
    tasks = db.list_tasks(course_id=course_id)
    attempts = db.list_attempts(course_id=course_id)
    tree = []
    for t in topics:
        subs = db.list_subtopics(topic_id=t["id"])
        enriched = adaptive.subtopic_progress(subs, tasks, attempts)
        for s in enriched:
            s["topic_id"] = t["id"]
        tree.append({"topic": t, "subtopics": enriched})
    return {"topics": tree}


@app.get("/api/courses/{course_id}/topics")
def topics(course_id: int) -> list[dict[str, Any]]:
    course = db.get_course(course_id)
    if not course:
        raise HTTPException(404, "Course not found")
    return vault_sync.lecture_topics(course_id, course["name"])


@app.get("/api/topics/{topic_id}/subtopics")
def subtopics(topic_id: int) -> list[dict[str, Any]]:
    return db.list_subtopics(topic_id=topic_id)


@app.post("/api/subtopics/manual")
def add_subtopic(body: ManualSubtopicRequest) -> dict[str, Any]:
    name = body.name.strip()
    if not name:
        raise HTTPException(400, "Name required")
    return {"subtopic": db.create_subtopic(body.topic_id, name)}


@app.post("/api/tasks/generate")
def generate_task(body: TaskGenerateRequest) -> dict[str, Any]:
    import time

    t0 = time.perf_counter()
    course = db.get_course(body.course_id)
    if not course:
        raise HTTPException(404, "Course not found")
    topic_name = ""
    subtopic_name = ""
    if body.topic_id:
        for t in db.list_topics(course_id=body.course_id):
            if t["id"] == body.topic_id:
                topic_name = t["name"]
                break
    if body.subtopic_id and body.topic_id:
        for s in db.list_subtopics(topic_id=body.topic_id):
            if s["id"] == body.subtopic_id:
                subtopic_name = s["name"]
                break
    gen = practice_engine.generate_task(
        course=course["name"],
        topic=topic_name or "General",
        subtopic=subtopic_name,
        difficulty=body.difficulty,
        course_id=body.course_id,
    )
    task = db.create_task(
        course_id=body.course_id, topic_id=body.topic_id, subtopic_id=body.subtopic_id,
        difficulty=body.difficulty, prompt=gen["prompt"],
        expected_answer=gen["expected_answer"], rubric=gen["rubric"],
    )
    ctx_len = len(practice_engine.material_context(body.course_id))
    debug_log.debug_log(
        "api_server.py:generate_task",
        "task_generated",
        {
            "ms": int((time.perf_counter() - t0) * 1000),
            "course_id": body.course_id,
            "course_name": course["name"],
            "topic_id": body.topic_id,
            "material_context_len": ctx_len,
            "prompt_len": len(gen.get("prompt", "")),
            "prompt_preview": gen.get("prompt", "")[:200],
        },
        "B",
    )
    return {"task": task}


@app.post("/api/tasks/grade")
def grade_task(body: GradeRequest) -> dict[str, Any]:
    task = db.get_task(body.task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    graded = practice_engine.grade_answer(task["prompt"], task["expected_answer"], body.user_answer)
    attempt = db.create_attempt(body.task_id, body.user_answer, float(graded["score"]), str(graded["feedback"]))
    if float(graded["score"]) < 60:
        db.create_mistake(
            course_id=int(task["course_id"]), description=str(graded["feedback"])[:500],
            topic_id=task.get("topic_id"), subtopic_id=task.get("subtopic_id"),
        )
    return {"attempt": attempt, "score": graded["score"], "feedback": graded["feedback"]}


@app.post("/api/tasks/mock-exam")
def mock_exam(body: TaskGenerateRequest) -> dict[str, Any]:
    body.difficulty = max(body.difficulty, 4)
    tasks = []
    for _ in range(3):
        r = generate_task(body)
        tasks.append(r["task"])
    return {"tasks": tasks}


@app.get("/api/courses/{course_id}/mistakes")
def mistakes(course_id: int, unresolved_only: bool = False) -> list[dict[str, Any]]:
    return db.list_mistakes(course_id=course_id, unresolved_only=unresolved_only)


@app.patch("/api/mistakes/{mistake_id}/resolve")
def resolve_mistake(mistake_id: int) -> dict[str, Any]:
    if not db.resolve_mistake(mistake_id):
        raise HTTPException(404, "Mistake not found")
    return {"ok": True}


@app.delete("/api/mistakes/{mistake_id}")
def delete_mistake(mistake_id: int) -> dict[str, Any]:
    if not db.delete_mistake(mistake_id):
        raise HTTPException(404, "Mistake not found")
    return {"ok": True}


@app.post("/api/python/run")
def run_code(body: dict[str, str]) -> dict[str, Any]:
    result = python_runner.run_python(body.get("code", ""))
    return {"ok": result.ok, "stdout": result.stdout, "error": result.error}


@app.get("/api/settings")
def get_settings() -> dict[str, Any]:
    key = db.get_setting("openai_api_key", "")
    return {
        "openai_api_key_set": bool(key.strip()),
        "openai_model": db.get_setting("openai_model", "gpt-4o-mini"),
        "use_llm": db.get_setting("use_llm", "true") == "true",
    }


@app.put("/api/settings")
def save_settings(body: SettingsSaveRequest) -> dict[str, Any]:
    if body.openai_api_key is not None and body.openai_api_key.strip():
        db.set_setting("openai_api_key", body.openai_api_key.strip())
        os.environ["OPENAI_API_KEY"] = body.openai_api_key.strip()
    if body.openai_model:
        db.set_setting("openai_model", body.openai_model)
    if body.use_llm is not None:
        db.set_setting("use_llm", "true" if body.use_llm else "false")
    return {"ok": True}


@app.post("/api/settings/test-key")
def test_key() -> dict[str, Any]:
    key = db.get_setting("openai_api_key", "").strip()
    if not key:
        return {"ok": False, "message": "No API key saved"}
    if db.get_setting("use_llm", "true") != "true":
        return {"ok": True, "message": "API key saved (LLM disabled in settings)"}
    try:
        from openai import OpenAI

        model = db.get_setting("openai_model", "gpt-4o-mini")
        client = OpenAI(api_key=key, timeout=15)
        client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Reply with OK"}],
            max_tokens=5,
        )
        return {"ok": True, "message": f"OpenAI connection OK ({model})"}
    except Exception as exc:
        return {"ok": False, "message": f"OpenAI test failed: {exc}"}


@app.delete("/api/settings/api-key")
def clear_key() -> dict[str, Any]:
    db.set_setting("openai_api_key", "")
    os.environ.pop("OPENAI_API_KEY", None)
    return {"ok": True}


if __name__ == "__main__":
    host = os.environ.get("EXAM_COACH_HOST", "127.0.0.1")
    port = int(os.environ.get("EXAM_COACH_PORT", os.environ.get("API_PORT", "8765")))
    uvicorn.run("api_server:app", host=host, port=port, reload=False)
