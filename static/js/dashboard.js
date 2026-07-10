/**
 * dashboard.js
 * ─────────────
 * Udbhava AI — Full dashboard interactivity.
 * Handles: panel navigation, blueprint generation, chat, export, history,
 *          score rendering, SWOT, BMC, competitor cards, roadmap timeline,
 *          budget chart, investor pitch, Orchestrate status.
 */
"use strict";

// ── State ──────────────────────────────────────────────────────────────────
const state = {
  currentPanel: "ideaPanel",
  blueprint: null,
  sessionId: null,
  chatHistory: [],
  budgetChart: null,
};

// ── DOM helpers ────────────────────────────────────────────────────────────
const $ = id => document.getElementById(id);
const $$ = sel => document.querySelectorAll(sel);

// ── Toast ──────────────────────────────────────────────────────────────────
function showToast(message, type = "info") {
  const toastEl = $("appToast");
  $("toastMessage").textContent = message;
  toastEl.className = `toast border-0 bg-${type === "error" ? "danger" : type === "success" ? "success" : "primary"} text-white`;
  const toast = bootstrap.Toast.getOrCreateInstance(toastEl, { delay: 3500 });
  toast.show();
}

// ── Panel Navigation ────────────────────────────────────────────────────── 
function switchPanel(panelId) {
  $$(".panel").forEach(p => p.classList.remove("active"));
  $$(".sidebar-link").forEach(l => l.classList.remove("active"));

  const panel = $(panelId);
  if (panel) panel.classList.add("active");

  const link = document.querySelector(`.sidebar-link[data-panel="${panelId}"]`);
  if (link) link.classList.add("active");

  state.currentPanel = panelId;

  // Update topbar title
  const titleMap = {
    ideaPanel: "Idea Input",
    chatPanel: "AI Co-Founder Chat",
    blueprintPanel: "Startup Blueprint",
    marketPanel: "Market Analysis",
    competitorPanel: "Competitor Analysis",
    swotPanel: "SWOT Analysis",
    bmcPanel: "Business Model Canvas",
    techPanel: "Technical Architecture",
    roadmapPanel: "Development Roadmap",
    budgetPanel: "Budget & Financials",
    pitchPanel: "Investor Pitch",
    historyPanel: "Blueprint History",
  };
  $("topbarTitle").textContent = titleMap[panelId] || panelId;

  // Load history on demand
  if (panelId === "historyPanel") loadHistory();

  // Close mobile sidebar
  $("dashSidebar").classList.remove("open");
}

// ── Sidebar toggle (mobile) ─────────────────────────────────────────────── 
$("sidebarToggle").addEventListener("click", () => $("dashSidebar").classList.toggle("open"));
$("sidebarClose").addEventListener("click", () => $("dashSidebar").classList.remove("open"));

// ── Wire up sidebar links ──────────────────────────────────────────────────
$$(".sidebar-link").forEach(link => {
  link.addEventListener("click", e => {
    e.preventDefault();
    switchPanel(link.dataset.panel);
  });
});

// ── Char counter ──────────────────────────────────────────────────────────
$("ideaInput").addEventListener("input", function () {
  $("charCount").textContent = this.value.length;
});

// ── Example idea buttons ───────────────────────────────────────────────────
$$(".example-btn").forEach(btn => {
  btn.addEventListener("click", function () {
    $("ideaInput").value = this.dataset.idea;
    $("charCount").textContent = this.dataset.idea.length;
    $("ideaInput").focus();
  });
});

// ── Clear button ───────────────────────────────────────────────────────────
$("clearBtn").addEventListener("click", () => {
  $("ideaInput").value = "";
  $("charCount").textContent = "0";
});

// ── Generation progress animation ──────────────────────────────────────────
const GEN_STEPS = [
  { id: "step-ceo",    delay: 0,    progress: 15, text: "CEO Agent analysing your idea…" },
  { id: "step-market", delay: 3000, progress: 40, text: "Market Research Agent working…" },
  { id: "step-tech",   delay: 7000, progress: 65, text: "Technical Architect designing system…" },
  { id: "step-biz",    delay: 11000,progress: 85, text: "Business Strategy Agent crafting plan…" },
];

function startProgressAnimation() {
  const overlay = $("generationOverlay");
  overlay.style.display = "flex";

  GEN_STEPS.forEach((step, idx) => {
    setTimeout(() => {
      // Mark previous step done
      if (idx > 0) markStepDone(GEN_STEPS[idx - 1].id);
      markStepRunning(step.id);
      $("genProgress").style.width = step.progress + "%";
      $("genStatusText").textContent = step.text;
    }, step.delay);
  });
}

function markStepRunning(stepId) {
  const el = $(stepId);
  el.classList.add("running");
  $(`${stepId}-status`).innerHTML = `<div class="spinner-border spinner-border-sm text-primary" role="status"></div>`;
}

function markStepDone(stepId) {
  const el = $(stepId);
  el.classList.remove("running");
  el.classList.add("done");
  $(`${stepId}-status`).innerHTML = `<i class="bi bi-check-circle-fill text-success"></i>`;
}

function stopProgressAnimation(success) {
  GEN_STEPS.forEach(s => success ? markStepDone(s.id) : null);
  if (success) {
    $("genProgress").style.width = "100%";
    $("genStatusText").textContent = "Blueprint generated successfully!";
    setTimeout(() => { $("generationOverlay").style.display = "none"; }, 800);
  } else {
    $("generationOverlay").style.display = "none";
  }
  // Reset for next use
  setTimeout(() => {
    GEN_STEPS.forEach(s => {
      const el = $(s.id);
      el.classList.remove("running", "done");
      $(`${s.id}-status`).innerHTML = `<i class="bi bi-clock text-muted"></i>`;
    });
    $("genProgress").style.width = "10%";
  }, 1200);
}

// ── Generate Blueprint ─────────────────────────────────────────────────────
$("generateBtn").addEventListener("click", generateBlueprint);

async function generateBlueprint() {
  const idea = $("ideaInput").value.trim();
  if (!idea || idea.length < 20) {
    showToast("Please describe your startup idea in at least 20 characters.", "error");
    return;
  }

  $("generateBtn").disabled = true;
  startProgressAnimation();

  try {
    const resp = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ idea }),
    });
    const data = await resp.json();

    if (!resp.ok || !data.success) {
      throw new Error(data.error || "Generation failed");
    }

    state.blueprint = data.blueprint;
    state.sessionId = data.session_id;

    stopProgressAnimation(true);
    renderBlueprint(data.blueprint);
    showToast(`Blueprint for "${data.blueprint.startup_name}" is ready!`, "success");

    // Show export buttons & session badge
    $("exportButtons").style.removeProperty("display");
    $("sessionBadge").textContent = `Session: ${state.sessionId.slice(0, 8)}`;
    $("sessionBadge").style.display = "inline";

    // Navigate to blueprint
    setTimeout(() => switchPanel("blueprintPanel"), 200);

  } catch (err) {
    stopProgressAnimation(false);
    showToast("Error: " + err.message, "error");
    console.error(err);
  } finally {
    $("generateBtn").disabled = false;
  }
}

// ── Render Blueprint ───────────────────────────────────────────────────────
function renderBlueprint(bp) {
  renderScores(bp.scores || {});
  renderBlueprintOverview(bp);
  renderMarket(bp);
  renderCompetitors(bp.competitor_analysis || []);
  renderSWOT(bp.swot_analysis || {});
  renderBMC(bp.business_model_canvas || {});
  renderTech(bp);
  renderRoadmap(bp.roadmap || []);
  renderBudget(bp);
  renderPitch(bp);
  renderSources(bp);   // RAG — citations panel
}

// ── Scores ─────────────────────────────────────────────────────────────────
function renderScores(scores) {
  $("scoreOverall").textContent      = scores.overall || "—";
  $("scoreInnovation").textContent   = scores.innovation || "—";
  $("scoreBusiness").textContent     = scores.business_feasibility || "—";
  $("scoreTech").textContent         = scores.technical_feasibility || "—";
  $("scoreMarket").textContent       = scores.market_validation || "—";
  $("scoreScalability").textContent  = scores.scalability || "—";
}

// ── Blueprint Overview ─────────────────────────────────────────────────────
function renderBlueprintOverview(bp) {
  const el = $("blueprintContent");
  el.innerHTML = "";

  const sections = [
    { title: "🚀 Startup Identity",
      content: `
        <h2 class="fw-800 mb-1" style="font-size:1.8rem">${esc(bp.startup_name)}</h2>
        <p class="text-muted mb-2" style="font-size:1rem">${esc(bp.tagline)}</p>
        <p class="mb-0 text-muted small">Idea: ${esc((bp._original_idea || "").slice(0, 150))}…</p>
      `,
    },
    { title: "📋 Executive Summary", content: textBlock(bp.executive_summary) },
    { title: "❗ Problem Statement",  content: textBlock(bp.problem_statement) },
    { title: "💡 Proposed Solution",  content: textBlock(bp.solution) },
    { title: "✨ Value Proposition",  content: textBlock(bp.value_proposition) },
    { title: "🌟 Unique Selling Proposition",
      content: `<p class="mb-0 fw-600 fs-5 text-primary">${esc(bp.usp)}</p>` },
    { title: "🔮 CEO Validation", content: textBlock(bp.ceo_validation) },
    { title: "✅ Actionable Next Steps",
      content: listBlock(bp.next_steps || []) },
    { title: "🔭 Future Scope",
      content: Array.isArray(bp.future_scope) ? listBlock(bp.future_scope) : textBlock(bp.future_scope) },
  ];

  sections.forEach(({ title, content }) => {
    if (!content || content.trim() === "<p></p>") return;
    const div = document.createElement("div");
    div.className = "blueprint-section";
    div.innerHTML = `<h6>${title}</h6>${content}`;
    el.appendChild(div);
  });
}

// ── Market Analysis ────────────────────────────────────────────────────────
function renderMarket(bp) {
  const el = $("marketContent");
  const mo = bp.market_opportunity || {};
  const personas = bp.customer_personas || [];
  const trends = bp.industry_trends || [];
  const channels = bp.customer_acquisition_channels || [];

  el.innerHTML = `
    <!-- Market Opportunity -->
    <div class="row g-3 mb-4">
      ${marketMetric("Total Addressable Market", mo.tam, "bi-globe", "primary")}
      ${marketMetric("Serviceable Addressable Market", mo.sam, "bi-bullseye", "success")}
      ${marketMetric("Serviceable Obtainable Market", mo.som, "bi-geo-alt-fill", "warning")}
      ${marketMetric("Growth Rate (CAGR)", mo.growth_rate, "bi-graph-up-arrow", "info")}
    </div>

    <!-- Target Audience -->
    <div class="blueprint-section mb-4">
      <h6>👥 Target Audience</h6>
      ${textBlock(bp.target_audience)}
    </div>

    <!-- Market Insights -->
    ${bp.market_insights ? `<div class="blueprint-section mb-4"><h6>💡 Market Insights</h6>${textBlock(bp.market_insights)}</div>` : ""}

    <!-- Industry Trends -->
    ${trends.length ? `
    <div class="blueprint-section mb-4">
      <h6>📈 Industry Trends</h6>
      ${listBlock(trends)}
    </div>` : ""}

    <!-- Customer Personas -->
    ${personas.length ? `
    <div class="mb-4">
      <h6 class="fw-700 mb-3">🧑‍🤝‍🧑 Customer Personas</h6>
      <div class="row g-3">
        ${personas.map(p => `
          <div class="col-md-6">
            <div class="blueprint-section h-100">
              <div class="d-flex align-items-center gap-2 mb-2">
                <div class="how-icon" style="width:36px;height:36px;font-size:1rem">
                  <i class="bi bi-person-fill"></i>
                </div>
                <h6 class="mb-0 fw-700">${esc(p.name || "Persona")}</h6>
              </div>
              <p class="text-muted small mb-2">${esc(p.occupation || "")} · ${esc(p.age_range || "")}</p>
              ${p.pain_points ? `<div class="mb-2"><strong class="small">Pain Points:</strong> ${listInline(p.pain_points)}</div>` : ""}
              ${p.goals ? `<div><strong class="small">Goals:</strong> ${listInline(p.goals)}</div>` : ""}
            </div>
          </div>
        `).join("")}
      </div>
    </div>` : ""}

    <!-- Acquisition Channels -->
    ${channels.length ? `
    <div class="blueprint-section">
      <h6>📣 Customer Acquisition Channels</h6>
      <div class="d-flex flex-wrap gap-2 mt-1">
        ${channels.map(c => `<span class="tech-pill">${esc(c)}</span>`).join("")}
      </div>
    </div>` : ""}
  `;
}

function marketMetric(label, value, icon, color) {
  return `
    <div class="col-md-6 col-lg-3">
      <div class="blueprint-section text-center p-3">
        <i class="bi ${icon} fs-3 text-${color} d-block mb-2"></i>
        <div class="fw-700" style="font-size:0.9rem">${esc(label)}</div>
        <div class="text-muted small mt-1">${esc(value || "N/A")}</div>
      </div>
    </div>`;
}

// ── Competitors ────────────────────────────────────────────────────────────
function renderCompetitors(competitors) {
  const el = $("competitorContent");
  if (!competitors.length) {
    el.innerHTML = `<div class="empty-state"><i class="bi bi-trophy fs-1 text-muted"></i><p class="text-muted mt-3">No competitor data available.</p></div>`;
    return;
  }
  el.innerHTML = `
    <div class="row g-3">
      ${competitors.map(c => `
        <div class="col-md-6 col-lg-4">
          <div class="competitor-card h-100">
            <div class="d-flex align-items-start justify-content-between mb-2">
              <h6 class="fw-700 mb-0">${esc(c.name)}</h6>
              <span class="competitor-type-badge ${c.type === 'direct' ? 'bg-danger-subtle text-danger' : 'bg-warning-subtle text-warning'}">
                ${esc(c.type || "indirect")}
              </span>
            </div>
            ${c.market_share ? `<p class="text-muted small mb-2">Market share: <strong>${esc(c.market_share)}</strong></p>` : ""}
            ${c.pricing ? `<p class="text-muted small mb-3">${esc(c.pricing)}</p>` : ""}
            ${c.strengths?.length ? `
              <div class="mb-2">
                <div class="small fw-600 text-success mb-1">✓ Strengths</div>
                ${listBlock(c.strengths, "small")}
              </div>` : ""}
            ${c.weaknesses?.length ? `
              <div class="mb-2">
                <div class="small fw-600 text-danger mb-1">✗ Weaknesses</div>
                ${listBlock(c.weaknesses, "small")}
              </div>` : ""}
            ${c.differentiation ? `
              <div class="mt-3 p-2 rounded" style="background:var(--accent-light)">
                <div class="small fw-600 text-primary">Our Differentiation</div>
                <div class="small text-muted">${esc(c.differentiation)}</div>
              </div>` : ""}
          </div>
        </div>
      `).join("")}
    </div>`;
}

// ── SWOT ───────────────────────────────────────────────────────────────────
function renderSWOT(swot) {
  const el = $("swotContent");
  const { strengths = [], weaknesses = [], opportunities = [], threats = [] } = swot;
  el.innerHTML = `
    <div class="swot-grid">
      <div class="swot-cell swot-s">
        <div class="swot-title text-success">💪 Strengths</div>
        ${listBlock(strengths)}
      </div>
      <div class="swot-cell swot-w">
        <div class="swot-title text-danger">⚠️ Weaknesses</div>
        ${listBlock(weaknesses)}
      </div>
      <div class="swot-cell swot-o">
        <div class="swot-title text-primary">🚀 Opportunities</div>
        ${listBlock(opportunities)}
      </div>
      <div class="swot-cell swot-t">
        <div class="swot-title text-warning">🛡️ Threats</div>
        ${listBlock(threats)}
      </div>
    </div>`;
}

// ── Business Model Canvas ──────────────────────────────────────────────────
function renderBMC(bmc) {
  const el = $("bmcContent");
  const kp   = bmc.key_partners || [];
  const ka   = bmc.key_activities || [];
  const kr   = bmc.key_resources || [];
  const vp   = bmc.value_propositions || [];
  const cr   = bmc.customer_relationships || [];
  const ch   = bmc.channels || [];
  const cs   = bmc.customer_segments || [];
  const cost = bmc.cost_structure || [];
  const rev  = bmc.revenue_streams || [];

  el.innerHTML = `
    <div class="table-responsive">
      <div class="bmc-grid" style="min-width:700px">
        <!-- Row 1 -->
        <div class="bmc-cell">
          <div class="bmc-title">🤝 Key Partners</div>
          <ul class="list-unstyled mb-0">${kp.map(i => `<li>• ${esc(i)}</li>`).join("")}</ul>
        </div>
        <div class="bmc-cell">
          <div class="bmc-title">⚙️ Key Activities</div>
          <ul class="list-unstyled mb-0">${ka.map(i => `<li>• ${esc(i)}</li>`).join("")}</ul>
        </div>
        <div class="bmc-cell" style="grid-row: span 2">
          <div class="bmc-title">💎 Value Propositions</div>
          <ul class="list-unstyled mb-0">${vp.map(i => `<li>• ${esc(i)}</li>`).join("")}</ul>
        </div>
        <div class="bmc-cell">
          <div class="bmc-title">❤️ Customer Relationships</div>
          <ul class="list-unstyled mb-0">${cr.map(i => `<li>• ${esc(i)}</li>`).join("")}</ul>
        </div>
        <div class="bmc-cell" style="grid-row: span 2">
          <div class="bmc-title">👥 Customer Segments</div>
          <ul class="list-unstyled mb-0">${cs.map(i => `<li>• ${esc(i)}</li>`).join("")}</ul>
        </div>
        <!-- Row 2 -->
        <div class="bmc-cell">
          <div class="bmc-title">🔑 Key Resources</div>
          <ul class="list-unstyled mb-0">${kr.map(i => `<li>• ${esc(i)}</li>`).join("")}</ul>
        </div>
        <div class="bmc-cell">
          <div class="bmc-title">📢 Channels</div>
          <ul class="list-unstyled mb-0">${ch.map(i => `<li>• ${esc(i)}</li>`).join("")}</ul>
        </div>
        <!-- Row 3 (full width split) -->
        <div class="bmc-cell" style="grid-column: span 2">
          <div class="bmc-title">💸 Cost Structure</div>
          <ul class="list-unstyled mb-0">${cost.map(i => `<li>• ${esc(i)}</li>`).join("")}</ul>
        </div>
        <div class="bmc-cell" style="grid-column: span 3">
          <div class="bmc-title">💰 Revenue Streams</div>
          <ul class="list-unstyled mb-0">${rev.map(i => `<li>• ${esc(i)}</li>`).join("")}</ul>
        </div>
      </div>
    </div>`;
}

// ── Technical Architecture ─────────────────────────────────────────────────
function renderTech(bp) {
  const el = $("techContent");
  const stack = bp.tech_stack || {};
  const arch  = bp.system_architecture || {};
  const models = bp.ai_models || [];
  const apis  = bp.apis || [];

  const stackSections = Object.entries(stack).map(([category, techs]) => `
    <div class="mb-3">
      <div class="small fw-700 text-muted text-uppercase mb-1">${esc(category)}</div>
      <div>${(Array.isArray(techs) ? techs : [techs]).map(t => `<span class="tech-pill">${esc(t)}</span>`).join("")}</div>
    </div>`).join("");

  const components = (arch.components || []).map(c => `
    <div class="d-flex gap-3 p-3 rounded mb-2" style="background:var(--surface);border:1px solid var(--border)">
      <div class="how-icon" style="width:36px;height:36px;font-size:0.85rem;flex-shrink:0"><i class="bi bi-box-seam-fill"></i></div>
      <div>
        <div class="fw-700 small">${esc(c.name)}</div>
        <div class="text-muted small">${esc(c.responsibility)}</div>
        ${c.technology ? `<span class="tech-pill mt-1">${esc(c.technology)}</span>` : ""}
      </div>
    </div>`).join("");

  el.innerHTML = `
    <!-- Tech Stack -->
    <div class="blueprint-section mb-4">
      <h6>🛠️ Technology Stack</h6>
      ${stackSections || "<p class='text-muted small'>No stack data</p>"}
    </div>

    <!-- AI Models -->
    ${models.length ? `
    <div class="blueprint-section mb-4">
      <h6>🤖 AI Model Recommendations</h6>
      <div class="row g-3">
        ${models.map(m => `
          <div class="col-md-6">
            <div class="p-3 rounded" style="background:var(--surface);border:1px solid var(--border)">
              <div class="fw-700">${esc(m.model_name)}</div>
              <div class="small text-muted">${esc(m.provider)}</div>
              <div class="small mt-1"><strong>Use case:</strong> ${esc(m.use_case)}</div>
              ${m.justification ? `<div class="small text-muted mt-1">${esc(m.justification)}</div>` : ""}
            </div>
          </div>`).join("")}
      </div>
    </div>` : ""}

    <!-- Architecture -->
    <div class="blueprint-section mb-4">
      <h6>⚙️ System Architecture</h6>
      <div class="row g-3">
        <div class="col-md-4">
          <div class="small fw-600 text-muted">Pattern</div>
          <div class="fw-700">${esc(arch.pattern || "N/A")}</div>
        </div>
        <div class="col-md-4">
          <div class="small fw-600 text-muted">Scalability</div>
          <div class="fw-700 small">${esc(arch.scalability_approach || "N/A")}</div>
        </div>
        <div class="col-md-4">
          <div class="small fw-600 text-muted">Security</div>
          <div class="fw-700 small">${esc(arch.security_approach || "N/A")}</div>
        </div>
      </div>
      ${arch.data_flow ? `<div class="mt-3"><div class="small fw-600 text-muted mb-1">Data Flow</div><p class="small text-muted mb-0">${esc(arch.data_flow)}</p></div>` : ""}
    </div>

    <!-- Components -->
    ${components ? `
    <div class="blueprint-section mb-4">
      <h6>🧩 System Components</h6>
      ${components}
    </div>` : ""}

    <!-- APIs -->
    ${apis.length ? `
    <div class="blueprint-section">
      <h6>🔌 APIs & Integrations</h6>
      ${listBlock(apis)}
    </div>` : ""}

    <!-- Deployment -->
    ${bp.deployment_strategy ? `
    <div class="blueprint-section">
      <h6>☁️ Deployment Strategy</h6>
      ${textBlock(bp.deployment_strategy)}
    </div>` : ""}
  `;
}

// ── Roadmap ────────────────────────────────────────────────────────────────
function renderRoadmap(roadmap) {
  const el = $("roadmapContent");
  if (!roadmap.length) {
    el.innerHTML = `<div class="empty-state"><i class="bi bi-calendar fs-1 text-muted"></i><p class="text-muted mt-3">No roadmap data.</p></div>`;
    return;
  }
  el.innerHTML = `
    <div class="roadmap-timeline">
      ${roadmap.map((phase, i) => `
        <div class="roadmap-phase">
          <div class="roadmap-phase-title">${esc(phase.phase)}</div>
          <div class="text-muted small mb-2">
            ⏱ ${esc(phase.duration || "TBD")} · 
            👥 ${esc(phase.team_size || "TBD")}
            ${phase.milestone ? ` · 🎯 ${esc(phase.milestone)}` : ""}
          </div>
          ${phase.deliverables?.length ? `
            <ul class="mb-0">
              ${phase.deliverables.map(d => `<li class="small text-muted">${esc(d)}</li>`).join("")}
            </ul>` : ""}
        </div>`).join("")}
    </div>`;
}

// ── Budget ─────────────────────────────────────────────────────────────────
function renderBudget(bp) {
  const el = $("budgetContent");
  const budget = bp.mvp_budget || {};
  const breakdown = budget.breakdown || {};
  const revenue = bp.revenue_model || {};
  const projections = bp.financial_projections || {};

  // Build chart data from breakdown
  const labels = Object.keys(breakdown).map(k => k.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase()));
  const values = Object.values(breakdown).map(v => {
    const num = parseFloat(String(v).replace(/[^0-9.]/g, ""));
    return isNaN(num) ? 0 : num;
  });

  el.innerHTML = `
    <!-- Budget Summary -->
    <div class="row g-3 mb-4">
      <div class="col-md-4">
        <div class="score-card text-center">
          <div class="score-label">MVP Budget</div>
          <div class="fw-800 fs-4 text-success">${esc(budget.total_estimate || "N/A")}</div>
        </div>
      </div>
      <div class="col-md-4">
        <div class="score-card text-center">
          <div class="score-label">Runway</div>
          <div class="fw-800 fs-4 text-primary">${esc(budget.runway_months || "N/A")}</div>
        </div>
      </div>
      <div class="col-md-4">
        <div class="score-card text-center">
          <div class="score-label">Funding Rec.</div>
          <div class="fw-800 fs-4 text-warning">${esc(bp.funding?.recommendation || "N/A")}</div>
        </div>
      </div>
    </div>

    <div class="row g-4">
      <!-- Breakdown chart -->
      ${values.some(v => v > 0) ? `
      <div class="col-md-5">
        <div class="blueprint-section">
          <h6>💸 Budget Breakdown</h6>
          <div class="budget-chart-wrap">
            <canvas id="budgetChart"></canvas>
          </div>
        </div>
      </div>` : ""}

      <!-- Details -->
      <div class="col-md-7">
        ${Object.keys(breakdown).length ? `
        <div class="blueprint-section mb-3">
          <h6>📊 Budget Line Items</h6>
          ${Object.entries(breakdown).map(([k, v]) => `
            <div class="d-flex justify-content-between align-items-center py-2 border-bottom" style="border-color:var(--border)!important">
              <span class="small">${esc(k.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase()))}</span>
              <span class="fw-600 small">${esc(String(v))}</span>
            </div>`).join("")}
        </div>` : ""}

        ${Object.keys(projections).length ? `
        <div class="blueprint-section">
          <h6>📈 Financial Projections</h6>
          ${Object.entries(projections).map(([y, v]) => `
            <div class="mb-2">
              <div class="small fw-600">${esc(y.toUpperCase())}</div>
              <div class="text-muted small">${esc(String(v))}</div>
            </div>`).join("")}
        </div>` : ""}

        <!-- Revenue Model -->
        <div class="blueprint-section mt-3">
          <h6>💰 Revenue Model</h6>
          <div class="fw-700">${esc(revenue.primary || "N/A")}</div>
          ${revenue.secondary?.length ? `<ul class="small text-muted mt-2">${revenue.secondary.map(s => `<li>${esc(s)}</li>`).join("")}</ul>` : ""}
          ${revenue.unit_economics ? `
          <div class="row g-2 mt-2">
            ${Object.entries(revenue.unit_economics).map(([k, v]) => `
              <div class="col-6 col-md-3">
                <div class="text-center p-2 rounded" style="background:var(--surface)">
                  <div class="small text-muted">${esc(k.toUpperCase().replace(/_/g, " "))}</div>
                  <div class="fw-700 small">${esc(String(v))}</div>
                </div>
              </div>`).join("")}
          </div>` : ""}
        </div>
      </div>
    </div>

    <!-- Pricing -->
    ${bp.pricing_strategy?.tiers?.length ? `
    <div class="blueprint-section mt-4">
      <h6>💵 Pricing Strategy</h6>
      <p class="text-muted small mb-3">${esc(bp.pricing_strategy.model || "")} — ${esc(bp.pricing_strategy.rationale || "")}</p>
      <div class="row g-3">
        ${bp.pricing_strategy.tiers.map(t => `
          <div class="col-md-4">
            <div class="text-center p-3 rounded" style="background:var(--surface);border:1px solid var(--border)">
              <div class="fw-800 fs-5">${esc(t.tier)}</div>
              <div class="text-primary fw-700 fs-4 mb-2">${esc(t.price)}</div>
              <ul class="list-unstyled text-muted small">
                ${(t.features || []).map(f => `<li>✓ ${esc(f)}</li>`).join("")}
              </ul>
            </div>
          </div>`).join("")}
      </div>
    </div>` : ""}
  `;

  // Render chart after DOM insertion
  if (values.some(v => v > 0)) {
    setTimeout(() => renderBudgetChart(labels, values), 100);
  }
}

function renderBudgetChart(labels, values) {
  const canvas = document.getElementById("budgetChart");
  if (!canvas) return;
  if (state.budgetChart) { state.budgetChart.destroy(); }
  const isDark = document.documentElement.getAttribute("data-bs-theme") === "dark";
  const colors = ["#3b82d4","#7c5cd8","#22c55e","#f59e0b","#ef4444","#06b6d4","#8b5cf6","#f97316"];
  state.budgetChart = new Chart(canvas, {
    type: "doughnut",
    data: {
      labels,
      datasets: [{
        data: values,
        backgroundColor: colors.slice(0, values.length),
        borderWidth: 2,
        borderColor: isDark ? "#161b22" : "#ffffff",
      }]
    },
    options: {
      responsive: true,
      plugins: {
        legend: {
          position: "bottom",
          labels: { color: isDark ? "#8b949e" : "#57606a", font: { size: 11 }, boxWidth: 12 }
        }
      }
    }
  });
}

// ── Investor Pitch ─────────────────────────────────────────────────────────
function renderPitch(bp) {
  const el = $("pitchContent");
  const pitch = bp.investor_pitch || "";
  const funding = bp.funding || {};
  const risks = bp.risks || [];
  const gtm = bp.go_to_market || {};

  el.innerHTML = `
    <!-- Elevator Pitch -->
    <div class="pitch-card mb-4">
      <h5 class="fw-700 mb-3 text-primary"><i class="bi bi-megaphone-fill me-2"></i>Elevator Pitch</h5>
      ${pitch ? pitch.split("\n\n").map(para => `<p>${esc(para)}</p>`).join("") : "<p class='text-muted'>No pitch data available.</p>"}
    </div>

    <!-- Funding Details -->
    ${Object.keys(funding).length ? `
    <div class="blueprint-section mb-4">
      <h6>🤝 Funding Strategy</h6>
      <div class="row g-3">
        <div class="col-md-6">
          <div class="small fw-600 text-muted">Recommendation</div>
          <div class="fw-700">${esc(funding.recommendation || "N/A")}</div>
        </div>
        <div class="col-md-6">
          <div class="small fw-600 text-muted">Target Raise</div>
          <div class="fw-700 text-success">${esc(funding.target_raise || "N/A")}</div>
        </div>
      </div>
      ${funding.use_of_funds ? `
      <div class="mt-3">
        <div class="small fw-600 text-muted mb-2">Use of Funds</div>
        ${Object.entries(funding.use_of_funds).map(([k, v]) => `
          <div class="d-flex justify-content-between align-items-center mb-2">
            <span class="small">${esc(k.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase()))}</span>
            <div class="d-flex align-items-center gap-2">
              <div class="progress" style="width:100px">
                <div class="progress-bar bg-primary" style="width:${parseFloat(String(v)) || 20}%"></div>
              </div>
              <span class="small fw-600">${esc(String(v))}</span>
            </div>
          </div>`).join("")}
      </div>` : ""}
      ${funding.funding_milestones?.length ? `
      <div class="mt-3">
        <div class="small fw-600 text-muted mb-1">Milestones</div>
        ${listBlock(funding.funding_milestones)}
      </div>` : ""}
    </div>` : ""}

    <!-- Go-To-Market -->
    ${Object.keys(gtm).length ? `
    <div class="blueprint-section mb-4">
      <h6>📣 Go-To-Market Strategy</h6>
      ${gtm.launch_strategy ? `<p class="text-muted small">${esc(gtm.launch_strategy)}</p>` : ""}
      ${["phase_1","phase_2","phase_3"].map(p => gtm[p] ? `
        <div class="mb-2">
          <span class="fw-600 small text-primary">${p.replace("_", " ").toUpperCase()}: </span>
          <span class="text-muted small">${esc(gtm[p])}</span>
        </div>` : "").join("")}
    </div>` : ""}

    <!-- Risk Analysis -->
    ${risks.length ? `
    <div class="blueprint-section">
      <h6>⚠️ Risk Register</h6>
      <div class="d-flex flex-column gap-3">
        ${risks.map(r => `
          <div class="p-3 rounded risk-${(r.severity || "medium").toLowerCase()}" style="border-radius:var(--radius-sm)">
            <div class="d-flex align-items-start justify-content-between gap-2 mb-1">
              <span class="fw-700 small">${esc(r.risk || "Risk")}</span>
              <span class="badge rounded-pill ${r.severity === "high" ? "bg-danger" : r.severity === "medium" ? "bg-warning text-dark" : "bg-success"}">
                ${esc(r.severity || "medium")}
              </span>
            </div>
            ${r.mitigation ? `<div class="small text-muted">🛡️ ${esc(r.mitigation)}</div>` : ""}
          </div>`).join("")}
      </div>
    </div>` : ""}
  `;
}

// ── Chat ───────────────────────────────────────────────────────────────────
$("chatSendBtn").addEventListener("click", sendChat);
$("chatInput").addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendChat(); }
});

$$(".chat-suggest").forEach(btn => {
  btn.addEventListener("click", function () {
    $("chatInput").value = this.dataset.msg;
    sendChat();
  });
});

async function sendChat() {
  const input = $("chatInput");
  const message = input.value.trim();
  if (!message) return;

  input.value = "";
  appendChatMessage("user", message);
  state.chatHistory.push({ role: "user", content: message });

  $("chatSendBtn").disabled = true;
  const thinkingId = appendChatMessage("assistant", "…", true);

  try {
    const resp = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, history: state.chatHistory.slice(-10) }),
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || "Chat failed");

    removeChatMessage(thinkingId);
    appendChatMessage("assistant", data.response);
    state.chatHistory.push({ role: "assistant", content: data.response });

    // Show chat badge
    $("chatBadge").style.display = "inline";
  } catch (err) {
    removeChatMessage(thinkingId);
    appendChatMessage("assistant", `Error: ${err.message}`);
  } finally {
    $("chatSendBtn").disabled = false;
  }
}

let _chatMsgId = 0;
function appendChatMessage(role, content, isThinking = false) {
  const id = `chat-${++_chatMsgId}`;
  const container = $("chatMessages");
  const now = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

  const div = document.createElement("div");
  div.className = `chat-message ${role}`;
  div.id = id;
  div.innerHTML = `
    <div class="chat-avatar">
      ${role === "user" ? '<i class="bi bi-person-fill"></i>' : '<i class="bi bi-cpu-fill"></i>'}
    </div>
    <div class="chat-bubble">
      ${isThinking
        ? `<div class="d-flex gap-1 align-items-center"><div class="spinner-border spinner-border-sm text-primary" role="status"></div><span class="text-muted small ms-1">Thinking…</span></div>`
        : `<p class="mb-0" style="white-space:pre-wrap">${esc(content)}</p>`}
      <div class="chat-time">${now}</div>
    </div>`;
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
  return id;
}

function removeChatMessage(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

// ── Export ─────────────────────────────────────────────────────────────────
$("exportMdBtn").addEventListener("click", () => exportFile("markdown"));
$("exportPdfBtn").addEventListener("click", () => exportFile("pdf"));

function exportFile(type) {
  if (!state.sessionId) { showToast("No blueprint to export.", "error"); return; }
  window.open(`/api/export/${type}/${state.sessionId}`, "_blank");
}

// ── History ─────────────────────────────────────────────────────────────────
async function loadHistory() {
  const el = $("historyContent");
  el.innerHTML = `<div class="text-center py-4"><div class="spinner-border text-primary" role="status"></div></div>`;

  try {
    const resp = await fetch("/api/history");
    const data = await resp.json();
    const items = data.history || [];

    if (!items.length) {
      el.innerHTML = `<div class="empty-state"><i class="bi bi-clock-history fs-1 text-muted"></i><p class="text-muted mt-3">No blueprints generated yet.</p></div>`;
      return;
    }

    el.innerHTML = `<div class="d-flex flex-column gap-3">
      ${items.map(h => `
        <div class="history-card" data-session="${esc(h.id)}">
          <div class="d-flex align-items-start justify-content-between gap-2">
            <div>
              <div class="fw-700">${esc(h.startup_name)}</div>
              <div class="text-muted small">${esc(h.tagline)}</div>
              <div class="text-muted small mt-1">${esc(h.idea.slice(0, 100))}…</div>
            </div>
            <div class="text-end">
              <div class="score-value text-primary" style="font-size:1.5rem">${h.overall_score}</div>
              <div class="score-sub">/ 10</div>
            </div>
          </div>
          <div class="text-muted small mt-2">${new Date(h.generated_at).toLocaleString()}</div>
        </div>
      `).join("")}
    </div>`;

    // Wire up history card clicks
    el.querySelectorAll(".history-card").forEach(card => {
      card.addEventListener("click", async function () {
        const sid = this.dataset.session;
        const resp = await fetch(`/api/history/${sid}`);
        const data = await resp.json();
        if (data.blueprint) {
          state.blueprint = data.blueprint;
          state.sessionId = sid;
          renderBlueprint(data.blueprint);
          $("exportButtons").style.removeProperty("display");
          switchPanel("blueprintPanel");
          showToast("Blueprint loaded!", "success");
        }
      });
    });

  } catch (err) {
    el.innerHTML = `<div class="alert alert-danger">Failed to load history: ${err.message}</div>`;
  }
}

// ── Orchestrate Status ─────────────────────────────────────────────────────
async function checkOrchestrateStatus() {
  try {
    const resp = await fetch("/api/orchestrate/status");
    const data = await resp.json();
    const dot  = $("orchDot");
    const text = $("orchStatusText");

    if (data.orchestrate_enabled === false) {
      dot.className = "status-dot disabled";
      text.textContent = "Disabled (fallback)";
    } else if (data.status === "healthy") {
      dot.className = "status-dot online";
      text.textContent = "Connected";
    } else {
      dot.className = "status-dot offline";
      text.textContent = data.status || "Unreachable";
    }
  } catch {
    $("orchDot").className = "status-dot offline";
    $("orchStatusText").textContent = "Offline";
  }
}

// ── Utilities ──────────────────────────────────────────────────────────────
function esc(str) {
  if (str == null) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

function textBlock(text) {
  if (!text) return "";
  return `<p class="text-muted mb-0" style="line-height:1.8">${esc(String(text))}</p>`;
}

function listBlock(items, sizeClass = "") {
  if (!items || !items.length) return "";
  return `<ul class="mb-0 ${sizeClass}">
    ${items.map(i => `<li class="text-muted mb-1">${esc(typeof i === "object" ? JSON.stringify(i) : String(i))}</li>`).join("")}
  </ul>`;
}

function listInline(items) {
  return items.map(i => `<span class="tech-pill">${esc(i)}</span>`).join(" ");
}

// ── Init ───────────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", function () {
  checkOrchestrateStatus();
  // Poll status every 30s
  setInterval(checkOrchestrateStatus, 30000);
  // Auto-resize chat input
  $("chatInput").addEventListener("input", function () {
    this.style.height = "auto";
    this.style.height = Math.min(this.scrollHeight, 120) + "px";
  });
});

// ═══════════════════════════════════════════════════════════════════════════════
// RAG — Knowledge Base, Sources, Web Search
// Appended to dashboard.js
// ═══════════════════════════════════════════════════════════════════════════════

// ── KB Status check ────────────────────────────────────────────────────────────
async function checkKbStatus() {
  try {
    const resp = await fetch("/api/kb/status");
    const data = await resp.json();
    const dot  = $("kbDot");
    const text = $("kbStatusText");
    const badge = $("kbCountBadge");

    if (data.enabled) {
      dot.className = "status-dot online";
      text.textContent = `${data.total_docs} docs · ${data.total_chunks} chunks`;
      if (badge) badge.textContent = data.total_docs;
    } else {
      dot.className = "status-dot disabled";
      text.textContent = "Unavailable";
    }
  } catch {
    const dot = $("kbDot");
    if (dot) { dot.className = "status-dot offline"; $("kbStatusText").textContent = "Error"; }
  }
}

// ── Load KB documents list ─────────────────────────────────────────────────────
async function loadKbDocuments() {
  const el = $("kbDocList");
  if (!el) return;
  el.innerHTML = `<div class="text-center py-3"><div class="spinner-border spinner-border-sm text-primary" role="status"></div></div>`;
  try {
    const resp = await fetch("/api/kb/documents");
    const data = await resp.json();
    const docs = data.documents || [];

    $("kbTotalBadge").textContent = `${docs.length} docs · ${data.total_chunks} chunks`;
    $("kbCountBadge").textContent = docs.length;

    if (!docs.length) {
      el.innerHTML = `<p class="text-muted text-center py-3 small">No documents yet. Add documents or use Re-seed.</p>`;
      return;
    }

    const catColors = {
      market: "success", technical: "info", methodology: "primary",
      funding: "warning", policy: "danger", strategy: "secondary", general: "secondary"
    };

    el.innerHTML = `<div class="d-flex flex-column gap-2">
      ${docs.map(d => `
        <div class="d-flex align-items-center justify-content-between p-3 rounded"
             style="background:var(--surface);border:1px solid var(--border)">
          <div class="flex-1 me-2">
            <div class="fw-600 small">${esc(d.source)}</div>
            <span class="badge bg-${catColors[d.category] || 'secondary'}-subtle
                         text-${catColors[d.category] || 'secondary'}"
                  style="font-size:10px">${esc(d.category)}</span>
          </div>
          <button class="btn btn-xs btn-outline-danger kb-delete-btn flex-shrink-0"
                  data-id="${esc(d.root_id)}" title="Delete">
            <i class="bi bi-trash3"></i>
          </button>
        </div>`).join("")}
    </div>`;

    // Wire delete buttons
    el.querySelectorAll(".kb-delete-btn").forEach(btn => {
      btn.addEventListener("click", async function () {
        if (!confirm("Delete this document from the knowledge base?")) return;
        try {
          const r = await fetch(`/api/kb/documents/${this.dataset.id}`, { method: "DELETE" });
          const d = await r.json();
          showToast(`Deleted ${d.chunks_deleted} chunks.`, "success");
          loadKbDocuments();
          checkKbStatus();
        } catch (err) { showToast("Delete failed: " + err.message, "error"); }
      });
    });

  } catch (err) {
    el.innerHTML = `<div class="alert alert-danger small">Failed to load: ${err.message}</div>`;
  }
}

// ── Add document to KB ─────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded", function () {

  // Load KB docs when panel is opened
  const origSwitch = window._origSwitchPanel || null;

  // Add document form
  const kbAddBtn = $("kbAddBtn");
  if (kbAddBtn) {
    kbAddBtn.addEventListener("click", async function () {
      const source   = $("kbSource").value.trim() || "Manual Entry";
      const category = $("kbCategory").value;
      const text     = $("kbText").value.trim();
      const fileInput = $("kbFile");

      if (!text && (!fileInput || !fileInput.files.length)) {
        showToast("Please enter document text or upload a file.", "error");
        return;
      }

      kbAddBtn.disabled = true;
      kbAddBtn.innerHTML = `<div class="spinner-border spinner-border-sm me-1"></div>Adding…`;

      try {
        let resp;
        if (fileInput && fileInput.files.length) {
          const form = new FormData();
          form.append("file", fileInput.files[0]);
          form.append("source", source);
          form.append("category", category);
          resp = await fetch("/api/kb/documents", { method: "POST", body: form });
        } else {
          resp = await fetch("/api/kb/documents", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text, source, category }),
          });
        }
        const data = await resp.json();
        if (!resp.ok) throw new Error(data.error || "Failed");
        showToast(`"${source}" added — ${data.chunks} chunks indexed.`, "success");
        $("kbSource").value = "";
        $("kbText").value   = "";
        if (fileInput) fileInput.value = "";
        loadKbDocuments();
        checkKbStatus();
      } catch (err) {
        showToast("Error: " + err.message, "error");
      } finally {
        kbAddBtn.disabled = false;
        kbAddBtn.innerHTML = `<i class="bi bi-upload me-1"></i>Add to Knowledge Base`;
      }
    });
  }

  // Re-seed button
  const seedBtn = $("seedKbBtn");
  if (seedBtn) {
    seedBtn.addEventListener("click", async function () {
      if (!confirm("Re-seed all built-in startup documents? Existing documents will not be removed.")) return;
      seedBtn.disabled = true;
      seedBtn.innerHTML = `<div class="spinner-border spinner-border-sm me-1"></div>Seeding…`;
      try {
        const resp = await fetch("/api/kb/seed", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ force: true }),
        });
        const data = await resp.json();
        showToast(`Seeded ${data.documents_added} documents. Total chunks: ${data.total_chunks}`, "success");
        loadKbDocuments();
        checkKbStatus();
      } catch (err) {
        showToast("Seed failed: " + err.message, "error");
      } finally {
        seedBtn.disabled = false;
        seedBtn.innerHTML = `<i class="bi bi-arrow-repeat me-1"></i>Re-seed Built-in Docs`;
      }
    });
  }

  // Load KB when panel first opened
  document.querySelectorAll('.sidebar-link[data-panel="kbPanel"]').forEach(link => {
    link.addEventListener("click", () => loadKbDocuments());
  });

  // ── Sources & References ────────────────────────────────────────────────────
  // This is called by renderBlueprint — see renderSources() below

  // ── Live Web Search ─────────────────────────────────────────────────────────
  const wsBtnEl  = $("webSearchBtn");
  const wsInput  = $("webSearchInput");
  const wsResult = $("webSearchResults");

  if (wsBtnEl) {
    wsBtnEl.addEventListener("click", performWebSearch);
  }
  if (wsInput) {
    wsInput.addEventListener("keydown", e => {
      if (e.key === "Enter") performWebSearch();
    });
  }
  $$(".wsug").forEach(btn => {
    btn.addEventListener("click", function () {
      if (wsInput) wsInput.value = this.dataset.q;
      performWebSearch();
    });
  });

  // Initial KB status check
  checkKbStatus();
  setInterval(checkKbStatus, 60000);
  loadKbDocuments();
});

async function performWebSearch() {
  const input  = $("webSearchInput");
  const result = $("webSearchResults");
  const btn    = $("webSearchBtn");
  const query  = input ? input.value.trim() : "";
  if (!query) { showToast("Enter a search query.", "error"); return; }

  btn.disabled = true;
  result.innerHTML = `<div class="text-center py-4"><div class="spinner-border text-info" role="status"></div><p class="text-muted small mt-2">Searching the web…</p></div>`;

  try {
    const resp = await fetch("/api/websearch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, max_results: 8 }),
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || "Search failed");
    renderWebResults(data.results || [], query, result);
  } catch (err) {
    result.innerHTML = `<div class="alert alert-danger small">Search error: ${esc(err.message)}</div>`;
  } finally {
    btn.disabled = false;
  }
}

function renderWebResults(results, query, container) {
  if (!results.length) {
    container.innerHTML = `<div class="empty-state"><p class="text-muted">No results found for "${esc(query)}".</p></div>`;
    return;
  }
  container.innerHTML = `
    <div class="mb-3"><small class="text-muted">${results.length} results for "<strong>${esc(query)}</strong>"</small></div>
    <div class="d-flex flex-column gap-3">
      ${results.map(r => `
        <div class="web-result-card ${r.trusted ? 'trusted' : ''}">
          <div class="d-flex align-items-start justify-content-between gap-2 mb-1">
            <div class="fw-600 small">${esc(r.title || r.source)}</div>
            ${r.trusted ? `<span class="badge bg-success-subtle text-success" style="font-size:10px;white-space:nowrap">✓ Trusted</span>` : ""}
          </div>
          <div class="text-muted small mb-2">${esc(r.snippet || "")}</div>
          <div class="d-flex align-items-center gap-2">
            <span class="tech-pill" style="font-size:10px">${esc(r.source)}</span>
            <a href="${esc(r.url)}" target="_blank" rel="noopener"
               class="text-primary small" style="font-size:11px">
              <i class="bi bi-box-arrow-up-right me-1"></i>Open
            </a>
          </div>
        </div>`).join("")}
    </div>`;
}

// ── Sources & References rendering ────────────────────────────────────────────
function renderSources(blueprint) {
  const el       = $("sourcesContent");
  const refs     = blueprint.references || [];
  const kbCount  = blueprint.kb_document_count || 0;
  const ragFlag  = blueprint._rag_enabled ? "Yes" : "No";

  if (!refs.length) {
    el.innerHTML = `<div class="empty-state"><i class="bi bi-journals fs-1 text-muted"></i><p class="text-muted mt-3">No source references for this blueprint.</p></div>`;
    return;
  }

  const kbRefs  = refs.filter(r => r.type === "knowledge_base");
  const webRefs = refs.filter(r => r.type === "web_search");

  el.innerHTML = `
    <!-- Stats row -->
    <div class="row g-3 mb-4">
      <div class="col-md-3">
        <div class="score-card text-center">
          <div class="score-label">Total Sources</div>
          <div class="fw-800 fs-3 text-primary">${refs.length}</div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="score-card text-center">
          <div class="score-label">KB Documents</div>
          <div class="fw-800 fs-3 text-success">${kbRefs.length}</div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="score-card text-center">
          <div class="score-label">Web Sources</div>
          <div class="fw-800 fs-3 text-info">${webRefs.length}</div>
        </div>
      </div>
      <div class="col-md-3">
        <div class="score-card text-center">
          <div class="score-label">KB Loaded</div>
          <div class="fw-800 fs-3 text-warning">${kbCount}</div>
        </div>
      </div>
    </div>

    <!-- RAG info banner -->
    <div class="mb-4 p-3 rounded" style="background:rgba(59,130,212,.08);border:1px solid rgba(59,130,212,.2)">
      <div class="d-flex align-items-center gap-2 mb-1">
        <i class="bi bi-info-circle-fill text-primary"></i>
        <span class="fw-600 small">RAG Source Transparency</span>
      </div>
      <p class="text-muted small mb-0">
        Every recommendation in this blueprint was grounded in retrieved evidence.
        <strong>[KB]</strong> = Knowledge Base · <strong>[WEB]</strong> = Live Web Search · <strong>[AI]</strong> = AI-generated estimate.
        RAG Active: <strong>${ragFlag}</strong>
      </p>
    </div>

    <!-- KB Sources -->
    ${kbRefs.length ? `
    <div class="blueprint-section mb-4">
      <h6>📚 Knowledge Base Sources</h6>
      <div class="d-flex flex-column gap-2">
        ${kbRefs.map((r, i) => `
          <div class="d-flex align-items-center justify-content-between p-2 rounded"
               style="background:var(--surface);border:1px solid var(--border)">
            <div>
              <span class="badge bg-success-subtle text-success me-2" style="font-size:10px">[KB]</span>
              <span class="small fw-600">${esc(r.title || r.source || "Document")}</span>
              <span class="badge bg-secondary-subtle text-secondary ms-2" style="font-size:9px">${esc(r.category || "general")}</span>
            </div>
            ${r.score !== undefined ? `<span class="small text-muted">${(r.score * 100).toFixed(0)}% match</span>` : ""}
          </div>`).join("")}
      </div>
    </div>` : ""}

    <!-- Web Sources -->
    ${webRefs.length ? `
    <div class="blueprint-section">
      <h6>🌐 Live Web Sources</h6>
      <div class="d-flex flex-column gap-2">
        ${webRefs.map((r, i) => `
          <div class="d-flex align-items-start justify-content-between p-2 rounded"
               style="background:var(--surface);border:1px solid var(--border)">
            <div class="flex-1 me-2">
              <div class="d-flex align-items-center gap-2 mb-1">
                <span class="badge bg-info-subtle text-info" style="font-size:10px">[WEB]</span>
                ${r.trusted ? `<span class="badge bg-success-subtle text-success" style="font-size:9px">✓ Trusted</span>` : ""}
                <span class="small fw-600">${esc(r.title || "Web Source")}</span>
              </div>
              ${r.url ? `<a href="${esc(r.url)}" target="_blank" rel="noopener"
                           class="text-primary" style="font-size:11px">
                           <i class="bi bi-box-arrow-up-right me-1"></i>${esc(r.url.slice(0,70))}…
                         </a>` : ""}
            </div>
          </div>`).join("")}
      </div>
    </div>` : ""}
  `;
}
