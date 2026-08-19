

(function () {
  "use strict";

  const TOKEN_KEY = "apbot_admin_token";
  const THEME_KEY = "apbot_admin_theme";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const state = {
    token: localStorage.getItem(TOKEN_KEY),
    view: "dashboard",
    products: [],
    orders: [],
    activity: [],
    intents: [],
    activityPollTimer: null,
  };

  const VIEWS = {
    dashboard: { title: "Executive Dashboard", load: loadDashboard },
    products: { title: "Product Catalogue Manager", load: loadProducts },
    orders: { title: "Customer Orders & Tracking", load: loadOrders },
    activity: { title: "Live NLU Conversation Activity", load: loadActivity },
    intents: { title: "NLU Intent & Dialogue Explorer", load: loadIntents },
    smtp: { title: "AI Mailbox & SMTP Settings", load: loadSmtp },
  };

  
  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function money(n) {
    return "$" + Number(n || 0).toLocaleString(undefined, { minimumFractionDigits: 2 });
  }

  function toast(msg) {
    const el = $("#toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(el._t);
    el._t = setTimeout(() => el.classList.remove("show"), 2800);
  }

  function statusClass(s) {
    const str = String(s || "").toLowerCase().replace(/[^a-z0-9]/g, "-");
    return "badge " + str;
  }

  /* -------------------------- API client -------------------------- */
  async function api(path, opts = {}) {
    opts.headers = Object.assign({ "Content-Type": "application/json" }, opts.headers || {});
    if (state.token) opts.headers.Authorization = "Bearer " + state.token;
    const res = await fetch(path, opts);
    if (res.status === 401 && path !== "/admin/api/login") {
      logout(false);
      throw new Error("Unauthorized session. Please log in again.");
    }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || "Server error (" + res.status + ")");
    return data;
  }

  /* -------------------------- auth -------------------------- */
  function showLogin() {
    $("#loginView").hidden = false;
    $("#appView").hidden = true;
    $("#loginError").hidden = true;
    clearInterval(state.activityPollTimer);
    setTimeout(() => {
      const p = $("#loginPassword");
      if (p) p.focus();
    }, 100);
  }

  function showApp() {
    $("#loginView").hidden = true;
    $("#appView").hidden = false;
    route();
  }

  function logout(notify = true) {
    localStorage.removeItem(TOKEN_KEY);
    state.token = null;
    if (notify) api("/admin/api/logout", { method: "POST" }).catch(() => {});
    showLogin();
  }

  const togglePwdBtn = $("#togglePasswordBtn");
  if (togglePwdBtn) {
    togglePwdBtn.addEventListener("click", () => {
      const pwd = $("#loginPassword");
      const isPwd = pwd.type === "password";
      pwd.type = isPwd ? "text" : "password";
      togglePwdBtn.textContent = isPwd ? "🙈" : "👁️";
    });
  }

  $("#loginForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = $("#loginSubmitBtn") || e.target.querySelector("button");
    btn.disabled = true;
    try {
      const data = await api("/admin/api/login", {
        method: "POST",
        body: JSON.stringify({ password: $("#loginPassword").value }),
      });
      state.token = data.token;
      localStorage.setItem(TOKEN_KEY, data.token);
      $("#loginPassword").value = "";
      showApp();
    } catch (err) {
      const er = $("#loginError");
      er.textContent = err.message || "Invalid master password. Please check your credentials.";
      er.hidden = false;
      const card = $(".login-security-card");
      if (card) {
        card.style.animation = "none";
        card.offsetHeight;
        card.style.animation = "shake 0.4s ease";
      }
    } finally {
      btn.disabled = false;
    }
  });

  /* -------------------------- router -------------------------- */
  function route() {
    const hash = location.hash.replace(/^#/, "") || "dashboard";
    const view = VIEWS[hash] ? hash : "dashboard";
    state.view = view;
    $$(".side-nav a").forEach((a) =>
      a.classList.toggle("active", a.dataset.view === view));
    $("#pageTitle").textContent = VIEWS[view].title;
    closeSidebar();

    // Stop background polling if leaving activity page
    if (view !== "activity") {
      clearInterval(state.activityPollTimer);
    }

    VIEWS[view].load();
  }
  window.addEventListener("hashchange", route);

  /* -------------------------- sidebar -------------------------- */
  function closeSidebar() { document.body.classList.remove("sidebar-open"); }
  function openSidebar() { document.body.classList.add("sidebar-open"); }
  $("#menuBtn").addEventListener("click", openSidebar);
  $("#sidebarBackdrop").addEventListener("click", closeSidebar);
  $("#logoutBtn").addEventListener("click", () => { logout(true); toast("Signed out successfully. 👋"); });

  /* -------------------------- modal -------------------------- */
  function openModal(title, bodyHTML, footHTML = "") {
    const root = $("#modalRoot");
    root.innerHTML =
      '<div class="modal-back" role="dialog" aria-modal="true">' +
        '<div class="modal">' +
          '<div class="modal-head"><h3>' + esc(title) + '</h3>' +
          '<button class="modal-close" data-close>✕</button></div>' +
          '<div class="modal-body">' + bodyHTML + '</div>' +
          (footHTML ? '<div class="modal-foot">' + footHTML + "</div>" : "") +
        "</div>" +
      "</div>";
    const back = root.firstChild;
    back.addEventListener("click", (e) => {
      if (e.target === back || e.target.closest("[data-close]")) root.innerHTML = "";
    });
    return root;
  }
  function closeModal() { $("#modalRoot").innerHTML = ""; }
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });

  /* ========================================================================
     VIEW: DASHBOARD
     ======================================================================== */
  async function loadDashboard() {
    const content = $("#content");
    content.innerHTML = '<div class="dashboard-loading"><div class="loader-ring"></div><p>Loading analytics...</p></div>';

    let stats, overview;
    try {
      [stats, overview] = await Promise.all([
        api("/admin/api/stats"),
        api("/admin/api/overview")
      ]);
    } catch (e) {
      content.innerHTML = '<div class="panel" style="padding:40px;text-align:center;color:var(--danger);">Failed to load dashboard data.</div>';
      return;
    }

    const statuses = overview.order_statuses || {};
    const totalOrders = Object.values(statuses).reduce((a, b) => a + b, 0) || 1;
    const statusMap = [
      { key: "pending", label: "Pending", icon: "⏳", color: "#F59E0B" },
      { key: "processing", label: "Processing", icon: "⚙️", color: "#3B82F6" },
      { key: "shipped", label: "Shipped", icon: "🚚", color: "#8B5CF6" },
      { key: "delivered", label: "Delivered", icon: "✅", color: "#10B981" },
      { key: "cancelled", label: "Cancelled", icon: "❌", color: "#EF4444" },
    ];

    const topIntentsHtml = (stats.top_intents || []).slice(0, 6).map((t, i) => {
      const maxCount = stats.top_intents[0]?.count || 1;
      const pct = Math.round((t.count / maxCount) * 100);
      return `
        <div class="intent-bar-row">
          <div class="intent-bar-label">
            <span class="intent-bar-rank">#${i + 1}</span>
            <span class="intent-bar-name">${esc(t.intent)}</span>
          </div>
          <div class="intent-bar-track">
            <div class="intent-bar-fill" style="width:${pct}%;"></div>
          </div>
          <span class="intent-bar-count">${t.count}</span>
        </div>`;
    }).join("");

    const hourlyBars = [];
    for (let h = 0; h < 24; h++) {
      const val = stats.hourly_activity?.[h] || 0;
      const maxH = Math.max(...Object.values(stats.hourly_activity || {}), 1);
      const barH = Math.round((val / maxH) * 100);
      hourlyBars.push(`<div class="hour-bar" style="height:${barH}%;" title="${h}h: ${val} msgs"></div>`);
    }

    const sentimentDist = stats.sentiment_dist || {};
    const totalSent = Object.values(sentimentDist).reduce((a, b) => a + b, 0) || 1;

    content.innerHTML = `
      <!-- TOP ROW: 6 KPI Cards -->
      <div class="dash-kpi-grid">
        <div class="dash-kpi-card kpi-blue">
          <div class="kpi-icon-wrap"><span>💬</span></div>
          <div class="kpi-data">
            <div class="kpi-val">${stats.total_messages.toLocaleString()}</div>
            <div class="kpi-label">Total Messages</div>
          </div>
          <div class="kpi-sparkline kpi-spark-blue"></div>
        </div>
        <div class="dash-kpi-card kpi-green">
          <div class="kpi-icon-wrap"><span>👥</span></div>
          <div class="kpi-data">
            <div class="kpi-val">${stats.unique_sessions}</div>
            <div class="kpi-label">Unique Sessions</div>
          </div>
          <div class="kpi-sparkline kpi-spark-green"></div>
        </div>
        <div class="dash-kpi-card kpi-purple">
          <div class="kpi-icon-wrap"><span>🎯</span></div>
          <div class="kpi-data">
            <div class="kpi-val">${(stats.avg_confidence * 100).toFixed(1)}%</div>
            <div class="kpi-label">Avg Confidence</div>
          </div>
          <div class="kpi-sparkline kpi-spark-purple"></div>
        </div>
        <div class="dash-kpi-card kpi-amber">
          <div class="kpi-icon-wrap"><span>📦</span></div>
          <div class="kpi-data">
            <div class="kpi-val">${stats.total_orders}</div>
            <div class="kpi-label">Total Orders</div>
          </div>
          <div class="kpi-sparkline kpi-spark-amber"></div>
        </div>
        <div class="dash-kpi-card kpi-red">
          <div class="kpi-icon-wrap"><span>💰</span></div>
          <div class="kpi-data">
            <div class="kpi-val">Rs. ${stats.total_revenue.toLocaleString()}</div>
            <div class="kpi-label">Revenue</div>
          </div>
          <div class="kpi-sparkline kpi-spark-red"></div>
        </div>
        <div class="dash-kpi-card kpi-teal">
          <div class="kpi-icon-wrap"><span>🧠</span></div>
          <div class="kpi-data">
            <div class="kpi-val">${stats.intents_count}</div>
            <div class="kpi-label">Intent Classes</div>
          </div>
          <div class="kpi-sparkline kpi-spark-teal"></div>
        </div>
      </div>

      <!-- SECOND ROW: Usage Stats + Confidence -->
      <div class="dash-two-col">
        <!-- Chatbot Usage Stats -->
        <div class="dash-panel">
          <div class="dash-panel-head">
            <h3>📊 Chatbot Usage Analytics</h3>
            <span class="live-badge"><span class="live-dot"></span> Live</span>
          </div>
          <div class="dash-panel-body">
            <div class="usage-stat-grid">
              <div class="usage-stat-box">
                <div class="usage-stat-val">${stats.msgs_per_session}</div>
                <div class="usage-stat-label">Msgs / Session</div>
              </div>
              <div class="usage-stat-box">
                <div class="usage-stat-val">${stats.fallback_count}</div>
                <div class="usage-stat-label">Fallbacks</div>
              </div>
              <div class="usage-stat-box">
                <div class="usage-stat-val">${stats.fallback_rate}%</div>
                <div class="usage-stat-label">Fallback Rate</div>
              </div>
              <div class="usage-stat-box">
                <div class="usage-stat-val">${stats.learned_patterns}</div>
                <div class="usage-stat-label">Learned Patterns</div>
              </div>
            </div>

            <div class="conf-dist-section">
              <h4>Confidence Distribution</h4>
              <div class="conf-dist-bars">
                <div class="conf-bar-item">
                  <div class="conf-bar-head"><span>High (80%+)</span><span>${stats.high_conf_count}</span></div>
                  <div class="conf-bar-track"><div class="conf-bar-fill conf-high" style="width:${stats.total_messages ? Math.round(stats.high_conf_count/stats.total_messages*100) : 0}%"></div></div>
                </div>
                <div class="conf-bar-item">
                  <div class="conf-bar-head"><span>Medium (50-80%)</span><span>${stats.med_conf_count}</span></div>
                  <div class="conf-bar-track"><div class="conf-bar-fill conf-med" style="width:${stats.total_messages ? Math.round(stats.med_conf_count/stats.total_messages*100) : 0}%"></div></div>
                </div>
                <div class="conf-bar-item">
                  <div class="conf-bar-head"><span>Low (&lt;50%)</span><span>${stats.low_conf_count}</span></div>
                  <div class="conf-bar-track"><div class="conf-bar-fill conf-low" style="width:${stats.total_messages ? Math.round(stats.low_conf_count/stats.total_messages*100) : 0}%"></div></div>
                </div>
              </div>
            </div>

            <div class="sentiment-section">
              <h4>Sentiment Analysis</h4>
              <div class="sentiment-pies">
                <div class="sentiment-item">
                  <div class="sent-dot" style="background:#10B981;"></div>
                  <span>Positive: ${sentimentDist.positive || 0}</span>
                </div>
                <div class="sentiment-item">
                  <div class="sent-dot" style="background:#64748B;"></div>
                  <span>Neutral: ${sentimentDist.neutral || 0}</span>
                </div>
                <div class="sentiment-item">
                  <div class="sent-dot" style="background:#EF4444;"></div>
                  <span>Negative: ${sentimentDist.negative || 0}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Top Intents Panel -->
        <div class="dash-panel">
          <div class="dash-panel-head">
            <h3>🏷️ Top Intent Distribution</h3>
            <span class="chip-sm">${stats.top_intents?.length || 0} active</span>
          </div>
          <div class="dash-panel-body">
            <div class="intent-bars-list">
              ${topIntentsHtml || '<div style="text-align:center;padding:20px;color:var(--text-muted);">No activity data yet</div>'}
            </div>
          </div>
        </div>
      </div>

      <!-- THIRD ROW: Hourly Activity + Order Status -->
      <div class="dash-two-col">
        <!-- Hourly Activity Chart -->
        <div class="dash-panel">
          <div class="dash-panel-head">
            <h3>📈 Activity (Last 24 Hours)</h3>
          </div>
          <div class="dash-panel-body">
            <div class="hourly-chart">
              <div class="hourly-bars">
                ${hourlyBars.join("")}
              </div>
              <div class="hourly-labels">
                <span>0h</span><span>6h</span><span>12h</span><span>18h</span><span>24h</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Order Fulfillment -->
        <div class="dash-panel">
          <div class="dash-panel-head">
            <h3>📦 Order Fulfillment</h3>
            <span class="chip-sm">${totalOrders} orders</span>
          </div>
          <div class="dash-panel-body">
            <div class="order-fulfill-list">
              ${statusMap.map((s) => {
                const count = statuses[s.key] || 0;
                const pct = Math.round((count / totalOrders) * 100);
                return `
                  <div class="order-fulfill-row">
                    <div class="of-left">
                      <span class="of-icon">${s.icon}</span>
                      <span class="of-label">${s.label}</span>
                    </div>
                    <div class="of-center">
                      <div class="of-track"><div class="of-fill" style="width:${pct}%;background:${s.color};"></div></div>
                    </div>
                    <div class="of-right">
                      <span class="of-count">${count}</span>
                      <span class="of-pct">${pct}%</span>
                    </div>
                  </div>`;
              }).join("")}
            </div>
          </div>
        </div>
      </div>

      <!-- FOURTH ROW: Product Categories + Model Info -->
      <div class="dash-two-col">
        <div class="dash-panel">
          <div class="dash-panel-head">
            <h3>🔍 Product Categories Queried</h3>
          </div>
          <div class="dash-panel-body">
            <div class="cat-query-grid">
              ${(Object.entries(stats.product_queries || {}).sort((a,b) => b[1]-a[1])).map(([cat, count]) => `
                <div class="cat-query-item">
                  <div class="cat-query-val">${count}</div>
                  <div class="cat-query-name">${esc(cat)}</div>
                </div>
              `).join("") || '<div style="text-align:center;padding:20px;color:var(--text-muted);">No category data</div>'}
            </div>
          </div>
        </div>

        <div class="dash-panel">
          <div class="dash-panel-head">
            <h3>🧠 AI Model Info</h3>
          </div>
          <div class="dash-panel-body">
            <div class="model-info-grid">
              <div class="model-info-item">
                <div class="mi-icon">⚙️</div>
                <div class="mi-data">
                  <div class="mi-val">${esc(stats.engine)}</div>
                  <div class="mi-label">Inference Engine</div>
                </div>
              </div>
              <div class="model-info-item">
                <div class="mi-icon">🔤</div>
                <div class="mi-data">
                  <div class="mi-val">${stats.vocab_size.toLocaleString()}</div>
                  <div class="mi-label">Vocabulary Size</div>
                </div>
              </div>
              <div class="model-info-item">
                <div class="mi-icon">🏷️</div>
                <div class="mi-data">
                  <div class="mi-val">${stats.intents_count}</div>
                  <div class="mi-label">Intent Classes</div>
                </div>
              </div>
              <div class="model-info-item">
                <div class="mi-icon">📦</div>
                <div class="mi-data">
                  <div class="mi-val">${stats.total_products}</div>
                  <div class="mi-label">Products in Catalogue</div>
                </div>
              </div>
            </div>

            <!-- Retrain Button -->
            <div class="retrain-section">
              <div class="retrain-info">
                <strong>Instant Re-training Pipeline</strong>
                <p>Re-processes vocabulary, BoW vectors, and model weights.</p>
              </div>
              <div class="retrain-actions">
                <select id="retrainEngineSelect" class="dash-select">
                  <option value="auto">Auto Engine</option>
                  <option value="numpy">NumPy MLP</option>
                </select>
                <button id="btnRetrainModel" class="dash-btn-primary">
                  ⚡ Re-Train Model
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- RECENT ACTIVITY FEED -->
      <div class="dash-panel" style="margin-top:4px;">
        <div class="dash-panel-head">
          <h3>🕐 Recent Chat Activity</h3>
          <button id="btnRefreshDash" class="dash-btn-ghost">⟳ Refresh</button>
        </div>
        <div class="dash-panel-body">
          <div class="recent-feed">
            ${(stats.recent_activity || []).slice().reverse().map((a) => {
              const conf = a.confidence ? (a.confidence * 100).toFixed(0) : "100";
              const confClass = a.confidence >= 0.8 ? "conf-high" : a.confidence >= 0.5 ? "conf-med" : "conf-low";
              return `
                <div class="recent-feed-item">
                  <div class="rfi-avatar">${a.fallback ? "⚠️" : "👤"}</div>
                  <div class="rfi-body">
                    <div class="rfi-msg">"${esc(a.message || "")}"</div>
                    <div class="rfi-meta">
                      <span class="rfi-intent">${esc(a.intent || "unknown")}</span>
                      <span class="rfi-conf ${confClass}">${conf}%</span>
                      <span class="rfi-time">${esc(a.stamp || "now")}</span>
                    </div>
                  </div>
                </div>`;
            }).join("") || '<div style="text-align:center;padding:30px;color:var(--text-muted);">No recent activity. Start chatting with ApBot!</div>'}
          </div>
        </div>
      </div>`;

    // Retrain handler
    const rBtn = $("#btnRetrainModel");
    if (rBtn) {
      rBtn.addEventListener("click", async () => {
        rBtn.disabled = true;
        rBtn.textContent = "⏳ Training...";
        try {
          const eng = $("#retrainEngineSelect").value;
          await api("/admin/api/retrain", { method: "POST", body: JSON.stringify({ engine: eng, epochs: 250 }) });
          toast("Model re-trained successfully!");
          loadDashboard();
        } catch (err) {
          toast("Retrain error: " + err.message);
        } finally {
          rBtn.disabled = false;
          rBtn.textContent = "⚡ Re-Train Model";
        }
      });
    }

    const refreshBtn = $("#btnRefreshDash");
    if (refreshBtn) {
      refreshBtn.addEventListener("click", () => loadDashboard());
    }
  }

  /* ========================================================================
     VIEW: PRODUCTS CATALOGUE
     ======================================================================== */
  async function loadProducts() {
    const content = $("#content");
    content.innerHTML = `
      <div class="toolbar-card">
        <div class="toolbar-search-wrap">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
          <input id="pSearch" type="text" placeholder="Search by name, brand, or specs…" />
        </div>
        <div style="display:flex;gap:10px;align-items:center;">
          <select id="pCat" class="toolbar-filter-select">
            <option value="">All Categories</option>
            <option value="phone">📱 Smartphones</option>
            <option value="laptop">💻 Laptops</option>
            <option value="headphones">🎧 Headphones</option>
            <option value="smartwatch">⌚ Smartwatches</option>
            <option value="shoes">👟 Footwear</option>
          </select>
          <button id="pAdd" class="btn btn-primary">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            <span>Add Product</span>
          </button>
        </div>
      </div>

      <div class="panel">
        <div class="table-wrap">
          <table id="pTable" class="data-table">
            <thead>
              <tr>
                <th>Product</th>
                <th>Category</th>
                <th>Price</th>
                <th>Rating</th>
                <th>Stock</th>
                <th style="text-align:right;">Actions</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
        <div id="pEmpty" class="panel-body" style="text-align:center;display:none;color:var(--text-muted);">
          No products match your search.
        </div>
      </div>`;

    $("#pAdd").addEventListener("click", () => productModal());
    $("#pSearch").addEventListener("input", renderProductRows);
    $("#pCat").addEventListener("change", renderProductRows);

    state.products = (await api("/admin/api/products")).products || [];
    renderProductRows();
  }

  function renderProductRows() {
    const q = ($("#pSearch").value || "").toLowerCase().trim();
    const cat = $("#pCat").value;
    const rows = state.products.filter((p) =>
      (!q || (p.name.toLowerCase().includes(q) || p.brand.toLowerCase().includes(q) || p.category.includes(q))) &&
      (!cat || p.category.toLowerCase() === cat.toLowerCase())
    );
    const tbody = $("#pTable tbody");
    const empty = $("#pEmpty");

    if (rows.length) {
      if (empty) empty.style.display = "none";
      tbody.innerHTML = rows.map((p) => {
        const imgSrc = p.image || "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&auto=format&fit=crop&q=80";
        return `
          <tr>
            <td>
              <div style="display:flex;align-items:center;gap:12px;">
                <img src="${imgSrc}" class="table-img" onerror="this.src='https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&auto=format&fit=crop&q=80'" />
                <div>
                  <strong style="font-size:0.92rem;">${esc(p.name)}</strong>
                  <div style="font-size:0.75rem;color:var(--text-dim);">${esc(p.brand)} · <span style="font-family:monospace;">${esc(p.id)}</span></div>
                </div>
              </div>
            </td>
            <td><span class="badge processing">${esc(p.category)}</span></td>
            <td style="font-family:'Sora',sans-serif;font-weight:800;color:var(--primary);font-size:0.95rem;">${money(p.price)}</td>
            <td>⭐ ${esc(p.rating)}</td>
            <td><span class="badge ${p.stock === "In Stock" ? "in-stock" : "out-of-stock"}">${esc(p.stock)}</span></td>
            <td style="text-align:right;">
              <div style="display:inline-flex;gap:6px;">
                <button class="btn btn-ghost btn-sm" data-edit="${esc(p.id)}">✎ Edit</button>
                <button class="btn btn-danger btn-sm" data-del="${esc(p.id)}">🗑</button>
              </div>
            </td>
          </tr>`;
      }).join("");
    } else {
      if (empty) empty.style.display = "block";
      tbody.innerHTML = "";
    }

    $$("[data-edit]", tbody).forEach((b) => b.addEventListener("click", () => {
      const p = state.products.find((x) => x.id === b.dataset.edit);
      if (p) productModal(p);
    }));
    $$("[data-del]", tbody).forEach((b) => b.addEventListener("click", () => {
      const p = state.products.find((x) => x.id === b.dataset.del);
      if (p) confirmDelete(() => deleteProduct(p));
    }));
  }

  function productModal(product) {
    const isNew = !product;
    const p = product || {
      name: "", category: "phone", brand: "", price: "", old_price: "",
      rating: 4.8, reviews: 100, stock: "In Stock", emoji: "🛍️",
      image: "https://images.unsplash.com/photo-1517336714731-489689fd1ca8?w=600&auto=format&fit=crop&q=80",
      badge: "Featured", description: "", specs: []
    };
    const cats = ["phone", "laptop", "headphones", "smartwatch", "shoes"];

    openModal(
      isNew ? "Add New Product" : "Edit Product: " + p.name,
      `<div class="modal-form">
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
          <div><label>Product Name *</label><input data-f="name" value="${esc(p.name)}" placeholder="e.g. iPhone 15 Pro" required /></div>
          <div><label>Brand *</label><input data-f="brand" value="${esc(p.brand)}" placeholder="e.g. Apple" required /></div>
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;">
          <div><label>Category *</label>
            <select data-f="category">
              ${cats.map((c) => `<option value="${c}" ${c === p.category ? "selected" : ""}>${c.toUpperCase()}</option>`).join("")}
            </select>
          </div>
          <div><label>Stock Status</label>
            <select data-f="stock">
              <option ${p.stock === "In Stock" ? "selected" : ""}>In Stock</option>
              <option ${p.stock === "Out of Stock" ? "selected" : ""}>Out of Stock</option>
              <option ${p.stock === "Low Stock" ? "selected" : ""}>Low Stock</option>
            </select>
          </div>
        </div>
        <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;">
          <div><label>Price ($) *</label><input type="number" step="0.01" data-f="price" value="${esc(p.price)}" required /></div>
          <div><label>Old Price ($)</label><input type="number" step="0.01" data-f="old_price" value="${esc(p.old_price != null ? p.old_price : "")}"/></div>
          <div><label>Rating (0-5)</label><input type="number" step="0.1" min="0" max="5" data-f="rating" value="${esc(p.rating)}"/></div>
        </div>
        <div><label>High-Res Product Image URL</label><input data-f="image" value="${esc(p.image || '')}" placeholder="https://images.unsplash.com/..." /></div>
        <div><label>Badge (e.g. Best Seller, New Deal)</label><input data-f="badge" value="${esc(p.badge || '')}"/></div>
        <div><label>Product Description</label><textarea rows="2" data-f="description">${esc(p.description)}</textarea></div>
        <div><label>Specifications (One per line)</label><textarea rows="3" data-f="specs">${esc((p.specs || []).join("\n"))}</textarea></div>
      </div>`,
      `<button class="btn btn-ghost" data-cancel>Cancel</button>
       <button class="btn btn-primary" data-save>${isNew ? "Create Product" : "Save Changes"}</button>`
    );

    const root = $("#modalRoot");
    root.addEventListener("click", async (e) => {
      if (e.target.closest("[data-cancel]")) closeModal();
      if (e.target.closest("[data-save]")) {
        const payload = {};
        $$("[data-f]", root).forEach((el) => {
          const v = el.value || "";
          payload[el.dataset.f] = el.dataset.f === "specs"
            ? v.split("\n").map((s) => s.trim()).filter(Boolean)
            : v;
        });
        await saveProduct(isNew ? null : p.id, payload);
      }
    });
  }

  async function saveProduct(id, payload) {
    try {
      if (id) {
        await api("/admin/api/products/" + id, { method: "PUT", body: JSON.stringify(payload) });
        toast("Product updated successfully! 🛒");
      } else {
        await api("/admin/api/products", { method: "POST", body: JSON.stringify(payload) });
        toast("Product created successfully! ✨");
      }
      closeModal();
      loadProducts();
    } catch (err) {
      toast("⚠️ Error saving product: " + err.message);
    }
  }

  async function deleteProduct(p) {
    try {
      await api("/admin/api/products/" + p.id, { method: "DELETE" });
      toast(`${p.name} deleted.`);
      loadProducts();
    } catch (err) {
      toast("⚠️ Error: " + err.message);
    }
  }

  
  async function loadOrders() {
    const content = $("#content");
    content.innerHTML = '<div class="panel" style="padding:40px;text-align:center;"><span class="live-dot"></span> Loading orders…</div>';
    const data = await api("/admin/api/orders");
    state.orders = data.orders || [];

    content.innerHTML = `
      <div class="toolbar-card">
        <div class="toolbar-search-wrap">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
          <input id="oSearch" type="text" placeholder="Search orders by ID (APB-...), customer, or email…" />
        </div>
        <span class="chip">${state.orders.length} Total Orders</span>
      </div>

      <div class="panel">
        <div class="table-wrap">
          <table id="oTable" class="data-table">
            <thead>
              <tr>
                <th>Order ID</th>
                <th>Customer</th>
                <th>Items &amp; Details</th>
                <th>Total</th>
                <th>Fulfillment Status</th>
                <th>Date Placed</th>
              </tr>
            </thead>
            <tbody>
              ${state.orders.map((o) => `
                <tr>
                  <td><code style="font-weight:800;color:var(--primary);font-size:0.95rem;">${esc(o.id)}</code></td>
                  <td>
                    <strong>${esc(o.customer)}</strong>
                    <div style="font-size:0.75rem;color:var(--text-dim);">${esc(o.email || o.address || "Standard Checkout")}</div>
                  </td>
                  <td>${(o.items || []).map((i) => esc(i.name || i.id || "Item") + " (x" + (i.qty || 1) + ")").join(", ") || "Catalogue Item"}</td>
                  <td style="font-family:'Sora',sans-serif;font-weight:800;font-size:0.95rem;">${money(o.total)}</td>
                  <td>
                    <select class="toolbar-filter-select" data-order-status="${esc(o.id)}" style="padding:5px 10px;font-size:0.8rem;">
                      <option value="pending" ${o.status === "pending" ? "selected" : ""}>Pending</option>
                      <option value="processing" ${o.status === "processing" ? "selected" : ""}>Processing</option>
                      <option value="shipped" ${o.status === "shipped" ? "selected" : ""}>Shipped</option>
                      <option value="delivered" ${o.status === "delivered" ? "selected" : ""}>Delivered</option>
                      <option value="cancelled" ${o.status === "cancelled" ? "selected" : ""}>Cancelled</option>
                    </select>
                  </td>
                  <td style="font-size:0.78rem;color:var(--text-muted);">${esc(o.placed_at || "Recent")}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>`;

    $$("[data-order-status]").forEach((sel) => {
      sel.addEventListener("change", async () => {
        const id = sel.dataset.orderStatus;
        const newStat = sel.value;
        try {
          await api("/admin/api/orders/" + id, { method: "PUT", body: JSON.stringify({ status: newStat }) });
          toast(`Order ${id} updated to ${newStat.toUpperCase()}! 📦`);
        } catch (err) {
          toast("⚠️ Order update: " + err.message);
        }
      });
    });

    $("#oSearch").addEventListener("input", (e) => {
      const q = e.target.value.toLowerCase().trim();
      $$("#oTable tbody tr").forEach((tr) => {
        tr.style.display = (!q || tr.textContent.toLowerCase().includes(q)) ? "" : "none";
      });
    });
  }

  
  async function loadActivity() {
    const content = $("#content");
    content.innerHTML = `
      <div class="toolbar-card">
        <div style="display:flex;align-items:center;gap:10px;">
          <span class="pulse-green-dot"></span>
          <strong>Live NLU Activity Stream (Auto-Refreshing)</strong>
        </div>
        <div style="display:flex;gap:8px;">
          <button id="btnRefreshActivity" class="btn btn-ghost btn-sm">⟳ Refresh</button>
          <button id="btnClearActivity" class="btn btn-danger btn-sm">🗑 Clear Log</button>
        </div>
      </div>

      <div class="panel">
        <div class="panel-body">
          <div id="activityFeed" class="activity-feed">
            <div style="text-align:center;padding:20px;color:var(--text-muted);">Connecting to live conversation stream…</div>
          </div>
        </div>
      </div>`;

    $("#btnRefreshActivity").addEventListener("click", fetchAndRenderActivity);
    $("#btnClearActivity").addEventListener("click", async () => {
      await api("/admin/api/activity", { method: "DELETE" });
      toast("Chat activity cleared.");
      fetchAndRenderActivity();
    });

    await fetchAndRenderActivity();

    
    clearInterval(state.activityPollTimer);
    state.activityPollTimer = setInterval(fetchAndRenderActivity, 3500);
  }

  async function fetchAndRenderActivity() {
    try {
      const data = await api("/admin/api/activity");
      state.activity = data.messages || [];
      const feed = $("#activityFeed");
      if (!feed) return;

      if (state.activity.length) {
        feed.innerHTML = state.activity.map((a) => {
          const conf = a.confidence ? (a.confidence * 100).toFixed(1) + "%" : "100%";
          return `
            <div class="activity-card">
              <div class="act-avatar-box">${a.role === "system" ? "⚙️" : "👤"}</div>
              <div class="act-body">
                <div class="act-top-row">
                  <div class="act-user-msg">"${esc(a.message)}"</div>
                  <span class="intent-pill">${esc(a.intent || "general_query")}</span>
                </div>
                ${a.response ? `<div class="act-bot-reply">🤖 <strong>ApBot:</strong> ${esc(a.response)}</div>` : ""}
                <div class="act-meta-row">
                  <span>🕒 ${esc(a.stamp || "Just now")}</span>
                  <span>Session: <code>${esc(a.session_id || "web")}</code></span>
                  <span class="match-score">Match: ${conf}</span>
                  ${a.fallback ? '<span class="badge out-of-stock">Fallback Triggered</span>' : ""}
                </div>
              </div>
            </div>`;
        }).join("");
      } else {
        feed.innerHTML = '<div style="text-align:center;padding:40px;color:var(--text-muted);">No chat activity yet. Open the storefront and talk to ApBot!</div>';
      }
    } catch (e) {
      console.warn("Activity fetch err:", e);
    }
  }

  
  async function loadIntents() {
    const content = $("#content");
    content.innerHTML = '<div class="panel" style="padding:40px;text-align:center;"><span class="live-dot"></span> Loading intents…</div>';
    const data = await api("/admin/api/intents");
    state.intents = data.intents || [];

    content.innerHTML = `
      <div class="toolbar-card">
        <div class="toolbar-search-wrap">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
          <input id="iSearch" type="text" placeholder="Search intent classes by tag or context…" />
        </div>
        <span class="chip">${state.intents.length} Intent Classes Configured</span>
      </div>

      <div class="panel">
        <div class="panel-body">
          <div id="intentsList" class="intent-list">
            ${state.intents.map((it) => `
              <div class="intent-card">
                <div>
                  <div class="intent-name">🏷️ ${esc(it.tag)}</div>
                  <div style="font-size:0.78rem;color:var(--text-muted);margin-top:2px;">
                    ${it.patterns} Training Patterns · ${it.responses.length} Dialogue Responses
                    ${it.context_filter ? ` · <span class="badge pending">filter: ${esc(it.context_filter)}</span>` : ""}
                    ${it.context_set ? ` · <span class="badge processing">sets: ${esc(it.context_set)}</span>` : ""}
                  </div>
                </div>
                <button class="btn btn-ghost btn-sm" data-intent-tag="${esc(it.tag)}">View Responses (${it.responses.length}) ▾</button>
              </div>
              <div id="resp-${esc(it.tag)}" class="panel" style="display:none;margin-top:-6px;background:var(--bg-subtle);">
                <div class="panel-body">
                  <ul style="list-style:none;display:flex;flex-direction:column;gap:6px;">
                    ${it.responses.map((r) => `<li style="font-size:0.84rem;padding:6px 10px;background:var(--bg-elev);border-radius:6px;border:1px solid var(--border);">💬 ${esc(r)}</li>`).join("")}
                  </ul>
                </div>
              </div>
            `).join("")}
          </div>
        </div>
      </div>`;

    $$("[data-intent-tag]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const tag = btn.dataset.intentTag;
        const box = $(`#resp-${tag}`);
        if (box) {
          const isOpen = box.style.display !== "none";
          box.style.display = isOpen ? "none" : "block";
          btn.textContent = isOpen ? `View Responses ▾` : `Hide Responses ▴`;
        }
      });
    });

    $("#iSearch").addEventListener("input", (e) => {
      const q = e.target.value.toLowerCase().trim();
      $$(".intent-card").forEach((card) => {
        card.style.display = (!q || card.textContent.toLowerCase().includes(q)) ? "flex" : "none";
      });
    });
  }

  async function loadSmtp() {
    const content = $("#content");
    content.innerHTML = '<div class="panel" style="padding:40px;text-align:center;"><span class="live-dot"></span> Loading outgoing mailbox…</div>';
    
    
    const mock = await api("/admin/api/mock_emails");
    const mockEmails = mock.emails || [];
    
    content.innerHTML = `
      <div style="display:flex; flex-direction:column; gap: 24px;">
        
        <!-- Info Alert -->
        <div style="background:#EFF6FF; border:1px solid #DBEAFE; border-radius:12px; padding:16px 20px; color:#1E40AF; font-size:0.9rem; line-height:1.5; display:flex; gap:12px; align-items:center;">
          <div style="font-size:1.5rem;">💡</div>
          <div>
            <strong>SMTP Credentials Guide:</strong> Support emails are generated every 30 seconds. To send real emails to your user's inbox, open <code style="background:#DBEAFE; padding:2px 6px; border-radius:4px; font-family:monospace; font-weight:700;">src/api.py</code> and enter your Gmail username and App Password inside the <code style="font-weight:700;">SMTP_USER</code> and <code style="font-weight:700;">SMTP_PASSWORD</code> variables directly.
          </div>
        </div>

        <!-- AI Outgoing Mailbox Panel -->
        <div class="panel">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:24px; border-bottom:1px solid var(--border); padding-bottom:14px;">
            <h2 style="font-family:'Sora', sans-serif;font-weight:800;font-size:1.25rem;margin:0;color:var(--text);">Sent Support Email Queue</h2>
            ${mockEmails.length ? '<button id="clearMailBtn" class="btn btn-danger btn-sm" style="padding:6px 12px; font-size:0.75rem;">Clear Outgoing Logs</button>' : ''}
          </div>
          
          <div style="display:flex; flex-direction:column; gap:16px;" id="mockEmailsContainer">
            ${mockEmails.length === 0 ? `
              <div style="text-align:center; padding:80px 0; color:var(--text-dim);">
                <div style="font-size:3rem; margin-bottom:12px;">📬</div>
                <p style="font-size:1rem; font-weight:700; margin:0; color:var(--text);">No Outgoing support emails enqueued yet</p>
                <small style="font-size:0.84rem; display:block; margin-top:6px; color:var(--text-muted);">Please place an order on the storefront checkout page to trigger the automated 30s email thread.</small>
              </div>
            ` : mockEmails.map((mail, idx) => `
              <div style="background:var(--bg-subtle); border:1px solid rgba(226,232,240,0.8); border-radius:12px; padding:18px; display:flex; flex-direction:column; gap:10px; transition:border-color 0.2s;">
                <div style="display:flex; justify-content:space-between; align-items:center; font-size:0.78rem;">
                  <span style="font-weight:800; color:var(--primary); font-family:monospace; background:rgba(29,78,216,0.06); padding:3px 8px; border-radius:6px;">To: ${esc(mail.to)}</span>
                  <span style="color:var(--text-muted); font-weight:600;">⏰ ${esc(mail.stamp)}</span>
                </div>
                <div style="font-weight:800; font-size:0.95rem; color:var(--text);">${esc(mail.subject)}</div>
                <div style="display:flex; justify-content:flex-end; margin-top:4px;">
                  <button class="btn btn-ghost btn-sm view-template-btn" style="padding:5px 10px; font-size:0.76rem; gap:6px; border-color:var(--border-strong);" data-idx="${idx}">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0z"/><circle cx="12" cy="12" r="3"/></svg>
                    <span>Preview Styled Template</span>
                  </button>
                </div>
              </div>
            `).join("")}
          </div>
        </div>

      </div>
    `;

    
    $("#content").addEventListener("click", (e) => {
      const btn = e.target.closest(".view-template-btn");
      if (!btn) return;
      const idx = parseInt(btn.dataset.idx);
      const mail = mockEmails[idx];
      if (!mail) return;

      
      openModal(
        mail.subject,
        `<iframe srcdoc="${esc(mail.html)}" style="width:100%; height:480px; border:none; border-radius:8px;"></iframe>`,
        '<button class="btn btn-ghost" data-cancel>Close Preview</button>'
      );
      
      const root = $("#modalRoot");
      const closeHandler = (ev) => {
        if (ev.target.closest("[data-cancel]")) {
          closeModal();
          root.removeEventListener("click", closeHandler);
        }
      };
      root.addEventListener("click", closeHandler);
    });

    
    const clearBtn = $("#clearMailBtn");
    if (clearBtn) {
      clearBtn.addEventListener("click", async () => {
        if (confirm("Are you sure you want to clear all sent email logs?")) {
          const res = await api("/admin/api/mock_emails", { method: "DELETE" });
          if (res.ok) {
            toast("✅ Mailbox logs cleared!");
            loadSmtp();
          }
        }
      });
    }
  }

  function confirmDelete(onYes) {
    openModal(
      "Confirm Action",
      '<p style="color:var(--text-muted);font-size:0.9rem;">Are you sure you want to delete this item? This action cannot be undone.</p>',
      '<button class="btn btn-ghost" data-cancel>Cancel</button><button class="btn btn-danger" data-yes>Yes, Delete</button>'
    );
    const root = $("#modalRoot");
    root.addEventListener("click", async (e) => {
      if (e.target.closest("[data-cancel]")) closeModal();
      if (e.target.closest("[data-yes]")) {
        closeModal();
        await onYes();
      }
    });
  }

  
  if (state.token) showApp(); else showLogin();
})();