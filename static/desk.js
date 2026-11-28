"use strict";
let csrf = "",
  generation = 0,
  evidenceInvoker = null,
  fence = null,
  pendingAction = null;
let sessionReady = Promise.resolve();
let fenceRequest = 0;
let evidenceRequest = 0;
let evidencePending = false;
let contextQueryId = null;
const completionWidgets = [];
function clearSearchContext() {
  generation++;
  contextQueryId = null;
  pendingAction = null;
  for (const widget of completionWidgets) widget.close();
  $("issuer-matches")?.replaceChildren();
  $("results")?.replaceChildren();
  if ($("run")) $("run").disabled = false;
  if ($("dismiss")) $("dismiss").hidden = true;
}
function researchBody(question) {
  return {
    question,
    issuer_ids: [...$("issuers").selectedOptions].map((o) => o.value),
    as_of_utc: $("cutoff").value,
    display_timezone: $("zone").value,
    source_types: [...$("sources").selectedOptions].map((o) => o.value),
  };
}
function completionWidget(fieldId, areaId, load, choose) {
  const field = $(fieldId), area = $(areaId);
  if (!field || !area) return;
  let serial = 0, timer, controller;
  const close = () => {
    serial++;
    clearTimeout(timer);
    controller?.abort();
    area.replaceChildren();
    area.hidden = true;
  };
  completionWidgets.push({close});
  field.setAttribute("aria-controls", areaId);
  field.setAttribute("aria-describedby", fieldId === "question" ? "question-search-help" : "issuer-search-help");
  field.setAttribute("autocomplete", "off");
  field.addEventListener("input", () => {
    close();
    if (field.value.trim().length < 2) return;
    const requestId = serial, access = generation;
    timer = setTimeout(async () => {
      controller = new AbortController();
      try {
        await sessionReady;
        const items = await load(controller.signal);
        if (serial !== requestId || access !== generation || document.activeElement !== field) return;
        for (const item of items) {
          const button = safeBlock(area, "button", item.label);
          button.type = "button";
          button.addEventListener("click", () => {choose(item); close();});
        }
        area.hidden = !items.length;
        if (items.length) announce(items.length + " search suggestions available. Use Alt+Down to choose.");
      } catch (error) {
        if (error.name !== "AbortError" && serial === requestId) close();
      }
    }, 220);
  });
  field.addEventListener("keydown", (event) => {
    if (event.key === "Escape") close();
    if (event.key === "ArrowDown" && event.altKey && !area.hidden) {
      event.preventDefault();
      area.querySelector("button")?.focus();
    }
  });
  area.addEventListener("keydown", (event) => {
    const buttons = [...area.querySelectorAll("button")];
    const index = buttons.indexOf(document.activeElement);
    if (event.key === "Escape") {event.preventDefault(); close(); field.focus();}
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      buttons[(index + (event.key === "ArrowDown" ? 1 : -1) + buttons.length) % buttons.length]?.focus();
    }
  });
  document.addEventListener("focusin", (event) => {
    if (event.target !== field && !area.contains(event.target)) close();
  });
}
async function completionFetch(path, signal, body) {
  const response = await fetch(path, {
    signal, cache: "no-store", method: body ? "POST" : "GET",
    headers: {Accept:"application/json", "Content-Type":"application/json", "X-CSRF-Token":csrf},
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) throw new Error("Suggestions unavailable");
  return response.json();
}
const inspectionReceipts = new Map();
const $ = (id) => document.getElementById(id);
function announce(message) {
  $("live-status").textContent = message;
}
function clearFeedback() {
  $("error-summary").hidden = true;
  for (const field of document.querySelectorAll("[aria-invalid]")) {
    field.removeAttribute("aria-invalid");
    if (field.getAttribute("aria-describedby") === "error-summary")
      field.removeAttribute("aria-describedby");
  }
}
function fail(error) {
  const box = $("error-summary");
  box.hidden = false;
  box.replaceChildren();
  safeBlock(box, "p", error.message || "The request could not be completed.");
  for (const item of error.field_errors || []) {
    const id = {
      question: "question",
      alias: "issuer-alias",
      as_of_utc: "cutoff",
      display_timezone: "zone",
      issuer_ids: "issuers",
      source_types: "sources",
      reason: "return-reason",
    }[item.field];
    const field = id && $(id);
    if (field) {
      field.setAttribute("aria-invalid", "true");
      field.setAttribute("aria-describedby", "error-summary");
    }
    safeBlock(box, "p", item.field + " · " + item.code);
  }
  if (pendingAction) {
    const retry = safeBlock(box, "button", "Retry the same action");
    retry.type = "button";
    retry.addEventListener("click", () => pendingAction());
  }
  box.focus();
}
async function api(path, body, method = "POST", key) {
  const accessGeneration = generation;
  if (body !== undefined && (path !== "/api/v1/session" || method !== "POST"))
    await sessionReady;
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (csrf) headers["X-CSRF-Token"] = csrf;
  if (key) headers["Idempotency-Key"] = key;
  const response = await fetch(path, {
    method: body === undefined ? "GET" : method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store",
  });
  if (!response.ok) {
    let err;
    try {
      err = await response.json();
    } catch {
      err = {
        message: "Service unavailable. Retry when the connection returns.",
      };
    }
    if (response.status < 500) pendingAction = null;
    if (err.error_code === "SENSITIVE_INPUT_REJECTED") {
      for (const item of err.field_errors || []) {
        const field = $({question:"question",alias:"issuer-alias"}[item.field]);
        if (field) {field.value = ""; field.dispatchEvent(new Event("input"));}
      }
    }
    throw err;
  }
  const result = await (response.headers
    .get("content-type")
    ?.includes("text/html")
    ? response.text()
    : response.json());
  if (
    path != "/api/v1/fence" &&
    path != "/api/v1/session" &&
    accessGeneration !== generation
  ) {
    throw {
      error_code: "STALE_PROJECTION",
      message: "Access or workspace state changed. Refresh before continuing.",
      field_errors: [],
    };
  }
  return result;
}
function safeBlock(parent, tag, text) {
  const element = document.createElement(tag);
  element.textContent = text;
  parent.append(element);
  return element;
}
async function openEvidence(id, invoker) {
  const request = ++evidenceRequest;
  evidenceInvoker = invoker;
  evidencePending = true;
  invoker?.setAttribute("aria-busy", "true");
  $("evidence-content").replaceChildren();
  $("evidence-heading").textContent = "Evidence";
  let available = false;
  try {
    const data = await api("/api/v1/passages/" + encodeURIComponent(id));
    if (request !== evidenceRequest) return false;
    const area = $("evidence-content");
    safeBlock(
      area,
      "p",
      data.metadata.publisher_or_form + " · " + data.metadata.locator,
    );
    safeBlock(
      area,
      "p",
      "Available " +
        (data.metadata.verified_available_at || "Unverified") +
        " · observed " +
        (data.metadata.observed_at || "Unknown"),
    );
    if (data.display === "excerpt") {
      safeBlock(area, "blockquote", data.excerpt);
      available = true;
    } else
      safeBlock(
        area,
        "p",
        "Permitted metadata only. Exact content is unavailable under current rights.",
      );
    if (data.cell) safeBlock(area, "pre", JSON.stringify(data.cell, null, 2));
    if (data.metadata.original_url) {
      const link = safeBlock(area, "a", "Open original");
      link.href = data.metadata.original_url;
      link.rel = "noopener noreferrer";
      link.target = "_blank";
    } else
      safeBlock(
        area,
        "p",
        "Original link " + data.metadata.original_state + ".",
      );
  } catch {
    if (request !== evidenceRequest) return false;
    safeBlock(
      $("evidence-content"),
      "p",
      "Evidence is unavailable under current access.",
    );
  } finally {
    if (request === evidenceRequest) evidencePending = false;
    if (request === evidenceRequest || invoker !== evidenceInvoker) invoker?.removeAttribute("aria-busy");
  }
  if (request !== evidenceRequest) return false;
  if (!$("evidence-dialog").open) $("evidence-dialog").showModal();
  $("close-evidence").focus();
  return available;
}
function cancelEvidenceOpening() {
  evidenceRequest++;
  evidencePending = false;
  evidenceInvoker?.removeAttribute("aria-busy");
}
$("close-evidence")?.addEventListener("click", () => {
  cancelEvidenceOpening();
  $("evidence-dialog").close();
});
$("evidence-dialog")?.addEventListener("cancel", cancelEvidenceOpening);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && evidencePending && !$("evidence-dialog").open) {
    cancelEvidenceOpening();
    if (evidenceInvoker?.isConnected) evidenceInvoker.focus();
  }
});
$("evidence-dialog")?.addEventListener("close", () => {
  // A queued close event must not move focus out of a newly opened reader.
  if ($("evidence-dialog").open) return;
  if (evidenceInvoker?.isConnected) evidenceInvoker.focus();
  else $("research-heading")?.focus();
});
$("evidence-dialog")?.addEventListener("keydown", (event) => {
  if (event.key !== "Tab") return;
  const controls = [
    ...event.currentTarget.querySelectorAll(
      'button:not(:disabled),a[href],input:not(:disabled),select:not(:disabled),textarea:not(:disabled),[tabindex="0"]',
    ),
  ].filter((e) => e.getClientRects().length);
  const first = controls[0],
    last = controls.at(-1);
  if (!first) {
    event.preventDefault();
    return;
  }
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first.focus();
  }
});
document.addEventListener("click", (event) => {
  const citation = event.target.closest("[data-evidence]");
  if (citation) openEvidence(citation.dataset.evidence, citation);
});
$("login-form")?.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api("/api/v1/session", {
      username: $("username").value,
      password: $("password").value,
    });
    const brief=new URLSearchParams(location.search).get('brief');
    location.href = "/ui/research"+(/^[a-f0-9]{32}$/.test(brief||'')?'?brief='+brief:'');
  } catch (error) {
    fail(error);
  }
});
if ($("logout"))
  sessionReady = api("/api/v1/session")
    .then((data) => {
      csrf = data.csrf_token;
      const brief=new URLSearchParams(location.search).get('brief');
      if(/^[a-f0-9]{32}$/.test(brief||''))showBrief(brief).catch(fail);
    })
    .catch(fail);
if ($("research-form")) {
  $("question").addEventListener("input", () => {
    const count = Array.from($("question").value).length;
    $("question-count").textContent = count + " / 2,000";
    $("question").setCustomValidity(
      count > 2000 ? "Use 2,000 characters or fewer." : "",
    );
  });
  $("research-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    for (const widget of completionWidgets) widget.close();
    const current = ++generation;
    const key = crypto.randomUUID();
    $("error-summary").hidden = true;
    $("run").disabled = true;
    $("dismiss").hidden = false;
    announce("Searching the selected evidence.");
    const body = researchBody($("question").value);
    if (contextQueryId) body.context_query_id = contextQueryId;
    const perform = async () => {
      const html = await api("/ui/queries", body, "POST", key);
      if (current === generation) {
        clearFeedback();
        $("results").innerHTML = html;
        markNavigation("research-link");
        contextQueryId = $("results").querySelector('[data-query-id]')?.dataset.queryId || null;
        if ($("result-heading")?.textContent.trim() === "Clarify") contextQueryId = null;
        $("result-heading")?.focus();
        $("result-heading")?.closest("article[data-query-id]")?.scrollIntoView({block: "start"});
        announce(
          "Research complete. Inspect the sources before using the result.",
        );
      }
      pendingAction = null;
    };
    pendingAction = () => perform().catch(fail);
    try {
      await perform();
    } catch (error) {
      if (current === generation) {
        fail(error);
        announce(
          "Research could not be completed. Permitted form values are preserved.",
        );
      }
    } finally {
      if (current === generation) {
        $("run").disabled = false;
        $("dismiss").hidden = true;
      }
    }
  });
  $("dismiss").addEventListener("click", () => {
    generation++;
    $("run").disabled = false;
    $("dismiss").hidden = true;
    announce(
      "Pending display dismissed. Completed processing remains recorded.",
    );
  });
  $("research-form").addEventListener("reset", () => {
    clearSearchContext();
    generation++;
    $("results").replaceChildren();
    $("secondary").replaceChildren();
    $("question-count").textContent = "0 / 2,000";
    $("question").setCustomValidity("");
    clearFeedback();
    announce("Research form reset.");
  });
  for (const id of ["issuers", "sources", "cutoff", "zone"])
    $(id).addEventListener("change", clearSearchContext);
  completionWidget("question", "question-suggestions", async (signal) => {
    const data = await completionFetch("/api/v1/search/suggestions", signal, researchBody($("question").value));
    return data.suggestions.map((text) => ({label:text}));
  }, (item) => {
    $("question").value = item.label;
    $("question").dispatchEvent(new Event("input"));
    $("question").focus();
  });
  completionWidget("issuer-alias", "issuer-suggestions", async (signal) => {
    const data = await completionFetch("/api/v1/issuers/resolve?" + new URLSearchParams({alias:$("issuer-alias").value, as_of_utc:$("cutoff").value}), signal);
    return data.candidates.map((candidate) => ({label:candidate.issuer.legal_name + " · " + candidate.issuer.cik + " · Confirm", issuer:candidate.issuer}));
  }, (item) => {
    for (const option of $("issuers").options) option.selected = option.value === item.issuer.issuer_id;
    clearSearchContext();
    announce("Issuer selected: " + item.issuer.legal_name);
    $("question").focus();
  });
}
document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-complete-question]");
  if (!button) return;
  clearSearchContext();
  $("question").value = button.dataset.completeQuestion;
  $("question").dispatchEvent(new Event("input"));
  $("question").focus();
});

function currentBrief() {
  return $("secondary").querySelector(".brief");
}
function expected(brief) {
  return {
    expected_revision_id: brief.dataset.revisionId,
    expected_revision: Number(brief.dataset.revision),
    expected_state: brief.dataset.state,
  };
}
function markNavigation(id) {
  document.querySelectorAll('.workspace-nav [aria-current]').forEach((item) => item.removeAttribute('aria-current'));
  $(id)?.setAttribute('aria-current', 'page');
}
async function showBrief(id) {
  $("secondary").innerHTML = await api("/ui/briefs/" + encodeURIComponent(id));
  if (!$("review-queue")?.hasAttribute("aria-current")) markNavigation("my-briefs");
  $("brief-heading")?.focus();
}
async function mutate(path, body, method = "POST", key = crypto.randomUUID()) {
  const perform = async () => {
    const result = await api(path, body, method, key);
    clearFeedback();
    pendingAction = null;
    return result;
  };
  pendingAction = () =>
    perform()
      .then((result) =>
        result.brief_id ? showBrief(result.brief_id) : showOperations(),
      )
      .catch(fail);
  return perform();
}
async function listBriefs(queue = false) {
  const result = await api(
    queue ? "/api/v1/briefs/review-queue" : "/api/v1/briefs",
  );
  const area = $("secondary");
  area.replaceChildren();
  const heading = safeBlock(area, "h2", queue ? "Review queue" : "My briefs");
  heading.tabIndex = -1;
  heading.focus();
  markNavigation(queue ? "review-queue" : "my-briefs");
  const list = safeBlock(area, "div", "");
  list.className = "brief-list";
  for (const brief of result.items) {
    const row = safeBlock(list, "article", "");
    row.className = "surface brief-list-card";
    row.dataset.briefId = brief.brief_id;
    safeBlock(row, "h3", brief.question);
    const metadata = safeBlock(
      row,
      "p",
      brief.status +
        " · revision " +
        brief.revision +
        " · " +
        brief.cutoff.resolved_utc,
    );
    metadata.className = "brief-list-meta";
    const button = safeBlock(row, "button", "Open internal brief");
    button.className = "secondary";
    button.addEventListener("click", () =>
      showBrief(brief.brief_id).catch(fail),
    );
  }
  if (!result.items.length) safeBlock(area, "p", "No briefs in this view.");
}
async function showOperations() {
  $("secondary").innerHTML = await api("/ui/operations");
  markNavigation("operations");
  $("ops-heading")?.focus();
}
$("my-briefs")?.addEventListener("click", () => listBriefs().catch(fail));
$("review-queue")?.addEventListener("click", () =>
  listBriefs(true).catch(fail),
);
$("operations")?.addEventListener("click", () => showOperations().catch(fail));
$("evaluations")?.addEventListener("click", async () => {
  try {
    const result = await api("/api/v1/evaluations/reports");
    const area = $("secondary");
    area.replaceChildren();
    const heading = safeBlock(area, "h2", "Evaluation evidence");
    heading.tabIndex = -1;
    heading.focus();
    markNavigation("evaluations");
    for (const report of result.reports) {
      const card = safeBlock(area, "section", "");
      card.className = "surface evaluation-card";
      safeBlock(card, "h3", report.gate_id + " · " + report.gate_verdict);
      safeBlock(card, "p", report.mode + " · " + report.report_state);
      for (const m of report.measures) {
        const measure = safeBlock(
          card,
          "p",
          m.metric_id +
            ": " +
            (m.value ?? "Unmeasured") +
            " " +
            m.unit +
            " · " +
            m.verdict,
        );
        measure.className = "metric-row";
      }
    }
    if (!result.reports.length)
      safeBlock(
        area,
        "p",
        "Unmeasured. No evaluation reports have been recorded.",
      );
  } catch (error) {
    fail(error);
  }
});
$("audit")?.addEventListener("click", async () => {
  try {
    const result = await api("/api/v1/audit/events");
    const area = $("secondary");
    area.replaceChildren();
    const heading = safeBlock(area, "h2", "Audit events");
    heading.tabIndex = -1;
    heading.focus();
    markNavigation("audit");
    const events = safeBlock(area, "ol", "");
    events.className = "audit-events";
    for (const event of result.events) {
      const row = safeBlock(events, "li", "");
      safeBlock(row, "strong", event.action + " · " + event.outcome);
      safeBlock(row, "span", event.at + " · " + event.trace_id);
    }
  } catch (error) {
    fail(error);
  }
});
$("logout")?.addEventListener("click", async () => {
  try {
    await api("/api/v1/session", {}, "DELETE");
    location.href = "/";
  } catch (error) {
    fail(error);
  }
});
if ($("logout")) $("logout").disabled = false;

document.addEventListener("click", async (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  try {
    if (button.id === "save-brief") {
      button.disabled = true;
      button.dataset.key ??= crypto.randomUUID();
      const result = await mutate(
        "/api/v1/briefs",
        { query_id: button.dataset.queryId },
        "POST",
        button.dataset.key,
      );
      await showBrief(result.brief_id);
      announce(
        "Internal draft saved. Inspect and explicitly confirm each material claim.",
      );
      return;
    }
    const brief = button.closest(".brief");
    const claim = button.closest("[data-claim-id]");
    if (brief && button.hasAttribute("data-inspect-claim")) {
      const path = `/api/v1/briefs/${brief.dataset.briefId}/revisions/${brief.dataset.revisionId}/claims/${claim.dataset.claimId}`;
      const result = await api(path + "/inspect", {
        evidence_id: button.dataset.evidenceId,
        evidence_hash: claim.dataset.evidenceHash,
      });
      if (await openEvidence(button.dataset.evidenceId, button)) {
        const key = brief.dataset.revisionId + "/" + claim.dataset.claimId;
        const receipts = inspectionReceipts.get(key) || new Map();
        receipts.set(button.dataset.evidenceId, result.inspection_id);
        inspectionReceipts.set(key, receipts);
        if (
          receipts.size ===
          claim.querySelectorAll("[data-inspect-claim]").length
        )
          claim.querySelector("[data-confirm-claim]").disabled = false;
      }
      return;
    }
    if (brief && button.hasAttribute("data-confirm-claim")) {
      const receipts =
        inspectionReceipts.get(
          brief.dataset.revisionId + "/" + claim.dataset.claimId,
        ) || new Map();
      await api(
        `/api/v1/briefs/${brief.dataset.briefId}/revisions/${brief.dataset.revisionId}/claims/${claim.dataset.claimId}/verify`,
        {
          evidence_hash: claim.dataset.evidenceHash,
          inspection_ids: [...receipts.values()],
        },
      );
      await showBrief(brief.dataset.briefId);
      announce("Claim confirmation recorded for this revision.");
      return;
    }
    if (brief && button.hasAttribute("data-submit-brief")) {
      await mutate(
        `/api/v1/briefs/${brief.dataset.briefId}/submit`,
        expected(brief),
      );
      await showBrief(brief.dataset.briefId);
      announce("Revision submitted for supervisor review.");
      return;
    }
    if (brief && button.hasAttribute("data-review-decision")) {
      const body = {
        ...expected(brief),
        decision: button.dataset.reviewDecision,
      };
      if (body.decision === "returned") body.reason = $("return-reason").value;
      await mutate(`/api/v1/briefs/${brief.dataset.briefId}/review`, body);
      await showBrief(brief.dataset.briefId);
      announce("Supervisor decision recorded.");
      return;
    }
    if (brief && button.hasAttribute("data-new-revision")) {
      const query = $("results").querySelector("[data-query-id]");
      const body = expected(brief);
      if (query) body.query_id = query.dataset.queryId;
      await mutate(`/api/v1/briefs/${brief.dataset.briefId}/revisions`, body);
      await showBrief(brief.dataset.briefId);
      announce(
        "New draft revision created. Current claims require fresh confirmation.",
      );
      return;
    }
    if (brief && button.hasAttribute("data-reload-brief")) {
      await showBrief(brief.dataset.briefId);
      return;
    }
    if (brief && button.hasAttribute("data-correct-claim")) {
      const result = await api(
        `/api/v1/briefs/${brief.dataset.briefId}/revisions/${brief.dataset.revisionId}/claims/${claim.dataset.claimId}/correction-options`,
      );
      const area = claim.querySelector(".correction-options");
      area.replaceChildren();
      for (const option of result.items) {
        const choice = safeBlock(area, "button", option.rendered_text);
        choice.className = "secondary";
        choice.addEventListener("click", async () => {
          try {
            await mutate(`/api/v1/briefs/${brief.dataset.briefId}/correct`, {
              ...expected(brief),
              claim_id: claim.dataset.claimId,
              replacement_support_record_id: option.support_record_id,
            });
            await showBrief(brief.dataset.briefId);
            announce("Correction saved as a new revision.");
          } catch (error) {
            fail(error);
          }
        });
      }
      return;
    }
    if (button.id === "pause-synthesis") {
      const panel = $("ops-panel");
      await mutate(
        "/api/v1/ops/synthesis-control",
        {
          expected_version: Number(panel.dataset.version),
          reason: $("pause-reason").value,
        },
        "PUT",
      );
      await showOperations();
      announce("Synthesis paused. Authorized search remains available.");
      return;
    }
    if (button.hasAttribute("data-retry-job")) {
      await mutate("/api/v1/ops/ingest/retry", {
        job_id: button.dataset.retryJob,
        expected_job_version: Number(button.dataset.jobVersion),
      });
      await showOperations();
      announce("Eligible job queued.");
    }
  } catch (error) {
    button.disabled = false;
    fail(error);
  }
});
document.addEventListener("submit", async (event) => {
  if (event.target.id !== "restore-form") return;
  event.preventDefault();
  try {
    const panel = $("ops-panel");
    await mutate("/api/v1/ops/synthesis-restore", {
      expected_version: Number(panel.dataset.version),
      incident_id: panel.dataset.incidentId,
      evidence: {
        reproducer_ref: $("proof-reproducer").value,
        adjacent_boundary_refs: [$("proof-adjacent_boundary").value],
        critical_regression_refs: [$("proof-critical_regression").value],
        rights_check_refs: [$("proof-rights_check").value],
        restored_behavior_ref: $("proof-restored_behavior").value,
      },
    });
    await showOperations();
    announce("Owner restoration recorded for the verified scope.");
  } catch (error) {
    fail(error);
  }
});

async function checkFence() {
  if (!$("logout")) return;
  const request = ++fenceRequest;
  try {
    const current = (await api("/api/v1/fence")).fence;
    if (request !== fenceRequest) return;
    if (fence && fence !== current) {
      clearSearchContext();
      generation++;
      $("results")?.replaceChildren();
      $("secondary")?.replaceChildren();
      $("evidence-content").replaceChildren();
      if ($("evidence-dialog").open) $("evidence-dialog").close();
      inspectionReceipts.clear();
      pendingAction = null;
      if ($("run")) $("run").disabled = false;
      if ($("dismiss")) $("dismiss").hidden = true;
      announce(
        "Access or serving controls changed. Refresh research before continuing.",
      );
    }
    fence = current;
  } catch {
    if (request !== fenceRequest) return;
    clearSearchContext();
    generation++;
    $("results")?.replaceChildren();
    $("secondary")?.replaceChildren();
    $("evidence-content").replaceChildren();
    if ($("evidence-dialog").open) $("evidence-dialog").close();
    announce(
      "Current access could not be verified. Protected views were cleared.",
    );
  }
}
if ($("logout")) {
  checkFence();
  setInterval(checkFence, 2000);
  window.addEventListener("focus", checkFence);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) checkFence();
  });
}

$("resolve-issuer")?.addEventListener("click", async () => {
  try {
    const data = await api(
      "/api/v1/issuers/resolve?" +
        new URLSearchParams({
          alias: $("issuer-alias").value,
          as_of_utc: $("cutoff").value,
        }),
    );
    const area = $("issuer-matches");
    area.replaceChildren();
    safeBlock(
      area,
      "p",
      data.state === "ambiguous"
        ? "Choose a distinct issuer."
        : ["exact", "suggested"].includes(data.state)
          ? "Confirm the matched issuer."
          : data.state === "inactive"
            ? "This alias is inactive at the selected cutoff."
            : "No entitled issuer matched.",
    );
    for (const candidate of data.candidates) {
      const button = safeBlock(
        area,
        "button",
        candidate.issuer.legal_name + " · " + candidate.issuer.cik,
      );
      button.type = "button";
      button.addEventListener("click", () => {
        clearSearchContext();
        for (const option of $("issuers").options)
          option.selected = option.value === candidate.issuer.issuer_id;
        announce("Issuer selected: " + candidate.issuer.legal_name);
        $("question").focus();
      });
    }
  } catch (error) {
    fail(error);
  }
});
