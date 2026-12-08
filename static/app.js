const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const today = new Date().toLocaleDateString("en-CA"); // YYYY-MM-DD in local time

let STATE = { jobs: [], profile: {}, est: {}, estOnline: false, open: new Set() };

function toast(msg, ms = 3500) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => t.classList.add("hidden"), ms);
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: opts.body && !(opts.body instanceof FormData) ? { "Content-Type": "application/json" } : {},
    ...opts,
    body: opts.body && !(opts.body instanceof FormData) ? JSON.stringify(opts.body) : opts.body,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

async function busy(btn, label, fn) {
  const old = btn.innerHTML;
  btn.disabled = true;
  btn.textContent = label;
  try { return await fn(); }
  catch (e) { toast(e.message, 6000); }
  finally { btn.disabled = false; btn.innerHTML = old; }
}

/* ---------------------------------------------------------------- tabs */
function showTab(name) {
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
  document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${name}`));
  try { localStorage.setItem("tab", name); } catch {}
}
document.querySelectorAll(".tab").forEach((t) => t.addEventListener("click", () => showTab(t.dataset.tab)));

const BACKEND_LABEL = {
  cli: "AI: Claude Code (your plan)", api: "AI: Anthropic API", template: "AI: off (templates)",
};
function setBackend(b) { $("backendPill").textContent = BACKEND_LABEL[b] || b; }

/* ---------------------------------------------------------------- resume */
let saveTimer;
$("resume").addEventListener("input", () => {
  $("resumeSaved").textContent = "Saving...";
  clearTimeout(saveTimer);
  saveTimer = setTimeout(async () => {
    await api("/api/resume", { method: "POST", body: { resume: $("resume").value } });
    $("resumeSaved").textContent = "Saved";
  }, 700);
});
$("resumeFile").addEventListener("change", async (e) => {
  const f = e.target.files[0];
  if (!f) return;
  const fd = new FormData();
  fd.append("file", f);
  try {
    const d = await api("/api/resume/upload", { method: "POST", body: fd });
    $("resume").value = d.resume;
    $("resumeSaved").textContent = `Loaded ${f.name}`;
  } catch (err) { toast(err.message, 6000); }
  e.target.value = "";
});

/* ---------------------------------------------------------------- tailoring */
function inputs() {
  return {
    resume: $("resume").value, jd: $("jd").value, company: $("company").value.trim(),
    role: $("role").value.trim(), tone: $("tone").value, extra: $("extra").value,
  };
}
function fileBase(kind) {
  const p = STATE.profile.name ? STATE.profile.name.replace(/\s+/g, "_") + "_" : "";
  const c = $("company").value.trim().replace(/[^\w]+/g, "_");
  return `${p}${kind}${c ? "_" + c : ""}`;
}

function scoreClass(s) { return s >= 75 ? "good" : s >= 55 ? "mid" : "low"; }
function setScore(el, s) { el.textContent = s; el.className = `score ${scoreClass(s)}`; }
function chips(el, items, cls) {
  el.innerHTML = items.length ? items.map((i) => `<span class="chip ${cls}">${esc(i)}</span>`).join("") : `<span class="muted small">none</span>`;
}

function renderAts(before, after) {
  $("emptyResults").classList.add("hidden");
  $("atsCard").classList.remove("hidden");
  setScore($("scoreBefore"), before.score);
  const show = after ? after : before;
  [$("afterWrap"), $("afterWrap2")].forEach((e) => e.classList.toggle("hidden", !after));
  if (after) setScore($("scoreAfter"), after.score);
  const labels = { hard_skills: "Hard skills", keywords: "JD keywords", title_match: "Title match", sections: "Sections", format_impact: "Format & impact" };
  $("breakdown").innerHTML = Object.entries(show.breakdown).map(([k, v]) =>
    `<div class="bar-row"><span>${labels[k]}</span><div class="bar"><i style="width:${v}%"></i></div><span>${v}</span></div>`).join("");
  chips($("matched"), show.matched_skills, "good");
  chips($("missing"), show.missing_skills, "bad");
  chips($("missingKw"), show.missing_keywords.slice(0, 15), "");
  $("tips").innerHTML = show.tips.map((t) => `<li>${esc(t)}</li>`).join("") || "<li>Looks good.</li>";
}

async function runAts() {
  const d = await api("/api/ats", { method: "POST", body: inputs() });
  renderAts(d, null);
}

async function runTailor() {
  const d = await api("/api/tailor", { method: "POST", body: inputs() });
  renderAts(d.ats_before, d.ats_after);
  $("resumeOutCard").classList.remove("hidden");
  $("resumeOut").value = d.tailored_resume;
  $("resumeNote").textContent = d.note || "";
  $("resumeNote").classList.toggle("hidden", !d.note);
  $("changesCount").textContent = d.changes.length;
  $("changes").innerHTML = d.changes.map((c) => `
    <div class="change"><b>${esc(c.section)}</b> — ${esc(c.reason)}
      <div class="before">${esc(c.before)}</div><div>${esc(c.after)}</div></div>`).join("");
  $("gapsBox").classList.toggle("hidden", !d.gaps.length);
  $("gaps").innerHTML = d.gaps.map((g) => `<li>${esc(g)}</li>`).join("");
}

async function runCover() {
  const d = await api("/api/cover", { method: "POST", body: inputs() });
  $("emptyResults").classList.add("hidden");
  $("coverCard").classList.remove("hidden");
  $("coverOut").value = d.cover_letter;
  $("subject").value = d.subject_line || "";
  $("coverNote").textContent = d.note || "";
  $("coverNote").classList.toggle("hidden", !d.note);
}

$("btnAts").onclick = (e) => busy(e.currentTarget, "Scoring...", runAts);
$("btnTailor").onclick = (e) => busy(e.currentTarget, "Tailoring... (~1 min)", runTailor);
$("btnCover").onclick = (e) => busy(e.currentTarget, "Writing... (~1 min)", runCover);
$("btnBoth").onclick = (e) => busy(e.currentTarget, "Working... (~1-2 min)", () => Promise.all([runTailor(), runCover()]));

document.querySelectorAll("[data-copy]").forEach((b) => b.addEventListener("click", async () => {
  await navigator.clipboard.writeText($(b.dataset.copy).value);
  toast("Copied");
}));

async function download(text, filename) {
  const res = await fetch("/api/export", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text, filename }),
  });
  const blob = await res.blob();
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: filename + ".docx" });
  a.click();
  URL.revokeObjectURL(a.href);
}
$("dlResume").onclick = () => download($("resumeOut").value, fileBase("Resume"));
$("dlCover").onclick = () => download($("coverOut").value, fileBase("Cover_Letter"));

/* ---------------------------------------------------------------- job board */
const STATUSES = ["new", "saved", "applied", "interview", "rejected", "ignored"];

function lpa(j) {
  if (j.salary_max_lpa != null) {
    const lo = j.salary_min_lpa, hi = j.salary_max_lpa;
    return `<span title="Listed: ${esc(j.salary_text)}">${lo && lo !== hi ? `${lo}–${hi}` : hi}</span>`;
  }
  const e = STATE.est[j.id];
  if (e && e.status === "done" && e.max != null)
    return `<span class="est" title="${esc(e.summary)}">~${e.min ?? "?"}–${e.max}</span>
      <div class="muted small">est. · ${esc(e.confidence || "?")}</div>`;
  if (e && ["pending", "running"].includes(e.status)) return `<span class="muted small">researching…</span>`;
  const why = e && e.status === "error" ? `<div class="muted small" title="${esc(e.error)}">lookup failed</div>` : "";
  return `<span class="muted small">not listed</span>${why}
    ${STATE.estOnline ? `<div><button class="btn small ghost estimate">Estimate</button></div>` : ""}`;
}

// Best known pay for sorting/filtering: listed salary, else the estimate's midpoint.
function payOf(j) {
  if (j.salary_max_lpa != null) return j.salary_max_lpa;
  const e = STATE.est[j.id];
  return e && e.status === "done" ? (e.median ?? e.max ?? null) : null;
}

function summaryLine(s) {
  const bits = [s.years && `<b>${esc(s.years)}</b>`, s.points[0] && esc(s.points[0])].filter(Boolean);
  return bits.length ? `<div class="jsum">${bits.join(" · ")}</div>` : "";
}

function detailRow(j) {
  const s = j.summary;
  const chips = (list, cls) => list.map((k) => `<span class="chip ${cls}">${esc(k)}</span>`).join("");
  const e = STATE.est[j.id];
  return `<tr class="detail" data-id="${esc(j.id)}"><td></td><td colspan="7">
    ${s.points.length ? `<ul class="points">${s.points.map((p) => `<li>${esc(p)}</li>`).join("")}</ul>` : `<p class="muted small">No description from this source - open the posting.</p>`}
    <div class="chips">${s.years ? `<span class="chip">${esc(s.years)} experience</span>` : ""}${chips(s.have, "good")}${chips(s.missing, "bad")}</div>
    <p class="muted small">Green: skills on your resume · Red: asked for, not on your resume</p>
    ${e && e.summary ? `<p class="small"><b>Pay research:</b> ${esc(e.summary)}</p>` : ""}
  </td></tr>`;
}

function filteredJobs() {
  const q = $("q").value.toLowerCase().trim();
  const mode = $("fMode").value, status = $("fStatus").value, sort = $("fSort").value;
  let list = STATE.jobs.filter((j) => {
    if (q && !`${j.title} ${j.company} ${j.location} ${j.source}`.toLowerCase().includes(q)) return false;
    if (mode && j.work_mode !== mode) return false;
    if (status === "active" && !["new", "saved"].includes(j.status)) return false;
    if (status && status !== "active" && j.status !== status) return false;
    if ($("fSenior").checked && !j.is_senior) return false;
    if ($("fSalary").checked && payOf(j) == null) return false;
    if ($("fToday").checked && j.first_seen !== today) return false;
    return true;
  });
  const by = {
    score: (a, b) => b.score - a.score,
    date: (a, b) => b.first_seen.localeCompare(a.first_seen) || b.score - a.score,
    posted: (a, b) => (b.posted_at || "").localeCompare(a.posted_at || ""),
    salary: (a, b) => (payOf(b) ?? -1) - (payOf(a) ?? -1),
  };
  return list.sort(by[sort]);
}

function renderJobs() {
  const list = filteredJobs();
  const all = STATE.jobs;
  const newToday = all.filter((j) => j.first_seen === today).length;
  $("stats").innerHTML = [
    ["Total tracked", all.length], ["Found today", newToday],
    ["To review", all.filter((j) => j.status === "new").length],
    ["Applied", all.filter((j) => ["applied", "interview"].includes(j.status)).length],
    ["Remote", all.filter((j) => j.work_mode === "remote").length],
  ].map(([k, v]) => `<div class="stat"><b>${v}</b><span class="muted small">${k}</span></div>`).join("");
  $("newBadge").textContent = newToday;
  $("newBadge").classList.toggle("hidden", !newToday);

  $("noJobs").classList.toggle("hidden", list.length > 0);
  $("jobRows").innerHTML = list.map((j) => `
    <tr data-id="${esc(j.id)}">
      <td class="nowrap small">${j.first_seen === today ? '<span class="newdot" title="found today"></span>' : ""}${esc(j.first_seen)}
        ${j.posted_at ? `<div class="muted small">posted ${esc(j.posted_at)}</div>` : ""}</td>
      <td><div class="title">${esc(j.title)}${j.is_senior ? '<span class="sen">senior</span>' : ""}</div>
        <div class="company">${esc(j.company)} · ${esc(j.source)}</div>
        ${summaryLine(j.summary)}
        <button class="linkbtn toggle">${STATE.open.has(j.id) ? "▾ Hide details" : "▸ Details"}</button></td>
      <td><span class="mode ${esc(j.work_mode)}">${j.work_mode === "unknown" ? "check" : esc(j.work_mode)}</span></td>
      <td class="small">${esc(j.location || "—")}</td>
      <td class="nowrap">${lpa(j)}</td>
      <td><div class="match"><div class="bar"><i style="width:${j.score}%"></i></div><span class="small">${j.score}</span></div></td>
      <td><select class="status">${STATUSES.map((s) => `<option ${s === j.status ? "selected" : ""}>${s}</option>`).join("")}</select></td>
      <td class="nowrap">
        <a class="btn primary small apply" href="${esc(j.url)}" target="_blank" rel="noopener">Apply ↗</a>
        <button class="btn small tailor">Tailor</button>
      </td>
    </tr>${STATE.open.has(j.id) ? detailRow(j) : ""}`).join("");
}

async function setStatus(id, status) {
  await api(`/api/jobs/${encodeURIComponent(id)}`, { method: "POST", body: { status } });
  const j = STATE.jobs.find((x) => x.id === id);
  if (j) j.status = status;
}

$("jobRows").addEventListener("change", async (e) => {
  if (!e.target.classList.contains("status")) return;
  const id = e.target.closest("tr").dataset.id;
  await setStatus(id, e.target.value);
  renderJobs();
});

$("jobRows").addEventListener("click", async (e) => {
  const tr = e.target.closest("tr");
  if (!tr) return;
  const id = tr.dataset.id;
  if (e.target.classList.contains("toggle")) {
    STATE.open.has(id) ? STATE.open.delete(id) : STATE.open.add(id);
    return renderJobs();
  }
  if (e.target.classList.contains("estimate")) {
    try { await api("/api/estimates", { method: "POST", body: { ids: [id] } }); } catch (err) { return toast(err.message); }
    STATE.est[id] = { status: "pending" };
    renderJobs();
    return pollEstimates();
  }
  if (e.target.classList.contains("apply")) {
    const j = STATE.jobs.find((x) => x.id === id);
    if (j && j.status === "new") { await setStatus(id, "saved"); renderJobs(); }
  }
  if (e.target.classList.contains("tailor")) {
    const j = await api(`/api/jobs/${encodeURIComponent(id)}`);
    $("company").value = j.company;
    $("role").value = j.title;
    $("jd").value = j.description || "";
    $("jobLink").innerHTML = `<a href="${esc(j.url)}" target="_blank" rel="noopener">Open job posting ↗</a>`;
    showTab("tailor");
    window.scrollTo({ top: 0, behavior: "smooth" });
    if (!j.description || j.description.length < 300)
      toast("This source only gives a short description. Paste the full JD from the posting for better results.", 7000);
    else if ($("resume").value.trim()) runAts().catch((err) => toast(err.message));
  }
});

["q", "fMode", "fStatus", "fSort", "fSenior", "fSalary", "fToday"].forEach((id) =>
  $(id).addEventListener(id === "q" ? "input" : "change", renderJobs));

async function loadJobs() {
  STATE.jobs = (await api("/api/jobs")).jobs;
  renderJobs();
  loadEstimates();
}

async function loadEstimates() {
  const r = await api("/api/estimates").catch(() => ({ online: false, estimates: {} }));
  STATE.estOnline = r.online;
  STATE.est = r.estimates;
  $("btnEstimate").classList.toggle("hidden", !r.online);
  $("estOffline").classList.toggle("hidden", r.online);
  renderJobs();
  return r;
}

// While lookups are running, refresh estimates every 20 s until none are pending.
function pollEstimates() {
  clearTimeout(pollEstimates._t);
  pollEstimates._t = setTimeout(async () => {
    const r = await loadEstimates();
    if (Object.values(r.estimates).some((e) => ["pending", "running"].includes(e.status))) pollEstimates();
  }, 20000);
}

$("btnEstimate").onclick = (e) => busy(e.currentTarget, "Queueing...", async () => {
  const ids = filteredJobs().filter((j) => payOf(j) == null && !STATE.est[j.id]).map((j) => j.id).slice(0, 20);
  if (!ids.length) return toast("Every job shown already has a salary or an estimate.");
  const r = await api("/api/estimates", { method: "POST", body: { ids } });
  ids.forEach((id) => (STATE.est[id] = { status: "pending" }));
  renderJobs();
  pollEstimates();
  toast(`Researching pay for ${r.queued} jobs - about 1-2 min each, results appear as they finish.`, 6000);
});

$("btnCsv").onclick = () => {
  const cols = ["Status", "Title", "Company", "Location", "Mode", "Listed salary", "Est. pay (LPA)", "Experience",
    "Summary", "Your skills", "Missing skills", "Match", "Posted", "Found", "Link"];
  const cell = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const rows = filteredJobs().map((j) => {
    const e = STATE.est[j.id], s = j.summary;
    return [j.status, j.title, j.company, j.location, j.work_mode, j.salary_text,
      e && e.status === "done" && e.max != null ? `${e.min ?? "?"}-${e.max}` : "", s.years,
      s.points.join(" "), s.have.join(", "), s.missing.join(", "), j.score, j.posted_at, j.first_seen, j.url];
  });
  const csv = "\ufeff" + [cols, ...rows].map((r) => r.map(cell).join(",")).join("\r\n");
  const a = Object.assign(document.createElement("a"), {
    href: URL.createObjectURL(new Blob([csv], { type: "text/csv" })), download: `jobs-${today}.csv` });
  a.click();
  URL.revokeObjectURL(a.href);
};

function renderFetchInfo(f) {
  if (!f) { $("fetchInfo").textContent = "Not fetched yet - first fetch runs automatically."; return; }
  const errs = Object.keys(f.errors || {});
  $("fetchInfo").textContent = `Last refreshed ${f.at} · scanned ${f.fetched} postings · ${f.matched} matched · ${f.new} new`
    + (errs.length ? ` · failed: ${errs.join(", ")}` : "") + " · auto-refreshes daily";
}

$("btnFetch").onclick = (e) => busy(e.currentTarget, "Fetching... (1-3 min)", async () => {
  const f = await api("/api/fetch", { method: "POST" });
  renderFetchInfo(f);
  await loadJobs();
  toast(`${f.new} new jobs found`);
});

/* ---------------------------------------------------------------- settings */
const LIST_FIELDS = ["target_roles", "seniority_keywords", "exclude_title_keywords", "allowed_locations",
                     "service_companies", "service_company_keywords"];

function fillSettings(p) {
  const f = $("settingsForm");
  for (const el of f.elements) {
    if (!el.name) continue;
    if (el.name.startsWith("cb_")) el.value = ((p.company_boards || {})[el.name.slice(3)] || []).join("\n");
    else if (LIST_FIELDS.includes(el.name)) el.value = (p[el.name] || []).join("\n");
    else if (el.type === "checkbox") el.checked = !!p[el.name];
    else el.value = p[el.name] ?? "";
  }
}

$("settingsForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const body = { company_boards: {} };
  for (const el of e.target.elements) {
    if (!el.name) continue;
    const lines = () => el.value.split("\n").map((s) => s.trim()).filter(Boolean);
    if (el.name.startsWith("cb_")) body.company_boards[el.name.slice(3)] = lines();
    else if (LIST_FIELDS.includes(el.name)) body[el.name] = lines();
    else if (el.type === "checkbox") body[el.name] = el.checked;
    else if (el.type === "number") body[el.name] = Number(el.value);
    else body[el.name] = el.value.trim();
  }
  const d = await api("/api/profile", { method: "POST", body });
  STATE.profile = d.profile;
  setBackend(d.backend);
  $("settingsSaved").textContent = "Saved. Job filters apply from the next refresh.";
});

/* ---------------------------------------------------------------- init */
(async function init() {
  // A link like http://127.0.0.1:5055/#board opens that tab; otherwise the last one used.
  const hashTab = location.hash.slice(1);
  if (document.querySelector(`.tab[data-tab="${CSS.escape(hashTab)}"]`)) showTab(hashTab);
  else try { const t = localStorage.getItem("tab"); if (t) showTab(t); } catch {}
  const s = await api("/api/state");
  STATE.profile = s.profile;
  $("resume").value = s.resume;
  if (s.resume) $("resumeSaved").textContent = "Saved";
  setBackend(s.backend);
  fillSettings(s.profile);
  renderFetchInfo(s.last_fetch);
  $("searchLinks").innerHTML = s.search_links.map((l) =>
    `<a class="btn small" href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.name)} ↗</a>`).join("");
  await loadJobs();
  // the first automatic fetch runs in the background on startup - poll until it lands
  if (!s.last_fetch) {
    const poll = setInterval(async () => {
      const st = await api("/api/state");
      if (st.last_fetch) { clearInterval(poll); renderFetchInfo(st.last_fetch); loadJobs(); }
    }, 10000);
  }
})();
