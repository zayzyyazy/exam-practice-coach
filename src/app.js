import "./style.css";
import { api } from "./api.js";
import * as R from "./render.js";

const state = {
  page: "home",
  courseId: null,
  courses: [],
  meta: null,
  task: null,
  tab: "aufgaben",
  sidebarHidden: false,
};

const $ = (s) => document.querySelector(s);
const contentInner = () => $("#page-content > div");

// #region agent log
function debugLog(location, message, data, hypothesisId) {
  fetch("http://127.0.0.1:7669/ingest/3b256d4b-6996-4a4c-ac88-be9f62070b3a", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Debug-Session-Id": "21cca4" },
    body: JSON.stringify({ sessionId: "21cca4", location, message, data, hypothesisId, timestamp: Date.now() }),
  }).catch(() => {});
}
// #endregion

async function init() {
  bindShell();
  try {
    await api.health();
    [state.courses, state.meta] = await Promise.all([api.courses(), api.meta()]);
    if (!state.courseId && state.courses.length) {
      const ov = await api.dashboardOverview();
      const withMaterials = (ov.courses || []).filter(
        (item) => item.materials_count > 0 || (item.vault_units || 0) > 0,
      );
      state.courseId = withMaterials[0]?.course?.id ?? state.courses[0].id;
    }
    setStatus("online");
    renderSidebar();
    render();
  } catch (e) {
    setStatus("offline");
    debugLog("app.js:init", "init_failed", { error: String(e) }, "B");
    contentInner().innerHTML = R.pageHeader("Offline", "Run ./start.sh from the project folder.") + R.empty("API not running", "Start the app with start.sh or Launch Exam Practice Coach.command");
  }
}

function setStatus(s) {
  const el = $("#api-status");
  if (!el) return;
  el.className = s === "online"
    ? "inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border bg-emerald-500/15 text-emerald-400 border-emerald-500/30"
    : "inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border bg-red-500/15 text-red-400 border-red-500/30";
  el.textContent = s === "online" ? "Connected" : "Offline";
}

function bindShell() {
  document.querySelectorAll(".nav-link").forEach((b) => {
    b.onclick = () => { state.page = b.dataset.page; render(); };
  });
  $("#go-home").onclick = () => { state.page = "home"; render(); };
  $("#upload-btn-sidebar").onclick = () => openUploadModal();
  $("#sidebar-toggle").onclick = toggleSidebar;
  $("#sidebar-reveal button").onclick = toggleSidebar;
  document.addEventListener("keydown", (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key === "\\") {
      e.preventDefault();
      toggleSidebar();
    }
  });
}

function toggleSidebar() {
  state.sidebarHidden = !state.sidebarHidden;
  $("#sidebar").classList.toggle("hidden", state.sidebarHidden);
  $("#sidebar").classList.toggle("w-56", !state.sidebarHidden);
  $("#sidebar-reveal").classList.toggle("hidden", !state.sidebarHidden);
  $("#sidebar-toggle").textContent = state.sidebarHidden ? "Show sidebar" : "Hide sidebar";
}

function renderSidebar() {
  const list = $("#course-list");
  if (!list) return;
  list.innerHTML = state.courses.map((c) => `
    <button type="button" data-course-id="${c.id}"
      class="course-nav w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm mb-0.5 transition-colors no-drag
        ${c.id === state.courseId ? "bg-accent/15 text-accent-light font-medium" : "text-text-secondary hover:bg-bg-hover hover:text-text-primary"}">
      <span class="w-2 h-2 rounded-full ${c.id === state.courseId ? "bg-accent" : "bg-border-DEFAULT"}"></span>
      ${R.esc(c.name)}
    </button>`).join("");
  list.querySelectorAll(".course-nav").forEach((b) => {
    b.onclick = () => {
      state.courseId = +b.dataset.courseId;
      state.task = null;
      state._topicId = null;
      state._subId = null;
      renderSidebar();
      render();
    };
  });
  updateNavHighlight();
}

function updateNavHighlight() {
  document.querySelectorAll(".nav-link").forEach((b) => {
    b.classList.toggle("bg-accent/15", b.dataset.page === state.page);
    b.classList.toggle("text-accent-light", b.dataset.page === state.page);
    b.classList.toggle("font-medium", b.dataset.page === state.page);
  });
}

async function render() {
  if (!state.courseId && state.page !== "settings") return;
  const t0 = performance.now();
  try {
    if (state.page === "home") await pageHome();
    else if (state.page === "practice") await pagePractice();
    else if (state.page === "study-map") await pageStudyMap();
    else if (state.page === "library") await pageLibrary();
    else if (state.page === "settings") await pageSettings();
    updateNavHighlight();
    // #region agent log
    debugLog("app.js:render", "render_done", { page: state.page, ms: Math.round(performance.now() - t0) }, "A");
    // #endregion
  } catch (e) {
    contentInner().innerHTML = R.pageHeader("Error") + R.card("", `<p class="text-sm text-text-secondary">${R.esc(e.message)}</p>`);
    R.toast(e.message, "error");
    debugLog("app.js:render", "render_error", { page: state.page, error: e.message }, "B");
  }
}

function handleNextStep(step) {
  if (step.action === "upload") openUploadModal();
  else if (step.action === "mistakes") { state.page = "practice"; state.tab = "mistakes"; render(); }
  else {
    state.page = "practice";
    state.tab = "aufgaben";
    if (step.topic_id) state._topicId = step.topic_id;
    if (step.subtopic_id) state._subId = step.subtopic_id;
    render();
  }
}

async function pageHome() {
  const t0 = performance.now();
  const ov = await api.dashboardOverview(state.courseId);
  const courseDash = ov.focused || ov.courses[0];
  // #region agent log
  debugLog("app.js:pageHome", "overview_loaded", { ms: Math.round(performance.now() - t0), courses: ov.courses?.length }, "A");
  // #endregion

  let html = R.pageHeader("Study overview", `Focused on ${courseDash?.course?.name || "your course"}`);
  html += R.sectionLabel("Best next step");
  html += R.nextStepCard(courseDash.next_step);

  html += R.sectionLabel("Courses");
  html += ov.courses.map((item) => R.courseCard(item.course, item, item.course.id === state.courseId)).join("");

  if (courseDash.open_mistakes?.length) {
    html += R.sectionLabel("Open mistakes");
    html += courseDash.open_mistakes.map((m) =>
      R.card("", `<p class="text-sm text-text-secondary">${R.esc(m.description)}</p>`)
    ).join("");
  }

  contentInner().innerHTML = html;

  $("#next-step-btn")?.addEventListener("click", () => handleNextStep(courseDash.next_step));
  contentInner().querySelectorAll(".course-card").forEach((b) => {
    b.onclick = () => {
      state.courseId = +b.dataset.courseId;
      state.task = null;
      renderSidebar();
      render();
    };
  });
}

function openUploadModal() {
  const types = state.meta?.material_types || {};
  R.openModal(R.modal(
    "Upload Materials",
    R.uploadModalBody(types),
    `${R.btn("Cancel", "modal-cancel", "secondary")} ${R.btn("Upload & Extract", "modal-upload", "primary")}`
  ));

  const zone = $("#drop-zone");
  const input = $("#mat-files");
  if (zone && input) {
    zone.addEventListener("dragover", (e) => { e.preventDefault(); zone.classList.add("drop-zone-active"); });
    zone.addEventListener("dragleave", () => zone.classList.remove("drop-zone-active"));
    zone.addEventListener("drop", (e) => {
      e.preventDefault();
      zone.classList.remove("drop-zone-active");
      input.files = e.dataTransfer.files;
    });
  }

  $("#modal-cancel")?.addEventListener("click", R.closeModal);
  $("#modal-upload")?.addEventListener("click", async () => {
    const files = $("#mat-files")?.files;
    if (!files?.length) return R.toast("Choose files first", "warn");
    const btn = $("#modal-upload");
    btn.disabled = true;
    btn.textContent = "Uploading…";
    $("#upload-msg").textContent = "Extracting text…";
    const t0 = performance.now();
    try {
      const r = await api.upload(state.courseId, $("#mat-type").value, files);
      // #region agent log
      debugLog("app.js:upload", "upload_result", { ms: Math.round(performance.now() - t0), files: r.uploaded }, "H");
      // #endregion
      const failed = r.uploaded.filter((u) => u.status === "failed");
      if (failed.length) {
        R.toast(`Uploaded but ${failed.length} file(s) had no extractable text`, "warn");
      } else {
        R.toast(`Uploaded ${r.uploaded.length} file(s)`, "ok");
      }
      R.closeModal();
      render();
    } catch (e) {
      $("#upload-msg").textContent = e.message;
      R.toast(e.message, "error");
      btn.disabled = false;
      btn.textContent = "Upload & Extract";
    }
  });
}

async function pageLibrary() {
  const data = await api.materials(state.courseId);
  const uploaded = data.uploaded || [];
  const vault = data.vault || [];
  const c = state.courses.find((x) => x.id === state.courseId);
  let html = R.pageHeader(
    "Materials Library",
    `Lecture files and notes from Course Dashboard are loaded automatically for ${c?.name || "course"}.`,
  );
  html += `<div class="mb-4">${R.btn("+ Upload Extra Materials", "lib-upload", "secondary")}</div>`;
  if (vault.length) {
    html += R.sectionLabel("From Course Dashboard (auto)");
    html += vault.map((m) => R.materialRow(m)).join("");
  }
  if (uploaded.length) {
    html += R.sectionLabel("Your uploads");
    html += uploaded.map((m) => R.materialRow(m)).join("");
  }
  if (!vault.length && !uploaded.length) {
    html += R.empty(
      "No lecture materials found",
      "Add lectures in Course Dashboard first. Mathe uses ~/Documents/CourseDashboard/Mathe, Python uses /GPT.",
    );
  }
  contentInner().innerHTML = html;
  $("#lib-upload")?.addEventListener("click", openUploadModal);
  contentInner().querySelectorAll("[data-preview]").forEach((b) =>
    b.onclick = () => document.getElementById(`prev-${b.dataset.preview}`)?.classList.toggle("hidden"));
  contentInner().querySelectorAll("[data-del]").forEach((b) =>
    b.onclick = async () => { await api.deleteMaterial(+b.dataset.del); R.toast("Deleted", "ok"); render(); });
}

async function pageStudyMap() {
  const data = await api.studyMap(state.courseId);
  const c = state.courses.find((x) => x.id === state.courseId);
  let html = R.pageHeader("Study Map", `Topics and progress for ${c?.name || "course"}`);
  if (!data.topics?.length) {
    html += R.empty("No topics", "Topics are seeded for Mathe and Python. Upload materials to enrich practice.");
  } else {
    for (const item of data.topics) {
      const t = item.topic;
      const subs = (item.subtopics || []).map((s) => R.subtopicRow(s, t.id)).join("");
      html += R.card(t.name, subs || `<p class="text-sm text-text-muted">No subtopics</p>`);
    }
  }
  contentInner().innerHTML = html;
  contentInner().querySelectorAll("[data-prac]").forEach((b) =>
    b.onclick = () => {
      state.page = "practice";
      state.tab = "aufgaben";
      state._topicId = +b.dataset.topic;
      state._subId = +b.dataset.prac;
      render();
    });
}

async function pagePractice() {
  const topics = await api.topics(state.courseId);
  const c = state.courses.find((x) => x.id === state.courseId);
  let html = R.pageHeader("Practice", `Generate and grade Aufgaben for ${c?.name || "course"}`);
  html += R.segmentedTabs([["aufgaben", "Aufgaben"], ["mock", "Mock Exam"], ["mistakes", "Mistakes"]], state.tab);
  html += `<div id="pr-body"></div>`;
  contentInner().innerHTML = html;

  contentInner().querySelectorAll(".tab-btn").forEach((t) => {
    t.onclick = () => { state.tab = t.dataset.tab; pagePractice(); };
  });

  const body = $("#pr-body");
  if (state.tab === "aufgaben") await tabAufgaben(body, topics);
  else if (state.tab === "mock") await tabMock(body, topics);
  else await tabMistakes(body);
}

async function tabAufgaben(body, topics) {
  if (!topics.length) {
    body.innerHTML = R.empty("No topics", "Check Study Map or upload materials.");
    return;
  }
  const [matData, dash] = await Promise.all([api.materials(state.courseId), api.dashboard(state.courseId)]);
  const mats = [...(matData.vault || []), ...(matData.uploaded || [])];
  const topicStillValid = topics.some((t) => t.id === state._topicId);
  const topicId = topicStillValid ? state._topicId : topics[0]?.id;
  state._topicId = topicId;
  const subs = await api.subtopics(topicId);
  const subId = state._subId || (subs[0]?.id ?? null);

  const subOptions = subs.length
    ? subs.map((s) => [s.id, s.name, s.id === subId])
    : [["", "— no subtopics —", true]];

  const vaultUnits = dash.vault_units || 0;
  const vaultFolder = dash.vault_folder || "";
  const uploadedCount = matData.uploaded?.length || 0;
  const vaultPreview = (dash.vault_units_preview || []).slice(0, 2).join(", ");
  const hasSources = vaultUnits > 0 || uploadedCount > 0;
  const matBanner = hasSources
    ? `<div class="mb-4 p-3 rounded-lg border border-emerald-500/30 bg-emerald-500/10 text-sm text-emerald-300">
        Exercises are generated from your lecture materials:
        ${vaultUnits ? `${vaultUnits} lecture unit(s) from Course Dashboard${vaultFolder ? ` (${R.esc(vaultFolder)})` : ""}${vaultPreview ? ` — ${R.esc(vaultPreview)}…` : ""}` : ""}
        ${vaultUnits && uploadedCount ? " · " : ""}
        ${uploadedCount ? `${uploadedCount} extra upload(s)` : ""}
       </div>`
    : `<div class="mb-4 p-3 rounded-lg border border-amber-500/40 bg-amber-500/10 text-sm text-amber-200">
        No lecture materials found. Import lectures in Course Dashboard first — Exam Practice reads them automatically.
       </div>`;

  body.innerHTML = `
    ${matBanner}
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-4">
      ${R.styledSelect(topics.map((t) => [t.id, t.name, t.id === topicId]), "p-topic", "Topic")}
      ${R.styledSelect(subOptions, "p-sub", "Subtopic")}
      ${R.styledSelect([1, 2, 3, 4, 5].map((d) => [d, R.diffLabel(d), d === 2]), "p-diff", "Difficulty")}
    </div>
    <div class="mb-4">${R.btn("Generate Aufgabe", "gen", "primary")}</div>
    <div id="task-area"></div>`;

  $("#p-topic").onchange = async () => {
    state._topicId = +$("#p-topic").value;
    state._subId = null;
    await tabAufgaben(body, topics);
  };
  $("#gen").onclick = async () => {
    const btn = $("#gen");
    btn.disabled = true;
    btn.textContent = "Generating…";
    const t0 = performance.now();
    try {
      const subVal = $("#p-sub").value;
      const r = await api.generateTask({
        course_id: state.courseId,
        topic_id: +$("#p-topic").value,
        subtopic_id: subVal ? +subVal : null,
        difficulty: +$("#p-diff").value,
      });
      state.task = r.task;
      // #region agent log
      debugLog("app.js:generate", "task_loaded", {
        ms: Math.round(performance.now() - t0),
        id: r.task?.id,
        courseId: state.courseId,
        materialsCount: mats.length,
        vaultUnits,
        uploadedCount,
        promptPreview: r.task?.prompt?.slice(0, 200),
      }, "B");
      // #endregion
      showTask();
    } catch (e) {
      R.toast(e.message, "error");
      debugLog("app.js:generate", "task_failed", { error: e.message, ms: Math.round(performance.now() - t0) }, "E");
    } finally {
      btn.disabled = false;
      btn.textContent = "Generate Aufgabe";
    }
  };
  if (state.task) showTask();

  function showTask() {
    const t = state.task;
    const course = state.courses.find((x) => x.id === state.courseId);
    const isPython = (course?.name || "").toLowerCase() === "python";
    const answerField = isPython
      ? R.codeEditor("answer", "def solve(x):\n    # your code\n    pass")
      : R.textarea("answer", "Your answer…");
    $("#task-area").innerHTML = R.card(
      R.diffLabel(t.difficulty) + " · Aufgabe",
      `${R.renderMd(t.prompt)}
       ${answerField}
       <div class="flex flex-wrap gap-2 mb-4">${R.btn("Submit", "submit", "primary")}${R.btn("Show Solution", "show-sol", "secondary")}</div>
       <div id="feedback"></div>
       <div id="solution" class="hidden mt-4">${R.renderMd(t.expected_answer)}</div>`
    );
    if (isPython) {
      $("#run-code").onclick = async () => {
        const out = $("#run-output");
        out.classList.remove("hidden");
        out.textContent = "Running…";
        try {
          const r = await api.runCode($("#answer").value);
          out.textContent = r.error ? `Error:\n${r.error}` : (r.stdout || "(no output)");
        } catch (e) {
          out.textContent = e.message;
        }
      };
    }
    $("#submit").onclick = async () => {
      try {
        const r = await api.grade(t.id, $("#answer").value);
        const tone = r.score >= 70 ? "ok" : r.score >= 50 ? "warn" : "err";
        $("#feedback").innerHTML = R.card("Feedback", `${R.badge(`Score: ${Math.round(r.score)}%`, tone)}<p class="text-sm text-text-secondary mt-3">${R.esc(r.feedback)}</p>`);
      } catch (e) { R.toast(e.message, "error"); }
    };
    $("#show-sol").onclick = () => $("#solution").classList.toggle("hidden");
  }
}

async function tabMock(body, topics) {
  body.innerHTML = `<div class="mb-4">${R.btn("Generate 3 Exam Questions", "mock-gen", "primary")}</div><div id="mock-out"></div>`;
  $("#mock-gen").onclick = async () => {
    const btn = $("#mock-gen");
    btn.disabled = true;
    btn.textContent = "Generating…";
    try {
      const r = await api.mockExam({ course_id: state.courseId, topic_id: topics[0]?.id, difficulty: 5 });
      $("#mock-out").innerHTML = r.tasks.map((t, i) => R.card(`Question ${i + 1}`, R.renderMd(t.prompt))).join("");
    } catch (e) { R.toast(e.message, "error"); }
    finally { btn.disabled = false; btn.textContent = "Generate 3 Exam Questions"; }
  };
}

async function tabMistakes(body) {
  const list = await api.mistakes(state.courseId, true);
  if (!list.length) {
    body.innerHTML = R.empty("No open mistakes", "Mistakes appear after low-scoring attempts.");
    return;
  }
  body.innerHTML = list.map((m) => R.card("Mistake",
    `<p class="text-sm text-text-secondary mb-3">${R.esc(m.description)}</p>
     <div class="flex gap-2">
       <button type="button" data-res="${m.id}" class="px-4 py-2 rounded-lg border border-border-DEFAULT bg-bg-tertiary text-sm text-text-primary hover:bg-bg-hover no-drag">Resolve</button>
       <button type="button" data-del="${m.id}" class="px-4 py-2 rounded-lg border border-red-500/30 text-sm text-red-400 hover:bg-red-500/10 no-drag">Delete</button>
     </div>`
  )).join("");
  body.querySelectorAll("[data-res]").forEach((b) =>
    b.onclick = async () => { await api.resolveMistake(+b.dataset.res); tabMistakes(body); });
  body.querySelectorAll("[data-del]").forEach((b) =>
    b.onclick = async () => { await api.deleteMistake(+b.dataset.del); tabMistakes(body); });
}

async function pageSettings() {
  const s = await api.settings();
  contentInner().innerHTML = R.pageHeader("Settings", "AI and app preferences") + R.card("OpenAI", `
    <label class="block text-xs font-semibold uppercase tracking-wide text-text-muted mb-1.5">API Key</label>
    ${R.input("api-key", "password", s.openai_api_key_set ? "Key saved — enter new to replace" : "sk-…")}
    <label class="block text-xs font-semibold uppercase tracking-wide text-text-muted mb-1.5">Model</label>
    ${R.input("model", "text", "", s.openai_model || "gpt-4o-mini")}
    <label class="flex items-center gap-2 text-sm text-text-secondary mb-4 no-drag">
      <input type="checkbox" id="use-llm" ${s.use_llm ? "checked" : ""} class="rounded accent-accent"/>
      Use LLM for generation and feedback (disable for instant offline tasks)
    </label>
    <div class="flex flex-wrap gap-2">
      ${R.btn("Save", "save-set", "primary")}
      ${R.btn("Test Key", "test-set", "secondary")}
      ${R.btn("Clear Key", "clear-set", "ghost")}
    </div>
    <p id="set-msg" class="text-xs text-text-muted mt-3"></p>`);

  $("#save-set").onclick = async () => {
    await api.saveSettings({
      openai_api_key: $("#api-key").value || undefined,
      openai_model: $("#model").value,
      use_llm: $("#use-llm").checked,
    });
    R.toast("Saved", "ok");
  };
  $("#test-set").onclick = async () => {
    const r = await api.testKey();
    $("#set-msg").textContent = r.message;
  };
  $("#clear-set").onclick = async () => {
    await api.clearKey();
    R.toast("Key cleared", "ok");
  };
}

init();
