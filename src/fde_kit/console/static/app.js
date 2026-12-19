"use strict";

const $ = (id) => document.getElementById(id);
const state = { run: null, workflow: "engagement", token: readToken() };

function readToken() {
  const url = new URL(window.location.href);
  const token = url.searchParams.get("token");
  if (token) {
    sessionStorage.setItem("console_token", token);
    url.searchParams.delete("token");
    window.history.replaceState({}, "", url);
  }
  return sessionStorage.getItem("console_token");
}

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value);
  }
  for (const child of children) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

function banner(message) {
  const node = $("banner");
  if (!message) {
    node.hidden = true;
    node.textContent = "";
    return;
  }
  node.hidden = false;
  node.textContent = message;
}

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json" };
  if (state.token) headers["X-API-Token"] = state.token;
  const response = await fetch(path, { headers, ...options });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    let detail = body.detail || `${response.status} ${response.statusText}`;
    if (response.status === 401 || response.status === 403) {
      detail += " - open the console with ?token=<CONSOLE_API_TOKEN> for remote access";
    }
    throw new Error(detail);
  }
  return response.json();
}

function guard(action) {
  return async (...args) => {
    try {
      banner("");
      await action(...args);
    } catch (error) {
      banner(error.message);
    }
  };
}

function badge(text, kind) {
  return el("span", { class: `badge ${kind || ""}`, text });
}

function renderWorkflows(names) {
  const nav = $("workflows");
  nav.replaceChildren();
  if (!names.includes(state.workflow)) state.workflow = names[0] || "engagement";
  for (const name of names) {
    nav.append(
      el(
        "button",
        {
          class: `tab ${name === state.workflow ? "selected" : ""}`,
          onclick: () => {
            state.workflow = name;
            renderWorkflows(names);
          },
        },
        name,
      ),
    );
  }
  $("run").textContent = `Run ${state.workflow}`;
}

function renderRuns(runs) {
  const list = $("runs");
  list.replaceChildren();
  if (!runs.length) {
    list.append(el("li", { class: "muted", text: "No runs yet." }));
    return;
  }
  for (const run of runs) {
    list.append(
      el(
        "li",
        {},
        el(
          "button",
          {
            class: `run ${state.run && state.run.run_id === run.run_id ? "selected" : ""}`,
            onclick: guard(() => loadRun(run.run_id)),
          },
          el("span", { class: "run-id", text: `${run.run_id} · ${run.workflow}` }),
          el("span", { class: "muted", text: new Date(run.created_at).toLocaleString() }),
          el(
            "span",
            { class: "run-meta" },
            badge(`${run.findings} findings`, "neutral"),
            badge(`${run.review_required} review`, run.review_required ? "warn" : "ok"),
            run.simulated ? badge("offline", "neutral") : null,
          ),
        ),
      ),
    );
  }
}

function renderAdoption(report) {
  const rows = [
    ["Runs", report.runs],
    ["Findings", report.findings],
    ["Review required", report.review_required],
    ["Pending", report.review_pending],
    ["Cost (USD)", Number(report.cost_usd).toFixed(4)],
    ["Workflows", Object.entries(report.workflows).map(([k, v]) => `${k}: ${v}`).join(", ") || "n/a"],
    ["Verdicts", Object.entries(report.verdicts).map(([k, v]) => `${k}: ${v}`).join(", ") || "n/a"],
  ];
  $("adoption").replaceChildren(
    ...rows.map(([name, value]) =>
      el("div", { class: "adoption-row" }, el("span", { text: name }), el("span", { text: value })),
    ),
  );
}

function findingCard(finding, gate) {
  const evidence = finding.citations.map((citation) =>
    el(
      "div",
      { class: "evidence" },
      el("blockquote", { text: citation.quote }),
      el(
        "div",
        { class: "muted small" },
        `${citation.doc_id}${citation.section ? " / " + citation.section : ""}${citation.role && citation.role !== "supporting" ? " (" + citation.role + ")" : ""}`,
      ),
    ),
  );
  const hitl = gate && gate.required
    ? badge(`HITL: ${gate.detail || "required"}`, "warn")
    : badge("auto-clear eligible", "ok");
  return el(
    "article",
    { class: "finding" },
    el("h3", {}, el("span", { class: "mono", text: finding.id }), " ", finding.title),
    el(
      "div",
      { class: "meta" },
      badge(finding.severity, `sev-${finding.severity}`),
      badge(finding.source === "rule" ? `rule: ${finding.rule_id}` : "model", "neutral"),
      badge(`confidence ${finding.confidence == null ? "n/a" : finding.confidence.toFixed(2)}`, "neutral"),
      hitl,
    ),
    finding.summary ? el("p", { text: finding.summary }) : null,
    evidence.length ? el("div", { class: "evidence-list" }, ...evidence) : null,
  );
}

function renderTrace(record) {
  const trace = record.trace || [];
  const node = $("trace");
  node.hidden = trace.length === 0;
  if (!trace.length) return;
  const total = trace.reduce((sum, event) => sum + event.duration_ms, 0);
  $("trace-summary").textContent = `Trace - ${trace.length} steps, ${total.toFixed(1)} ms`;
  $("trace-events").replaceChildren(
    ...trace.map((event) =>
      el(
        "li",
        {},
        el("span", { class: "mono", text: event.step }),
        el("span", { class: "muted", text: `${event.duration_ms} ms` }),
        el("span", { text: event.detail }),
      ),
    ),
  );
}

function renderRun(record) {
  $("run-id").textContent = `${record.run_id} · ${record.metadata.workflow || "engagement"}`;
  $("score").disabled = false;
  renderTrace(record);
  const container = $("findings");
  container.replaceChildren();
  if (!record.findings.length) {
    container.append(el("p", { class: "muted", text: "No findings." }));
    return;
  }
  for (const finding of record.findings) {
    container.append(findingCard(finding, record.gates[finding.id]));
  }
}

function renderScorecard(card) {
  const node = $("scorecard");
  node.hidden = false;
  node.replaceChildren(
    el("h3", { text: `Scorecard - ${card.engagement}` }),
    el(
      "div",
      { class: "metrics" },
      ...Object.entries(card.metrics).map(([name, value]) =>
        el(
          "div",
          { class: "metric" },
          el("span", { class: "metric-name", text: name }),
          el("span", { class: "metric-value", text: value == null ? "n/a" : value.toFixed(3) }),
        ),
      ),
    ),
    ...card.notes.map((note) => el("p", { class: "muted small", text: note })),
  );
}

function renderReviews(items) {
  $("pending").textContent = String(items.length);
  const container = $("reviews");
  container.replaceChildren();
  if (!items.length) {
    container.append(el("p", { class: "muted", text: "Nothing waiting for review." }));
    return;
  }
  for (const item of items) {
    const note = el("input", { placeholder: "note (optional)", autocomplete: "off" });
    const decide = (verdict) =>
      guard(async () => {
        const reviewer = $("reviewer").value.trim();
        if (!reviewer) throw new Error("a reviewer is required");
        await api(`/api/workflows/${encodeURIComponent(state.workflow)}/reviews/${encodeURIComponent(item.finding.id)}`, {
          method: "POST",
          body: JSON.stringify({ verdict, reviewer, note: note.value }),
        });
        await refreshReviews();
      });
    container.append(
      el(
        "article",
        { class: "review" },
        el("h3", { text: item.finding.title }),
        el(
          "div",
          { class: "meta" },
          badge(item.finding.severity, `sev-${item.finding.severity}`),
          badge(`confidence ${item.finding.confidence == null ? "n/a" : item.finding.confidence.toFixed(2)}`, "neutral"),
          badge(item.decision.detail || "review", "warn"),
        ),
        note,
        el(
          "div",
          { class: "actions" },
          el("button", { class: "ok", onclick: () => decide("approved") }, "Approve"),
          el("button", { class: "danger", onclick: () => decide("rejected") }, "Reject"),
          el("button", { onclick: () => decide("needs_info") }, "Needs info"),
        ),
      ),
    );
  }
}

const loadRun = guard(async (runId) => {
  state.run = await api(`/api/runs/${encodeURIComponent(runId)}`);
  $("scorecard").hidden = true;
  renderRun(state.run);
  await refreshRuns();
});

const runAudit = guard(async () => {
  $("run").disabled = true;
  try {
    await api(`/api/workflows/${encodeURIComponent(state.workflow)}/runs`, {
      method: "POST",
      body: JSON.stringify({}),
    });
    await refreshRuns();
    await refreshReviews();
    await refreshAdoption();
  } finally {
    $("run").disabled = false;
  }
});

const showScore = guard(async () => {
  if (!state.run) return;
  renderScorecard(await api(`/api/runs/${encodeURIComponent(state.run.run_id)}/score`));
});

async function refreshRuns() {
  renderRuns(await api("/api/runs"));
}

async function refreshReviews() {
  renderReviews(await api("/api/reviews"));
}

async function refreshAdoption() {
  renderAdoption(await api("/api/adoption"));
}

async function boot() {
  const health = await api("/api/health");
  $("engagement").textContent = health.engagement;
  renderWorkflows(health.workflows);
  $("run").addEventListener("click", runAudit);
  $("score").addEventListener("click", showScore);
  await refreshRuns();
  await refreshReviews();
  await refreshAdoption();
}

guard(boot)();
