"use strict";

const $ = (id) => document.getElementById(id);
const state = { run: null };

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
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `${response.status} ${response.statusText}`);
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
          el("span", { class: "run-id", text: run.run_id }),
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

function renderRun(record) {
  $("run-id").textContent = record.run_id;
  $("score").disabled = false;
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
        await api(`/api/reviews/${encodeURIComponent(item.finding.id)}`, {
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
    await api("/api/runs", { method: "POST", body: JSON.stringify({}) });
    await refreshRuns();
    await refreshReviews();
  } finally {
    $("run").disabled = false;
  }
});

const showScore = guard(async () => {
  if (!state.run) return;
  renderScorecard(await api(`/api/runs/${encodeURIComponent(state.run.run_id)}/score`));
});

async function refreshRuns() {
  const runs = await api("/api/runs");
  renderRuns(runs);
  if (state.run) {
    const current = runs.find((run) => run.run_id === state.run.run_id);
    if (current) renderRun(state.run);
  }
}

async function refreshReviews() {
  renderReviews(await api("/api/reviews"));
}

async function boot() {
  const health = await api("/api/health");
  $("engagement").textContent = health.engagement;
  $("run").addEventListener("click", runAudit);
  $("score").addEventListener("click", showScore);
  await refreshRuns();
  await refreshReviews();
}

guard(boot)();
