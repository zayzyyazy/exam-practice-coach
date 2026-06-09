const API = "http://127.0.0.1:8765";

async function req(path, opts = {}) {
  const res = await fetch(`${API}${path}`, opts);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || res.statusText || `HTTP ${res.status}`);
  }
  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  health: () => req("/api/health"),
  meta: () => req("/api/meta"),
  courses: () => req("/api/courses"),
  dashboard: (id) => req(`/api/courses/${id}/dashboard`),
  dashboardOverview: (focusedId) => req(`/api/dashboard/overview?focused_id=${focusedId || ""}`),
  materials: (id) => req(`/api/courses/${id}/materials`),
  upload: async (courseId, materialType, fileList) => {
    const fd = new FormData();
    fd.append("course_id", String(courseId));
    fd.append("material_type", materialType);
    for (const f of fileList) fd.append("files", f);
    return req("/api/materials/upload", { method: "POST", body: fd });
  },
  deleteMaterial: (id) => req(`/api/materials/${id}`, { method: "DELETE" }),
  studyMap: (id) => req(`/api/courses/${id}/study-map`),
  topics: (id) => req(`/api/courses/${id}/topics`),
  subtopics: (topicId) => req(`/api/topics/${topicId}/subtopics`),
  generateTask: (body) => req("/api/tasks/generate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
  mockExam: (body) => req("/api/tasks/mock-exam", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
  grade: (taskId, userAnswer) => req("/api/tasks/grade", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ task_id: taskId, user_answer: userAnswer }) }),
  mistakes: (id, unresolved = false) => req(`/api/courses/${id}/mistakes?unresolved_only=${unresolved}`),
  resolveMistake: (id) => req(`/api/mistakes/${id}/resolve`, { method: "PATCH" }),
  deleteMistake: (id) => req(`/api/mistakes/${id}`, { method: "DELETE" }),
  runCode: (code) => req("/api/python/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ code }) }),
  settings: () => req("/api/settings"),
  saveSettings: (body) => req("/api/settings", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
  testKey: () => req("/api/settings/test-key", { method: "POST" }),
  clearKey: () => req("/api/settings/api-key", { method: "DELETE" }),
};
