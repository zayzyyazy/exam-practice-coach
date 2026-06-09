export const esc = (s) => {
  const d = document.createElement("div");
  d.textContent = s ?? "";
  return d.innerHTML;
};

export const badge = (text, tone = "neutral") => {
  const tones = {
    neutral: "bg-bg-hover text-text-secondary border-border-DEFAULT",
    ok: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
    warn: "bg-amber-500/15 text-amber-400 border-amber-500/30",
    err: "bg-red-500/15 text-red-400 border-red-500/30",
    info: "bg-accent/15 text-accent-light border-accent/30",
  };
  return `<span class="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border ${tones[tone] || tones.neutral}">${esc(text)}</span>`;
};

export const pageHeader = (title, subtitle = "") => `
  <div class="mb-6 animate-fadeIn">
    <h1 class="text-2xl font-bold text-text-primary">${esc(title)}</h1>
    ${subtitle ? `<p class="text-sm text-text-secondary mt-1 leading-relaxed">${esc(subtitle)}</p>` : ""}
  </div>`;

export const sectionLabel = (text) =>
  `<p class="text-xs font-semibold uppercase tracking-wide text-accent mb-3">${esc(text)}</p>`;

export const card = (title, body, extraClass = "") => `
  <div class="rounded-xl border border-border-DEFAULT bg-bg-secondary hover:border-accent/35 transition-colors mb-4 ${extraClass}">
    ${title ? `<div class="px-5 pt-4 pb-0"><h3 class="text-sm font-semibold text-text-primary">${esc(title)}</h3></div>` : ""}
    <div class="p-5">${body}</div>
  </div>`;

export const empty = (title, msg) => `
  <div class="rounded-xl border border-dashed border-border-DEFAULT bg-bg-secondary/50 p-10 text-center mb-4">
    <h3 class="text-base font-semibold text-text-primary mb-2">${esc(title)}</h3>
    <p class="text-sm text-text-secondary leading-relaxed">${esc(msg)}</p>
  </div>`;

export const progressBar = (percent) => `
  <div class="h-1.5 rounded-full bg-bg-hover overflow-hidden">
    <div class="h-full bg-accent transition-all rounded-full" style="width:${Math.min(100, Math.max(0, percent))}%"></div>
  </div>`;

export const statusPill = (status) => {
  const map = {
    not_started: ["Not started", "neutral"],
    in_progress: ["In progress", "warn"],
    complete: ["Complete", "ok"],
  };
  const [label, tone] = map[status] || map.not_started;
  return badge(label, tone);
};

export const nextStepCard = (step) => `
  <div class="rounded-xl border border-accent/40 bg-accent/10 hover:border-accent/60 transition-colors p-5 mb-6">
    <p class="text-xs font-semibold uppercase tracking-wide text-accent mb-2">Best next step</p>
    <h3 class="text-lg font-semibold text-text-primary mb-1">${esc(step.label)}</h3>
    <p class="text-sm text-text-secondary mb-4">${esc(step.description || "")}</p>
    <button type="button" id="next-step-btn" data-action="${esc(step.action)}"
      ${step.topic_id ? `data-topic="${step.topic_id}"` : ""}
      ${step.subtopic_id ? `data-subtopic="${step.subtopic_id}"` : ""}
      class="px-5 py-2.5 rounded-lg bg-accent hover:bg-accent-dark text-white text-sm font-medium transition-colors no-drag">
      Go
    </button>
  </div>`;

export const courseCard = (course, stats, active = false) => `
  <button type="button" data-course-id="${course.id}"
    class="course-card w-full text-left rounded-xl border p-4 mb-3 transition-colors no-drag
      ${active ? "border-accent/50 bg-accent/10" : "border-border-DEFAULT bg-bg-secondary hover:border-accent/35"}">
    <div class="flex items-center justify-between mb-2">
      <span class="text-sm font-semibold text-text-primary">${esc(course.name)}</span>
      ${stats.avg_score != null ? badge(`${stats.avg_score}% avg`, stats.avg_score >= 70 ? "ok" : "warn") : ""}
    </div>
    <p class="text-xs text-text-secondary mb-3">
      ${stats.materials_count} materials · ${stats.topics_count} topics · ${stats.attempts_count} attempts
    </p>
    ${progressBar(stats.progress_pct ?? 0)}
    <p class="text-xs text-text-muted mt-2">${stats.progress_pct ?? 0}% subtopics practiced</p>
  </button>`;

export const segmentedTabs = (tabs, active) => `
  <div class="inline-flex rounded-lg border border-border-DEFAULT bg-bg-secondary p-1 mb-6 no-drag">
    ${tabs.map(([id, label]) => `
      <button type="button" data-tab="${id}"
        class="tab-btn px-4 py-2 rounded-md text-sm font-medium transition-colors
          ${active === id ? "bg-accent text-white" : "text-text-secondary hover:text-text-primary"}">
        ${esc(label)}
      </button>`).join("")}
  </div>`;

export const styledSelect = (options, id, label = "") => {
  const opts = options.map(([val, text, selected]) =>
    `<option value="${val}" ${selected ? "selected" : ""}>${esc(text)}</option>`
  ).join("");
  return `
    <div class="mb-4">
      ${label ? `<label class="block text-xs font-semibold uppercase tracking-wide text-text-muted mb-1.5">${esc(label)}</label>` : ""}
      <select id="${esc(id)}" class="w-full px-3 py-2.5 rounded-lg border border-border-DEFAULT bg-bg-tertiary text-text-primary text-sm focus:outline-none focus:border-accent/60 no-drag">
        ${opts}
      </select>
    </div>`;
};

export const btn = (label, id = "", variant = "secondary", extra = "") => {
  const variants = {
    primary: "bg-accent hover:bg-accent-dark text-white border-transparent",
    secondary: "bg-bg-tertiary hover:bg-bg-hover text-text-primary border-border-DEFAULT",
    ghost: "bg-transparent hover:bg-bg-hover text-text-secondary border-transparent",
    danger: "bg-transparent hover:bg-red-500/10 text-red-400 border-red-500/30",
  };
  return `<button type="button" ${id ? `id="${id}"` : ""}
    class="inline-flex items-center justify-center px-4 py-2 rounded-lg border text-sm font-medium transition-colors no-drag ${variants[variant] || variants.secondary} ${extra}">
    ${esc(label)}
  </button>`;
};

export const input = (id, type = "text", placeholder = "", value = "") => `
  <input type="${type}" id="${esc(id)}" placeholder="${esc(placeholder)}" value="${esc(value)}"
    class="w-full px-3 py-2.5 rounded-lg border border-border-DEFAULT bg-bg-tertiary text-text-primary text-sm placeholder:text-text-muted focus:outline-none focus:border-accent/60 no-drag mb-4"/>`;

export const textarea = (id, placeholder = "", rows = 6) => `
  <textarea id="${esc(id)}" rows="${rows}" placeholder="${esc(placeholder)}"
    class="w-full px-3 py-2.5 rounded-lg border border-border-DEFAULT bg-bg-tertiary text-text-primary text-sm placeholder:text-text-muted focus:outline-none focus:border-accent/60 resize-y font-sans no-drag mb-4"></textarea>`;

export const codeEditor = (id, placeholder = "def solve(x):\\n    pass") => `
  <textarea id="${esc(id)}" rows="12" placeholder="${esc(placeholder)}"
    class="w-full px-3 py-2.5 rounded-lg border border-border-DEFAULT bg-bg-primary text-text-primary text-sm placeholder:text-text-muted focus:outline-none focus:border-accent/60 resize-y font-mono no-drag mb-2"
    spellcheck="false"></textarea>
  <div class="flex flex-wrap gap-2 mb-4">
    <button type="button" id="run-code" class="px-4 py-2 rounded-lg border border-border-DEFAULT bg-bg-tertiary text-sm text-text-primary hover:bg-bg-hover no-drag">Run code</button>
  </div>
  <pre id="run-output" class="hidden rounded-lg border border-border-DEFAULT bg-bg-primary p-3 text-xs font-mono text-text-secondary whitespace-pre-wrap mb-4"></pre>`;

export const modal = (title, body, footer = "") => `
  <div id="modal-overlay" class="fixed inset-0 z-50 flex items-center justify-center bg-black/70 no-drag">
    <div class="w-full max-w-lg mx-4 rounded-xl border border-border-DEFAULT bg-bg-secondary shadow-2xl animate-fadeIn">
      <div class="flex items-center justify-between px-5 py-4 border-b border-border-DEFAULT">
        <h2 class="text-base font-semibold text-text-primary">${esc(title)}</h2>
        <button type="button" id="modal-close" class="text-text-muted hover:text-text-primary text-xl leading-none px-2">&times;</button>
      </div>
      <div class="p-5">${body}</div>
      ${footer ? `<div class="px-5 py-4 border-t border-border-DEFAULT flex gap-2 justify-end">${footer}</div>` : ""}
    </div>
  </div>`;

export function openModal(html) {
  closeModal();
  document.body.insertAdjacentHTML("beforeend", html);
  document.getElementById("modal-close")?.addEventListener("click", closeModal);
  document.getElementById("modal-overlay")?.addEventListener("click", (e) => {
    if (e.target.id === "modal-overlay") closeModal();
  });
}

export function closeModal() {
  document.getElementById("modal-overlay")?.remove();
}

export const uploadModalBody = (types) => `
  ${styledSelect(Object.entries(types).map(([k, v], i) => [k, v, i === 0]), "mat-type", "Material type")}
  <label class="block text-xs font-semibold uppercase tracking-wide text-text-muted mb-1.5">Files</label>
  <div id="drop-zone" class="rounded-xl border border-dashed border-border-DEFAULT bg-bg-tertiary p-8 text-center mb-4 transition-colors">
    <p class="text-sm text-text-secondary mb-3">Drop PDF, DOCX, TXT, or MD files here</p>
    <input type="file" id="mat-files" multiple accept=".pdf,.docx,.txt,.md"
      class="text-sm text-text-secondary file:mr-3 file:px-3 file:py-1.5 file:rounded-lg file:border-0 file:bg-accent file:text-white file:text-sm file:cursor-pointer"/>
  </div>
  <p id="upload-msg" class="text-xs text-text-muted"></p>`;

export const renderMd = (text) => {
  if (!text) return "";
  let h = esc(text);
  h = h.replace(/```([\s\S]*?)```/g, (_, c) => `<pre class="code"><code>${c.trim()}</code></pre>`);
  h = h.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  h = h.replace(/\n/g, "<br/>");
  return `<div class="prose">${h}</div>`;
};

export const toast = (msg, type = "info") => {
  let el = document.getElementById("toast");
  if (!el) {
    el = document.createElement("div");
    el.id = "toast";
    document.body.appendChild(el);
  }
  const tones = {
    ok: "border-emerald-500/40 bg-bg-secondary text-emerald-400",
    error: "border-red-500/40 bg-bg-secondary text-red-400",
    warn: "border-amber-500/40 bg-bg-secondary text-amber-400",
    info: "border-border-DEFAULT bg-bg-secondary text-text-primary",
  };
  el.className = `fixed bottom-6 left-1/2 -translate-x-1/2 z-[100] px-5 py-3 rounded-lg border text-sm shadow-lg transition-opacity opacity-100 ${tones[type] || tones.info}`;
  el.textContent = msg;
  clearTimeout(el._t);
  el._t = setTimeout(() => { el.classList.add("opacity-0"); }, 3500);
};

export const diffLabel = (n) => ["", "Easy", "Medium", "Hard", "Very Hard", "Exam"][n] || String(n);

export const materialRow = (m) => {
  const hasText = Boolean((m.extracted_text || m.text_excerpt || "").trim());
  const isVault = m.source === "course_dashboard";
  const statusBadge = hasText ? badge("Extracted", "ok") : badge("No text extracted", "warn");
  const sourceBadge = isVault ? badge("Course Dashboard", "info") : badge("Uploaded", "neutral");
  const kindBadges = (m.kinds || []).map((k) => badge(k, k === "exercise" ? "warn" : "neutral")).join(" ");
  const previewId = String(m.id).replace(/[^a-zA-Z0-9_-]/g, "_");
  const sizeLabel = m.size_bytes ? `${(m.size_bytes / 1024).toFixed(0)} KB` : "";
  const meta = [isVault ? "auto-synced" : (m.created_at || "").slice(0, 10), sizeLabel, m.chunk_count ? `${m.chunk_count} parts` : ""]
    .filter(Boolean).join(" · ");
  return `
  <div class="rounded-xl border border-border-DEFAULT bg-bg-secondary hover:border-accent/35 transition-colors p-4 mb-3">
    <div class="flex items-start justify-between gap-3">
      <div class="min-w-0">
        <p class="text-sm font-medium text-text-primary truncate">${esc(m.file_name)}</p>
        <p class="text-xs text-text-muted mt-1">${esc(meta)}</p>
        <div class="mt-2 flex gap-2 flex-wrap">${sourceBadge} ${badge(m.file_type, "info")} ${kindBadges} ${statusBadge}</div>
      </div>
      <div class="flex flex-col gap-1 flex-shrink-0">
        <button type="button" data-preview="${previewId}" class="text-xs text-accent hover:text-accent-light no-drag">Preview</button>
        ${isVault ? "" : `<button type="button" data-del="${m.id}" class="text-xs text-red-400 hover:text-red-300 no-drag">Delete</button>`}
      </div>
    </div>
    <pre id="prev-${previewId}" class="hidden mt-3 text-xs text-text-secondary bg-bg-tertiary rounded-lg p-3 max-h-48 overflow-auto whitespace-pre-wrap">${esc((m.text_excerpt || m.extracted_text || "No extractable text.").slice(0, 1500))}</pre>
  </div>`;
};

export const subtopicRow = (s, topicId) => `
  <div class="py-3 border-b border-border-subtle last:border-0">
    <div class="flex items-center justify-between gap-3 mb-2">
      <span class="text-sm text-text-primary">${esc(s.name)}</span>
      <div class="flex items-center gap-2">
        ${statusPill(s.status || "not_started")}
        <button type="button" data-prac="${s.id}" data-topic="${topicId}"
          class="text-xs px-3 py-1 rounded-lg bg-accent/20 text-accent hover:bg-accent/30 transition-colors no-drag">Practice</button>
      </div>
    </div>
    ${progressBar(s.progress ?? 0)}
  </div>`;
