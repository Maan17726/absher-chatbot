/* =========================================================
   Abyan – Absher Intelligent Copilot (Frontend Brain)
   ---------------------------------------------------------
   Responsibilities:
   - Load user snapshot (/api/me)
   - Ask decision engine (/api/decision)
   - Render eligibility + reasons + actions + "how to fix"
   - Execute actions (/api/execute)
   - Refresh snapshot + optionally re-run last question
   ========================================================= */

/* ---------------- Utilities ---------------- */

const $ = (q) => document.querySelector(q);
const $$ = (q) => document.querySelectorAll(q);

function sleep(ms) {
  return new Promise((res) => setTimeout(res, ms));
}

function esc(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

/* ---------------- Global State ---------------- */

let USER_STATE = null;
let LAST_DECISION = null;
let LAST_QUESTION = "";

/* ---------------- Init ---------------- */

document.addEventListener("DOMContentLoaded", async () => {
  await loadUserSnapshot();
  bindUI();
});

/* =========================================================
   Load User Snapshot
   ========================================================= */

async function loadUserSnapshot() {
  try {
    const res = await fetch("/api/me");
    if (!res.ok) throw new Error(`api/me failed: ${res.status}`);

    const data = await res.json();
    USER_STATE = data;

    // Topbar
    $("#userName").innerText = `أهلًا ${data.user.name} 👋`;
    $("#avatarLetter").innerText = (data.user.name || "م").charAt(0);
    // ✅ انت تستخدم wallet.balance (مو balance_sar)
    $("#walletBalance").innerText = `${data.wallet.balance} SAR`;

    // Meta
    $("#userMeta").innerText = `العمر: ${data.user.age}`;

    // Stats
    $("#unpaidCount").innerText = data.counts.unpaid_violations;
    $("#vehiclesCount").innerText = data.counts.vehicles;

    // Alerts
    renderAlerts(data.alerts);

    // Status Chip
    setSystemChip("online");
  } catch (err) {
    console.error("Failed to load user snapshot", err);
    setSystemChip("error", "Snapshot Error");
  }
}

/* =========================================================
   Alerts
   ========================================================= */

function renderAlerts(alerts) {
  const box = $("#alerts");
  box.innerHTML = "";

  if (!alerts || alerts.length === 0) {
    box.innerHTML = `
      <div class="alert success">
        <div class="alert-title">لا توجد تنبيهات</div>
        <div class="alert-detail">وضعك النظامي سليم حاليًا</div>
      </div>`;
    return;
  }

  alerts.forEach((a) => {
    box.innerHTML += `
      <div class="alert ${esc(a.severity)}">
        <div class="alert-title">${esc(a.title)}</div>
        <div class="alert-detail">${esc(a.detail)}</div>
      </div>`;
  });
}

/* =========================================================
   UI Bindings
   ========================================================= */

function bindUI() {
  $("#askBtn").onclick = askCopilot;
  $("#clearBtn").onclick = clearAll;

  // Enter to ask (Ctrl+Enter)
  $("#questionInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
      askCopilot();
    }
  });
}

/* =========================================================
   Ask Copilot (Decision Engine)
   ========================================================= */

async function askCopilot() {
  const question = $("#questionInput").value.trim();
  if (!question) return;

  LAST_QUESTION = question;

  resetUI();
  showThinking("Analyzing…");

  await sleep(250);

  try {
    const res = await fetch("/api/decision", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });

    if (!res.ok) {
      const t = await res.text();
      throw new Error(`api/decision failed: ${res.status} | ${t.slice(0, 200)}`);
    }

    const data = await res.json();
    LAST_DECISION = data.decision;

    hideThinking();
    renderDecision(data.decision);
  } catch (err) {
    hideThinking();
    console.error("Decision error", err);
    showErrorBox("تعذر تحليل الطلب حاليًا. تأكد أن السيرفر شغال وأن إعدادات DeepSeek صحيحة.");
  }
}

/* =========================================================
   Decision Renderer
   ========================================================= */

function renderDecision(decision) {
  $("#decisionBox").classList.remove("hidden");

  // Badge
  const badge = $("#decisionBadge");
  badge.className = "badge";
  badge.innerText = decision.eligible ? "مؤهل للتنفيذ" : "غير مؤهل";
  badge.classList.add(decision.eligible ? "eligible" : "not");

  // Title & Summary
  $("#decisionTitle").innerText = decision.service || "—";
  $("#decisionSummary").innerText = decision.summary || "—";

  // Reasons
  const reasonsBox = $("#decisionReasons");
  reasonsBox.innerHTML = "";

  if (!decision.reasons || decision.reasons.length === 0) {
    reasonsBox.innerHTML = `<li>لا توجد عوائق حالية</li>`;
  } else {
    decision.reasons.forEach((r) => {
      reasonsBox.innerHTML += `<li>${esc(r)}</li>`;
    });
  }

  // Actions
  renderActions(decision.actions, decision);

  // ✅ إضافة “كيف أصلح وضعي؟” بشكل تلقائي إذا غير مؤهل
  renderFixHints(decision);
}

/* =========================================================
   Fix Hints (How to become eligible)
   ========================================================= */

function renderFixHints(decision) {
  // نستخدم نفس صندوق الإجراءات، لكن نضيف شرح تحت الإجراءات بشكل مرتب
  const box = $("#actionsBox");

  // إذا مؤهل، ما نحتاج هنتس
  if (decision.eligible) return;

  const hints = buildHintsFromDecision(decision);

  if (hints.length === 0) return;

  const wrap = document.createElement("div");
  wrap.className = "muted";
  wrap.style.marginTop = "12px";
  wrap.innerHTML = `
    <div style="margin-bottom:6px;font-weight:600;opacity:.9">كيف تصير مؤهل؟</div>
    <ul style="margin:0;padding-right:18px;line-height:1.9">
      ${hints.map((h) => `<li>${esc(h)}</li>`).join("")}
    </ul>
  `;

  box.appendChild(wrap);
}

function buildHintsFromDecision(decision) {
  const reasons = (decision.reasons || []).join(" ");
  const hints = [];

  // مخالفات
  if (reasons.includes("مخالفة") || reasons.includes("مخالفات")) {
    hints.push("سدد المخالفات من خلال زر (سداد المخالفات الآن) لتحديث أهليتك فورًا.");
    hints.push("بعد السداد سيتم خصم المبلغ من محفظتك وعرض الرصيد المتبقي.");
  }

  // رصيد غير كافي
  if (reasons.includes("الرصيد") || reasons.includes("غير كاف")) {
    hints.push("اشحن محفظتك أو غيّر وسيلة الدفع ثم أعد المحاولة.");
  }

  // جواز/هوية سارية
  if (reasons.includes("ساري") || reasons.includes("لا يحتاج")) {
    hints.push("لا يلزم تنفيذ الإجراء الآن لأن حالتك نظاميًا سليمة.");
  }

  return hints;
}

/* =========================================================
   Actions Renderer
   ========================================================= */

function renderActions(actions, decision) {
  const box = $("#actionsBox");
  box.innerHTML = "";

  if (!actions || actions.length === 0) {
    box.innerHTML = `<div class="muted">لا توجد إجراءات قابلة للتنفيذ حاليًا</div>`;
    return;
  }

  actions.forEach((a) => {
    const btn = document.createElement("button");

    // لو غير مؤهل والإجراء تصحيحي (مثل سداد المخالفات) نخليه زر ثانوي
    const isFixAction = !decision.eligible && (a.key === "pay_violations");
    btn.className = isFixAction ? "btn btn-primary" : "btn btn-primary";
    btn.innerText = a.label || a.key;

    btn.onclick = async () => {
      if (a.requires_confirmation) {
        if (!confirm("هل أنت متأكد من تنفيذ هذا الإجراء؟")) return;
      }
      await executeAction(a.key);
    };

    box.appendChild(btn);
  });
}

/* =========================================================
   Execute Action
   ========================================================= */

async function executeAction(actionKey) {
  $("#execBox").classList.remove("hidden");
  $("#execText").innerText = "جاري تنفيذ الإجراء عبر القنوات الآمنة…";
  $("#execRef").innerText = "—";

  showThinking("Executing…");
  await sleep(250);

  try {
    const res = await fetch("/api/execute", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action_key: actionKey,
        payload: {},
      }),
    });

    if (!res.ok) {
      const t = await res.text();
      throw new Error(`api/execute failed: ${res.status} | ${t.slice(0, 200)}`);
    }

    const data = await res.json();
    hideThinking();

    // Render execution details
    renderExecutionResult(data.result, actionKey);

    // ✅ بعد التنفيذ: حدث الـ snapshot فورًا
    await loadUserSnapshot();

    // ✅ وبعدها: أعد تحليل آخر سؤال تلقائيًا (عشان يصير “WOW”)
    if (LAST_QUESTION) {
      await sleep(400);
      await askCopilot();
    }
  } catch (err) {
    hideThinking();
    console.error("Execution failed", err);
    $("#execText").innerText = "فشل التنفيذ، حاول لاحقًا";
    $("#execRef").innerText = "—";
  }
}

function renderExecutionResult(result, actionKey) {
  const ok = !!result?.success;
  const extra = result?.extra || {};

  // Message
  let lines = [];
  lines.push(result?.message || (ok ? "تم التنفيذ بنجاح" : "فشل التنفيذ"));

  // Extra details for pay_violations
  if (actionKey === "pay_violations") {
    if (ok) {
      if (extra.paid_amount != null) lines.push(`تم سداد: ${extra.paid_amount} SAR`);
      if (extra.remaining_balance != null) lines.push(`الرصيد المتبقي: ${extra.remaining_balance} SAR`);
    } else {
      if (extra.required != null && extra.available != null) {
        lines.push(`المطلوب: ${extra.required} SAR`);
        lines.push(`المتاح: ${extra.available} SAR`);
      }
    }
  }

  $("#execText").innerText = lines.join("\n");
  $("#execRef").innerText = result?.reference || "—";
}

/* =========================================================
   System Chip States
   ========================================================= */

function setSystemChip(state, labelOverride = null) {
  const chip = $("#systemStatusChip");
  const text = chip?.querySelector(".chip-text");
  if (!chip || !text) return;

  chip.classList.remove("thinking", "error");

  if (state === "online") {
    text.innerText = labelOverride || "System Online";
  } else if (state === "thinking") {
    chip.classList.add("thinking");
    text.innerText = labelOverride || "Thinking…";
  } else if (state === "error") {
    chip.classList.add("error");
    text.innerText = labelOverride || "System Error";
  }
}

function showThinking(label = "Thinking…") {
  setSystemChip("thinking", label);
}

function hideThinking() {
  setSystemChip("online", "System Online");
}

/* =========================================================
   Helpers
   ========================================================= */

function resetUI() {
  $("#decisionBox").classList.add("hidden");
  $("#execBox").classList.add("hidden");
  clearErrorBox();
}

function clearAll() {
  $("#questionInput").value = "";
  resetUI();
}

function showErrorBox(msg) {
  // نستخدم execBox كرسالة خطأ بسيطة بدون تعديل HTML
  $("#execBox").classList.remove("hidden");
  $("#execText").innerText = msg;
  $("#execRef").innerText = "—";
}

function clearErrorBox() {
  // لا شيء إضافي الآن
}
