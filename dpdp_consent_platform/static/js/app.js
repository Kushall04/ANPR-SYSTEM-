async function api(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || "Request failed");
  return data;
}

function formatDate(value) {
  if (!value) return "-";
  return new Date(value).toLocaleString();
}

function showBox(el, text, ok = true) {
  el.classList.remove("hidden");
  el.style.borderColor = ok ? "#2dd4a8" : "#ff6b6b";
  el.textContent = text;
}

function initConsentPortal() {
  const form = document.getElementById("consent-form");
  const result = document.getElementById("form-result");
  const purposeSelect = document.getElementById("purpose-select");
  const legalNotice = document.getElementById("legal-notice");
  const btnGenerate = document.getElementById("btn-generate-notice");

  async function loadTemplate() {
    const purpose = purposeSelect.value;
    const data = await api(`/api/ai/purpose-template/${encodeURIComponent(purpose)}`);
    legalNotice.value = data.notice;
  }

  purposeSelect.addEventListener("change", loadTemplate);
  btnGenerate.addEventListener("click", loadTemplate);
  loadTemplate();

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(form);
    const categories = [...form.querySelectorAll('input[name="data"]:checked')].map((x) => x.value);
    if (!categories.length) {
      showBox(result, "Select at least one data category.", false);
      return;
    }

    try {
      const payload = {
        customer_id: Number(fd.get("customer_id")),
        app_id: Number(fd.get("app_id")),
        purpose: fd.get("purpose"),
        data_categories: categories,
        retention_days: Number(fd.get("retention_days")),
        legal_notice: fd.get("legal_notice"),
      };
      const out = await api("/api/consents", { method: "POST", body: JSON.stringify(payload) });
      showBox(result, `${out.message} (Consent ID: ${out.consent_id})`);
      form.reset();
      loadTemplate();
    } catch (err) {
      showBox(result, err.message, false);
    }
  });
}

async function loadConsents() {
  const customer = document.getElementById("filter-customer")?.value || "";
  const status = document.getElementById("filter-status")?.value || "";
  const params = new URLSearchParams();
  if (customer) params.set("customer_id", customer);
  if (status) params.set("status", status);

  const rows = await api(`/api/consents?${params.toString()}`);
  const list = document.getElementById("consents-list");
  if (!rows.length) {
    list.innerHTML = `<div class="card muted">No consents found.</div>`;
    return;
  }

  list.innerHTML = rows.map((c) => `
    <div class="card">
      <div style="display:flex;justify-content:space-between;gap:1rem;flex-wrap:wrap;">
        <h4>${c.app_name} <span class="badge ${c.status.toLowerCase()}">${c.status}</span></h4>
        ${c.status === "ACTIVE" ? `<button class="btn danger" data-withdraw="${c.id}">Withdraw Consent</button>` : ""}
      </div>
      <p><strong>Customer:</strong> ${c.customer_name}</p>
      <p><strong>Purpose:</strong> ${c.purpose}</p>
      <p><strong>Data:</strong> ${(c.data_categories || []).join(", ")}</p>
      <p class="muted">Given: ${formatDate(c.given_at)} | Expires: ${formatDate(c.expires_at)}</p>
      ${c.withdrawn_at ? `<p class="muted">Withdrawn: ${formatDate(c.withdrawn_at)}</p>` : ""}
    </div>
  `).join("");

  list.querySelectorAll("[data-withdraw]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.getAttribute("data-withdraw");
      if (!confirm("Withdraw this consent? Connected apps will stop processing.")) return;
      await api(`/api/consents/${id}/withdraw`, { method: "POST" });
      await loadConsents();
      alert("Consent withdrawn and event sent to connected applications.");
    });
  });
}

async function initConsentsPage() {
  const customers = await api("/api/customers");
  const select = document.getElementById("filter-customer");
  customers.forEach((c) => {
    const opt = document.createElement("option");
    opt.value = c.id;
    opt.textContent = c.name;
    select.appendChild(opt);
  });

  document.getElementById("filter-customer").addEventListener("change", loadConsents);
  document.getElementById("filter-status").addEventListener("change", loadConsents);
  document.getElementById("btn-refresh-consents").addEventListener("click", loadConsents);
  await loadConsents();
}

async function initAuditPage() {
  const rows = await api("/api/audit");
  const wrap = document.getElementById("audit-list");
  if (!rows.length) {
    wrap.innerHTML = `<div class="muted">No audit records yet.</div>`;
    return;
  }
  wrap.innerHTML = `
    <table>
      <thead>
        <tr><th>Time</th><th>Action</th><th>Actor</th><th>Details</th></tr>
      </thead>
      <tbody>
        ${rows.map((r) => `
          <tr>
            <td>${formatDate(r.created_at)}</td>
            <td>${r.action}</td>
            <td>${r.actor}</td>
            <td>${r.details || "-"}</td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;
}

function initAIPage() {
  const noticeOutput = document.getElementById("notice-output");
  const assistantOutput = document.getElementById("assistant-output");
  const twinOutput = document.getElementById("twin-output");
  const riskOutput = document.getElementById("risk-output");
  const discoveryOutput = document.getElementById("discovery-output");

  document.getElementById("btn-simplify").addEventListener("click", async () => {
    const legal_text = document.getElementById("legal-text").value;
    const language = document.getElementById("notice-language").value;
    const out = await api("/api/ai/privacy-notice", {
      method: "POST",
      body: JSON.stringify({ legal_text, language }),
    });
    noticeOutput.textContent = `${out.simplified}\n\nDPDP Principles: ${out.dpdp_principles.join(", ")}`;
  });

  document.getElementById("btn-ask").addEventListener("click", async () => {
    const question = document.getElementById("compliance-question").value;
    const out = await api("/api/ai/compliance-assistant", {
      method: "POST",
      body: JSON.stringify({ question }),
    });
    assistantOutput.textContent = `${out.answer}\nSources: ${out.sources.join(", ")}`;
  });

  document.getElementById("btn-twin").addEventListener("click", async () => {
    const customer_id = Number(document.getElementById("twin-customer").value);
    const out = await api(`/api/ai/digital-twin/${customer_id}`);
    twinOutput.innerHTML = `
      <div class="twin-card"><span>Privacy Score</span><strong class="score-ring">${out.privacy_score}/100</strong></div>
      <div class="twin-card"><span>Active Consents</span><strong>${out.active_consents}</strong></div>
      <div class="twin-card"><span>Withdrawn</span><strong>${out.withdrawn_consents}</strong></div>
      <div class="twin-card"><span>Vendors</span><strong>${out.vendors_with_access}</strong></div>
      <div class="twin-card"><span>Low Usage Vendors</span><strong>${out.unused_vendors}</strong></div>
      <div class="twin-card" style="grid-column:1/-1;">
        <span>Recommendations</span>
        <p>${out.recommendations.map((x) => `• ${x}`).join("<br>")}</p>
      </div>
    `;
  });

  document.getElementById("btn-risks").addEventListener("click", async () => {
    const customer_id = document.getElementById("twin-customer").value;
    const out = await api(`/api/ai/risk-engine?customer_id=${customer_id}`);
    riskOutput.innerHTML = out.map((r) => `
      <div class="card">
        <h4>${r.title} <span class="badge ${r.severity.toLowerCase()}">${r.severity}</span></h4>
        <p>${r.description}</p>
      </div>
    `).join("");
  });

  document.getElementById("btn-discovery").addEventListener("click", async () => {
    const out = await api("/api/ai/data-discovery");
    discoveryOutput.textContent =
      `Assets scanned: ${out.assets_scanned}\n` +
      `Personal data fields: ${out.personal_data_fields}\n` +
      `Sensitive fields: ${out.sensitive_fields}\n` +
      `Without valid consent: ${out.without_valid_consent}\n\n` +
      `Recommendation: ${out.recommendation}\n\n` +
      out.findings.map((f) => `- ${f.system}.${f.table}.${f.field} (${f.classification}) consent_mapped=${f.consent_mapped}`).join("\n");
  });
}
