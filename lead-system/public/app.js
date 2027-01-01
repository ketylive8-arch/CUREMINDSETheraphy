/* Segev MKG · Lead System — React SPA (no build step; htm + React UMD). */
(function () {
  "use strict";
  const { useState, useEffect, useCallback } = React;
  const html = htm.bind(React.createElement);

  // ---------- API ----------
  const TOKEN_KEY = "segev_token";
  const token = {
    get: () => { try { return localStorage.getItem(TOKEN_KEY); } catch (e) { return null; } },
    set: (t) => { try { localStorage.setItem(TOKEN_KEY, t); } catch (e) {} },
    clear: () => { try { localStorage.removeItem(TOKEN_KEY); } catch (e) {} },
  };
  async function api(path, opts = {}) {
    const headers = Object.assign({ "Content-Type": "application/json" }, opts.headers || {});
    const t = token.get();
    if (t) headers["Authorization"] = "Bearer " + t;
    const res = await fetch("/api" + path, Object.assign({}, opts, { headers }));
    let data = null;
    try { data = await res.json(); } catch (e) {}
    if (!res.ok) throw new Error((data && data.error) || ("שגיאה " + res.status));
    return data;
  }

  // Download the leads as a CSV (Excel opens it). Keeps the token in the header.
  async function exportLeadsCsv(status, q) {
    try {
      const t = token.get();
      const qs = "?status=" + encodeURIComponent(status || "all") + "&q=" + encodeURIComponent(q || "");
      const res = await fetch("/api/leads/export" + qs, { headers: t ? { Authorization: "Bearer " + t } : {} });
      if (!res.ok) throw new Error("export failed");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "segev-leads-" + (status && status !== "all" ? status + "-" : "") + new Date().toISOString().slice(0, 10) + ".csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (e) { /* ignore */ }
  }

  // ---------- status helpers ----------
  const STATUS = {
    new:       { label: "חדש",       dot: "#64748B" },
    sent:      { label: "נשלח",      dot: "#16A34A" },
    bounced:   { label: "חזר",       dot: "#DC2626" },
    no_reply:  { label: "לא ענו",    dot: "#D97706" },
    replied:   { label: "ענו",       dot: "#1d4ed8" },
    queued:    { label: "בתור שליחה", dot: "#7e22ce" },
    refinding: { label: "מאתר מייל",  dot: "#0369a1" },
    removed:   { label: "הוסר",      dot: "#888" },
    callback:  { label: "לחזור אליו", dot: "#0f766e" },
  };
  const Badge = ({ s }) => html`<span class=${"badge " + s}>
    <span class="dot" style=${{ background: (STATUS[s] || {}).dot }}></span>${(STATUS[s] || { label: s }).label}</span>`;

  const ACTIONS = {
    login: "התחברה", logout: "התנתקה", refind: "איתור מייל מחדש",
    set_email: "עודכן מייל", queue_resend: "נכנס לתור שליחה",
    followup_draft: "הופק מייל אחרון", create_user: "נוצר משתמש",
    add_lead: "נוסף ליד", onboarding: "השלים אונבורדינג", register: "נרשם",
    change_password: "הוחלפה סיסמה", clear_drafts: "ניקוי טיוטות", agent_found: "סוכן מצא ליד", wa_lead: "ליד מקבוצת וואטסאפ",
    sent: "נשלח מייל", send_failed: "שליחה נכשלה", replied: "ענו", callback_request: "ביקשו שיחזרו", bounced: "המייל חזר", removed: "הוסר מהרשימה",
  };

  // ---------- Login / Register ----------
  function Login({ onLogin }) {
    const resetToken = (() => { try { return new URLSearchParams(window.location.search).get("reset") || ""; } catch (e) { return ""; } })();
    const [mode, setMode] = useState(resetToken ? "reset" : "login"); // login | register | forgot | reset
    const [info, setInfo] = useState("");
    const [name, setName] = useState("");
    const [business, setBusiness] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [err, setErr] = useState("");
    const [busy, setBusy] = useState(false);
    const [showPw, setShowPw] = useState(false);
    const [remember, setRemember] = useState(true);
    const reg = mode === "register";
    async function submit(e) {
      e.preventDefault();
      setErr(""); setInfo(""); setBusy(true);
      try {
        if (mode === "forgot") {
          const r = await api("/password/forgot", { method: "POST", body: JSON.stringify({ email }) });
          setInfo(r.mail_ready
            ? "אם הכתובת רשומה אצלנו — נשלח אליה קישור לאיפוס (תקף לשעה). כדאי לבדוק גם בספאם."
            : "שליחת מיילים עדיין לא מחוברת. כתבי למנהלת המערכת (ketyse@gmail.com) והיא תנפיק לך קוד כניסה חדש.");
          setBusy(false); return;
        }
        if (mode === "reset") {
          await api("/password/reset", { method: "POST", body: JSON.stringify({ token: resetToken, new: password }) });
          try { window.history.replaceState({}, "", "/"); } catch (x) {}
          setPassword(""); setMode("login"); setInfo("הסיסמה הוחלפה. אפשר להיכנס עם הסיסמה החדשה."); setBusy(false); return;
        }
        const body = reg
          ? { name, email, password, business_name: business }
          : { email, password };
        const r = await api(reg ? "/register" : "/login", { method: "POST", body: JSON.stringify(body) });
        token.set(r.token);
        onLogin(r.user);
      } catch (ex) { setErr(ex.message); } finally { setBusy(false); }
    }
    return html`
      <div class="entry">
        <div class="entry-hero">
          <div class="logo-lg"><img class="logo-img" src="/logo.svg" alt="Segev" /></div>
          <h1>מערכת הלידים החכמה לעסק שלך</h1>
          <p class="entry-sub">נרשמים, מספרים לנו על העסק — והמערכת מביאה לכם לידים אמיתיים, עם פנייה מוכנה לכל אחד, ומעקב עד סגירה.</p>
          <ul class="entry-benefits">
            <li><span>🎯</span> מאתרים לידים אמיתיים לפי התחום והאזור שלך</li>
            <li><span>✍️</span> פנייה מוכנה בסגנון שלך — אתם מאשרים לפני שליחה</li>
            <li><span>📊</span> מעקב, תזכורות וייצוא לאקסל</li>
          </ul>
          <div class="entry-note">הרשמה חינם · שתי שאלות קצרות על העסק · מתחילים מיד</div>
        </div>

        <form class="login-card" onSubmit=${submit}>
          <div class="brand">
            <div class="logo"><img class="logo-img" src="/logo.svg" alt="Segev" /></div>
            <h1>${reg ? "פתיחת חשבון לעסק" : mode === "forgot" ? "שכחתי סיסמה" : mode === "reset" ? "בחירת סיסמה חדשה" : "כניסה למערכת"}</h1>
            <p>${reg ? "ממלאים פרטים ומתחילים לקבל לידים" : mode === "forgot" ? "נשלח קישור לאיפוס למייל שלך" : mode === "reset" ? "לפחות 8 תווים" : "ברוכים השבים"}</p>
          </div>
          ${err && html`<div class="err">${err}</div>`}
          ${info && html`<div class="notice">${info}</div>`}
          ${reg && html`<div class="field"><label>שם מלא</label>
            <input value=${name} onInput=${(e) => setName(e.target.value)} required /></div>`}
          ${reg && html`<div class="field"><label>שם העסק</label>
            <input value=${business} onInput=${(e) => setBusiness(e.target.value)} placeholder="לדוגמה: מלון X / חברת Y" /></div>`}
          ${mode !== "reset" && html`<div class="field">
            <label>אימייל</label>
            <input type="email" value=${email} onInput=${(e) => setEmail(e.target.value)} dir="ltr" required />
          </div>`}
          ${mode !== "forgot" && html`<div class="field">
            <label>${mode === "reset" ? "סיסמה חדשה" : "סיסמה"}</label>
            <div class="pw-wrap">
              <input type=${showPw ? "text" : "password"} value=${password} onInput=${(e) => setPassword(e.target.value)} required />
              <button type="button" class="pw-toggle" onClick=${() => setShowPw(!showPw)} title=${showPw ? "הסתר" : "הצג"}>${showPw ? "הסתר" : "הצג"}</button>
            </div>
          </div>`}
          ${mode === "login" && html`<div class="login-row">
            <label class="switchrow" style=${{ fontSize: "13px" }}>
              <input type="checkbox" checked=${remember} onChange=${(e) => setRemember(e.target.checked)} /> זכור אותי
            </label>
            <a href="#" onClick=${(e) => { e.preventDefault(); setErr(""); setInfo(""); setMode("forgot"); }}>שכחתי סיסמה</a>
          </div>`}
          <button class="btn block" disabled=${busy}>${busy ? "רגע…" : (reg ? "הרשמה והתחלה →" : mode === "forgot" ? "שליחת קישור לאיפוס" : mode === "reset" ? "שמירת הסיסמה החדשה" : "כניסה")}</button>
          <div class="hint">
            ${mode === "forgot" || mode === "reset"
              ? html`<a href="#" onClick=${(e) => { e.preventDefault(); setErr(""); setInfo(""); setMode("login"); }}>חזרה לכניסה</a>`
              : reg
              ? html`כבר יש לכם חשבון? <a href="#" onClick=${(e) => { e.preventDefault(); setErr(""); setMode("login"); }}>כניסה</a>`
              : html`עסק חדש? <a href="#" onClick=${(e) => { e.preventDefault(); setErr(""); setMode("register"); }}>פתיחת חשבון וקבלת לידים</a>`}
          </div>
        </form>
      </div>`;
  }

  // ---------- Onboarding wizard ----------
  const BUSINESS_TYPES = ["מלונאות", "קוסמטיקה", "מזון ומשקאות", "אלקטרוניקה", "קליניקה / בריאות", "שיווק ופרסום", "אחר"];
  const SECTOR_OPTS = ["מלונות", "יבואנים / מפיצים", "חברות B2B", "קליניקות", "ציוד רפואי", "מסעדנות", "קוסמטיקה", "הייטק"];
  function Onboarding({ user, onDone }) {
    const [step, setStep] = useState(1);
    const [businessType, setBusinessType] = useState("");
    const [businessName, setBusinessName] = useState("");
    const [sectors, setSectors] = useState([]);
    const [regions, setRegions] = useState("");
    const [goal, setGoal] = useState("");
    const [wantsText, setWantsText] = useState("");
    const [agentInstructions, setAgentInstructions] = useState("");
    const [dailyEnabled, setDailyEnabled] = useState(false);
    const [dailyTime, setDailyTime] = useState("08:00");
    const [busy, setBusy] = useState(false);
    const [err, setErr] = useState("");
    function toggleSector(s) {
      setSectors((cur) => cur.includes(s) ? cur.filter((x) => x !== s) : [...cur, s]);
    }
    async function finish() {
      setErr(""); setBusy(true);
      try {
        await api("/profile", { method: "POST", body: JSON.stringify({
          business_name: businessName, business_type: businessType,
          target_sectors: sectors, regions, goal,
          wants_text: wantsText, agent_instructions: agentInstructions,
          daily_enabled: dailyEnabled, daily_time: dailyTime,
        }) });
        onDone();
      } catch (ex) { setErr(ex.message); setBusy(false); }
    }
    return html`
      <div class="login-wrap">
        <div class="login-card" style=${{ maxWidth: "460px" }}>
          <div class="brand"><div class="logo"><img class="logo-img" src="/logo.svg" alt="Segev" /></div>
            <h1>ברוכה הבאה, ${user.name}</h1>
            <p>שתי שאלות קצרות ומתחילים</p></div>
          ${err && html`<div class="err">${err}</div>`}
          ${step === 1 ? html`
            <div class="field"><label>איזה עסק את/ה?</label>
              <div class="chips">${BUSINESS_TYPES.map((t) => html`
                <button type="button" key=${t} class=${"chip" + (businessType === t ? " on" : "")}
                  onClick=${() => setBusinessType(t)}>${t}</button>`)}</div>
            </div>
            <div class="field"><label>שם העסק</label>
              <input value=${businessName} onInput=${(e) => setBusinessName(e.target.value)} placeholder="שם החברה / המותג" /></div>
            <button class="btn block" disabled=${!businessType} onClick=${() => setStep(2)}>המשך →</button>
          ` : html`
            <div class="field"><label>אילו לידים את/ה רוצה? (אפשר כמה)</label>
              <div class="chips">${SECTOR_OPTS.map((s) => html`
                <button type="button" key=${s} class=${"chip" + (sectors.includes(s) ? " on" : "")}
                  onClick=${() => toggleSector(s)}>${s}</button>`)}</div>
            </div>
            <div class="field"><label>אזורים (אופציונלי)</label>
              <input value=${regions} onInput=${(e) => setRegions(e.target.value)} placeholder="לדוגמה: כל הארץ / צפון / מרכז" /></div>
            <div class="field"><label>מה המטרה? (אופציונלי)</label>
              <input value=${goal} onInput=${(e) => setGoal(e.target.value)} placeholder="לדוגמה: לקבוע 5 פגישות בחודש" /></div>
            <div class="field"><label>תאר/י בחופשיות אילו לידים את/ה רוצה</label>
              <textarea class="ta" value=${wantsText} onInput=${(e) => setWantsText(e.target.value)}
                placeholder="לדוגמה: מלונות בוטיק בצפון עם 20-60 חדרים, או יבואני קוסמטיקה שמחפשים מפיצים"></textarea></div>
            <div class="field"><label>הוראות לסוכן (איך לעבוד, מהיכן, מה להימנע)</label>
              <textarea class="ta" value=${agentInstructions} onInput=${(e) => setAgentInstructions(e.target.value)}
                placeholder="לדוגמה: רק עסקים פעילים, לא לפנות למתחרים, להתמקד בלינקדאין ובאתרי החברות"></textarea></div>
            <div class="field"><label>לקבל לידים חדשים כל יום?</label>
              <label class="switchrow">
                <input type="checkbox" checked=${dailyEnabled} onChange=${(e) => setDailyEnabled(e.target.checked)} />
                <span>כן, כל יום בשעה</span>
                <input type="time" class="timein" value=${dailyTime} onInput=${(e) => setDailyTime(e.target.value)} disabled=${!dailyEnabled} />
              </label>
              <div class="hint" style=${{ textAlign: "start", marginTop: "4px" }}>המערכת תאתר לך לידים חדשים ותכין פנייה — ואת מאשרת.</div>
            </div>
            <div class="row-actions" style=${{ gap: "8px" }}>
              <button class="btn ghost" onClick=${() => setStep(1)}>← חזרה</button>
              <button class="btn" style=${{ flex: 1 }} disabled=${busy || sectors.length === 0} onClick=${finish}>
                ${busy ? "מתחילים…" : "סיום — התחל/י לעבוד"}</button>
            </div>
          `}
          <div class="hint">${step}/2</div>
        </div>
      </div>`;
  }

  // ---------- Stat tiles ----------
  function Stats({ stats }) {
    if (!stats) return null;
    const items = [
      { k: "total", l: "סה״כ לידים", dot: "#C9A96E", ic: "◉" },
      { k: "new", l: "לא נשלחו", dot: STATUS.new.dot, ic: "✦" },
      { k: "sent", l: "נשלחו", dot: STATUS.sent.dot, ic: "✉" },
      { k: "no_reply", l: "ללא מענה", dot: STATUS.no_reply.dot, ic: "⏳" },
      { k: "replied", l: "ענו", dot: STATUS.replied.dot, ic: "↩" },
    ];
    return html`<div class="stats">${items.map((i) => html`
      <div class="tile" key=${i.k}>
        <div class="tile-row"><div class="n">${stats[i.k] ?? 0}</div><span class="tile-ic" style=${{ color: i.dot }}>${i.ic}</span></div>
        <div class="l"><span class="dot" style=${{ background: i.dot }}></span>${i.l}</div>
      </div>`)}</div>`;
  }

  // Build a wa.me link from an Israeli phone (0XX… → 972XX…).
  function waLink(phone) {
    const d = String(phone || "").replace(/\D/g, "");
    if (!d) return "";
    const intl = d.startsWith("972") ? d : d.replace(/^0/, "972");
    return "https://wa.me/" + intl;
  }

  // ---------- Add-lead modal ----------
  function AddLeadModal({ onClose, onSaved }) {
    const [f, setF] = useState({ company: "", contact: "", role: "", phone: "", email: "", linkedin: "", sector: "", city: "", notes: "", source_url: "" });
    const [err, setErr] = useState("");
    const [busy, setBusy] = useState(false);
    const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
    async function save() {
      if (!f.company.trim()) { setErr("צריך לפחות שם עסק / ליד"); return; }
      setErr(""); setBusy(true);
      try { await api("/leads", { method: "POST", body: JSON.stringify(f) }); onSaved(); }
      catch (ex) { setErr(ex.message); setBusy(false); }
    }
    return html`<div class="modal-bg" onClick=${onClose}>
      <div class="modal" onClick=${(e) => e.stopPropagation()}>
        <div class="m-head"><h3>הוספת ליד חדש</h3><button class="btn sm ghost" onClick=${onClose}>סגירה</button></div>
        <div class="m-body">
          ${err && html`<div class="err">${err}</div>`}
          <div class="field"><label>שם העסק / הליד *</label><input value=${f.company} onInput=${set("company")} placeholder="לדוגמה: רוני — מחפשת עוזרת בדרך" /></div>
          <div style=${{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
            <div class="field" style=${{ flex: "1 1 180px" }}><label>איש קשר</label><input value=${f.contact} onInput=${set("contact")} /></div>
            <div class="field" style=${{ flex: "1 1 180px" }}><label>תפקיד</label><input value=${f.role} onInput=${set("role")} /></div>
          </div>
          <div style=${{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
            <div class="field" style=${{ flex: "1 1 180px" }}><label>טלפון / וואטסאפ</label><input value=${f.phone} onInput=${set("phone")} dir="ltr" placeholder="052-6116361" /></div>
            <div class="field" style=${{ flex: "1 1 180px" }}><label>מייל</label><input value=${f.email} onInput=${set("email")} dir="ltr" /></div>
          </div>
          <div class="field"><label>לינקדאין</label><input value=${f.linkedin} onInput=${set("linkedin")} dir="ltr" /></div>
          <div style=${{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
            <div class="field" style=${{ flex: "1 1 180px" }}><label>תחום</label><input value=${f.sector} onInput=${set("sector")} /></div>
            <div class="field" style=${{ flex: "1 1 180px" }}><label>עיר</label><input value=${f.city} onInput=${set("city")} /></div>
          </div>
          <div class="field"><label>מקור (קישור)</label><input value=${f.source_url} onInput=${set("source_url")} dir="ltr" placeholder="קישור לפוסט/מודעה" /></div>
          <div class="field"><label>הערות / זווית פנייה</label><textarea class="ta" value=${f.notes} onInput=${set("notes")}></textarea></div>
        </div>
        <div class="m-foot">
          <button class="btn" disabled=${busy} onClick=${save}>${busy ? "שומר…" : "הוסף ליד"}</button>
          <button class="btn ghost" onClick=${onClose}>ביטול</button>
        </div>
      </div>
    </div>`;
  }

  // ---------- Leads table ----------
  function LeadsTable({ onAction }) {
    const [offer, setOffer] = useState(null);
    const [record, setRecord] = useState(null);
    const [leads, setLeads] = useState(null);
    const [status, setStatus] = useState("all");
    const [q, setQ] = useState("");
    const [adding, setAdding] = useState(false);
    const [page, setPage] = useState(0);
    const [total, setTotal] = useState(0);
    const PAGE = 50;
    const load = useCallback(async (p) => {
      const pg = typeof p === "number" ? p : page;
      setLeads(null);
      const r = await api("/leads?status=" + encodeURIComponent(status) + "&q=" + encodeURIComponent(q) + "&limit=" + PAGE + "&offset=" + (pg * PAGE));
      setLeads(r.leads); setTotal(r.total);
    }, [status, q, page]);
    useEffect(() => { setPage(0); load(0); }, [status]);
    function goPage(p) { setPage(p); load(p); window.scrollTo({ top: 0, behavior: "smooth" }); }
    const filters = [["all", "הכל"], ["new", "לא נשלחו"], ["sent", "נשלחו"], ["no_reply", "ללא מענה"], ["replied", "ענו"], ["bounced", "חזרו"]];

    async function act(lead, kind) {
      await onAction(lead, kind);
      load();
    }
    return html`
      <div class="card">
        <div class="head"><h2>מרכז לידים</h2>
          <div style=${{ display: "flex", gap: "8px", alignItems: "center" }}>
            <span class="muted">${leads ? (total + (status === "new" ? " לידים שלא נשלחו" : " רשומות")) : ""}</span>
            <button class="btn sm" onClick=${() => setAdding(true)}>➕ ליד חדש</button>
            <button class="btn sm ghost" onClick=${() => exportLeadsCsv(status, q)} title="ייצוא הרשימה הנוכחית לאקסל/CSV">⬇ ייצוא לרשימה</button>
          </div></div>
        <div class="toolbar">
          ${filters.map(([v, l]) => html`<button key=${v} class=${"tab" + (status === v ? " active" : "")} onClick=${() => setStatus(v)}>${l}</button>`)}
          <input class="search" placeholder="חיפוש חברה / מייל / תחום…" value=${q}
            onInput=${(e) => setQ(e.target.value)} onKeyDown=${(e) => e.key === "Enter" && (setPage(0), load(0))} />
          <button class="btn sm ghost" onClick=${() => { setPage(0); load(0); }}>חיפוש</button>
        </div>
        <div class="scroll">
          ${!leads ? html`<div class="loading">טוען…</div>` : leads.length === 0
            ? html`<div class="loading">אין עדיין לידים. לחצי "➕ ליד חדש" כדי להוסיף.</div>` : html`
          <table>
            <thead><tr>
              <th>חברה</th><th>איש קשר</th><th>מייל / טלפון</th><th class="hide-sm">תחום</th><th>סטטוס</th><th>פעולות</th>
            </tr></thead>
            <tbody>
              ${leads.map((l) => html`<tr key=${l.id} class="clickable" onClick=${() => setRecord(l)}>
                <td><div class="company">${l.company}</div>
                  ${l.bounce_reason && html`<div class="reason">${l.bounce_reason}</div>`}</td>
                <td onClick=${(e) => e.stopPropagation()}>
                  ${l.contact ? html`<div class="company">${l.contact}</div>` : html`<div class="email">—</div>`}
                  ${l.role && html`<div class="email">${l.role}</div>`}
                  ${l.linkedin && /^https?:\/\//i.test(l.linkedin) && html`<a class="lk" href=${l.linkedin} target="_blank" rel="noopener noreferrer">לינקדאין ↗</a>`}
                </td>
                <td onClick=${(e) => e.stopPropagation()}>
                  <div class="email">${l.email || ""}</div>
                  ${l.phone && html`<div class="email">📞 ${l.phone} · <a class="lk" href=${waLink(l.phone)} target="_blank" rel="noopener noreferrer">וואטסאפ ↗</a></div>`}
                  ${!l.email && !l.phone && html`<div class="email">—</div>`}
                </td>
                <td class="hide-sm">${l.sector || "—"}</td>
                <td><${Badge} s=${l.status} /></td>
                <td onClick=${(e) => e.stopPropagation()}><div class="row-actions">
                  ${l.status === "bounced"
                    ? html`<button class="btn sm" onClick=${() => act(l, "refind")}>אתר מייל</button>`
                    : html`<button class="btn sm ghost" onClick=${() => act(l, "followup")}>מייל אחרון</button>`}
                  ${l.email && l.status !== "bounced" && html`<button class="btn sm ghost" onClick=${() => act(l, "resend")}>שלח שוב</button>`}
                  ${l.draft && html`<button class="btn sm ghost" onClick=${() => setOffer({ to: l.email, subject: l.subject || "", body: l.draft })}>📝 ההצעה</button>`}
                  ${l.source_url && /^https?:\/\//i.test(l.source_url) && html`<a class="lk" href=${l.source_url} target="_blank" rel="noopener noreferrer" title="איפה נמצא המייל">מקור ↗</a>`}
                </div></td>
              </tr>`)}
            </tbody>
          </table>`}
        </div>
        ${leads && total > PAGE && html`<div class="pager">
          <button class="btn sm ghost" disabled=${page === 0} onClick=${() => goPage(page - 1)}>→ הקודם</button>
          <span>עמוד ${page + 1} מתוך ${Math.ceil(total / PAGE)} · ${page * PAGE + 1}–${Math.min(total, (page + 1) * PAGE)} מתוך ${total}</span>
          <button class="btn sm ghost" disabled=${(page + 1) * PAGE >= total} onClick=${() => goPage(page + 1)}>הבא ←</button>
        </div>`}
        ${adding && html`<${AddLeadModal} onClose=${() => setAdding(false)} onSaved=${() => { setAdding(false); load(); }} />`}
        ${offer && html`<${FollowupModal} draft=${offer} title="ההצעה של הסוכן — טיוטה" onClose=${() => setOffer(null)} />`}
        ${record && html`<${LeadRecordModal} lead=${record} onClose=${() => setRecord(null)} onAction=${act} />`}
      </div>`;
  }

  // ---------- Bounces ----------
  function Bounces({ onAction }) {
    const [rows, setRows] = useState(null);
    const load = useCallback(async () => { setRows(null); const r = await api("/bounces"); setRows(r.bounces); }, []);
    useEffect(() => { load(); }, []);
    async function act(lead, kind) { await onAction(lead, kind); load(); }
    return html`
      <div class="card">
        <div class="head"><h2>מיילים שחזרו</h2><span class="muted">${rows ? rows.length + " כתובות" : ""}</span></div>
        <div class="scroll">
          ${!rows ? html`<div class="loading">טוען…</div>` : rows.length === 0
            ? html`<div class="loading">אין מיילים שחזרו 🎉</div>`
            : html`<table>
            <thead><tr><th>חברה</th><th>מייל שנכשל</th><th>הסיבה</th><th>פעולה</th></tr></thead>
            <tbody>${rows.map((l) => html`<tr key=${l.id}>
              <td><div class="company">${l.company}</div></td>
              <td><div class="email">${l.email}</div></td>
              <td><span class="reason">${l.bounce_reason || "—"}</span></td>
              <td><button class="btn sm" onClick=${() => act(l, "refind")}>אתר מייל חדש</button></td>
            </tr>`)}</tbody></table>`}
        </div>
      </div>`;
  }

  // ---------- Activity ----------
  function Activity() {
    const [rows, setRows] = useState(null);
    useEffect(() => { api("/activity").then((r) => setRows(r.activity)); }, []);
    return html`
      <div class="card">
        <div class="head"><h2>יומן פעילות</h2><span class="muted">כל הפעולות במערכת</span></div>
        ${!rows ? html`<div class="loading">טוען…</div>` : rows.length === 0
          ? html`<div class="loading">עדיין אין פעילות</div>`
          : html`<ul class="feed">${rows.map((a) => html`<li key=${a.id}>
              <span class="act">${ACTIONS[a.action] || a.action}</span>
              <span>${a.company || a.detail || ""}</span>
              <span class="time">${(a.created_at || "").replace("T", " ")}</span>
            </li>`)}</ul>`}
      </div>`;
  }

  // ---------- Users (admin) ----------
  function Users() {
    const [rows, setRows] = useState(null);
    const [form, setForm] = useState({ name: "", email: "", role: "agent" });
    const [made, setMade] = useState(null);
    const [err, setErr] = useState("");
    const load = useCallback(async () => { const r = await api("/users"); setRows(r.users); }, []);
    useEffect(() => { load(); }, []);
    async function resetUser(u) {
      if (!window.confirm("להנפיק ל-" + u.name + " קוד כניסה חדש? הסיסמה הקודמת תפסיק לעבוד והמכשירים שלו יתנתקו.")) return;
      setErr(""); setMade(null);
      try { const r = await api("/users/" + u.id + "/reset", { method: "POST" }); setMade(r.user); load(); }
      catch (ex) { setErr(ex.message); }
    }
    async function create(e) {
      e.preventDefault(); setErr(""); setMade(null);
      try {
        const r = await api("/users", { method: "POST", body: JSON.stringify(form) });
        setMade(r.user); setForm({ name: "", email: "", role: "agent" }); load();
      } catch (ex) { setErr(ex.message); }
    }
    return html`
      <div class="card">
        <div class="head"><h2>משתמשים</h2><span class="muted">חיבור יוזרים עם קוד גישה</span></div>
        <div style=${{ padding: "16px 18px" }}>
          ${err && html`<div class="err">${err}</div>`}
          ${made && html`<div class="notice">נוצר משתמש <b>${made.name}</b> · ${made.email} · קוד גישה: <span class="code">${made.access_code}</span> — זה גם הסיסמה הראשונית.</div>`}
          <form onSubmit=${create} style=${{ display: "flex", gap: "8px", flexWrap: "wrap", alignItems: "flex-end" }}>
            <div class="field" style=${{ margin: 0, flex: "1 1 160px" }}><label>שם</label>
              <input value=${form.name} onInput=${(e) => setForm({ ...form, name: e.target.value })} required /></div>
            <div class="field" style=${{ margin: 0, flex: "1 1 200px" }}><label>אימייל</label>
              <input type="email" dir="ltr" value=${form.email} onInput=${(e) => setForm({ ...form, email: e.target.value })} required /></div>
            <button class="btn">צור קוד גישה</button>
          </form>
        </div>
        <div class="scroll">
          ${!rows ? html`<div class="loading">טוען…</div>` : html`<table>
            <thead><tr><th>שם</th><th>אימייל</th><th>תפקיד</th><th>קוד</th><th>סיסמה</th></tr></thead>
            <tbody>${rows.map((u) => html`<tr key=${u.id}>
              <td><div class="company">${u.name}</div></td>
              <td><div class="email">${u.email}</div></td>
              <td>${u.role === "admin" ? "מנהלת" : u.role === "client" ? "לקוח" : "סוכן"}</td>
              <td><span class="code">${u.access_code || "—"}</span></td>
              <td>${u.role !== "admin" && html`<button class="btn sm ghost" onClick=${() => resetUser(u)}>קוד כניסה חדש</button>`}</td>
            </tr>`)}</tbody></table>`}
        </div>
      </div>`;
  }

  // ---------- Send approval (per list, documented) ----------
  function SendApproval() {
    const [view, setView] = useState("ready");
    const [data, setData] = useState(null);
    const [page, setPage] = useState(0);
    const [sel, setSel] = useState({});
    const [open, setOpen] = useState(null);
    const [msg, setMsg] = useState(null);
    const [busy, setBusy] = useState(false);
    const PAGE = 20;
    const load = useCallback(async (v, p) => {
      setData(null);
      try { setData(await api("/send/queue?view=" + v + "&limit=" + PAGE + "&offset=" + (p * PAGE))); }
      catch (e) { setMsg({ ok: false, text: e.message }); setData({ leads: [], counts: {} }); }
    }, []);
    useEffect(() => { setPage(0); setSel({}); load(view, 0); }, [view]);
    const chosen = Object.keys(sel).filter((k) => sel[k]).map(Number);
    const counts = (data && data.counts) || {};
    async function act(path, body, okText) {
      setBusy(true); setMsg(null);
      try {
        const r = await api(path, { method: "POST", body: JSON.stringify(body) });
        setMsg({ ok: true, text: okText(r) }); setSel({}); await load(view, page);
      } catch (e) { setMsg({ ok: false, text: e.message }); }
      setBusy(false);
    }
    const allOnPage = data && data.leads.length > 0 && data.leads.every((l) => sel[l.id]);
    function toggleAll() {
      const n = { ...sel };
      data.leads.forEach((l) => { n[l.id] = !allOnPage; });
      setSel(n);
    }
    const total = view === "ready" ? counts.ready : view === "approved" ? counts.approved : counts.nodraft;
    return html`
      <div class="card">
        <div class="head"><h2>אישור שליחה</h2><span class="muted">שום הודעה לא נשלחת בלי האישור שלך כאן</span></div>
        <div style=${{ padding: "14px 18px" }}>
          <div class="send-state">
            <div class=${"pill " + (data && data.mailbox_connected ? "ok" : "warn")}>
              ${data ? (data.mailbox_connected ? "תיבת המייל מחוברת" : "תיבת המייל עדיין לא מחוברת — אישור נשמר, אבל לא יישלח כלום עד שתתחבר") : "בודק…"}
            </div>
            ${data && data.paused && html`<div class="pill warn">השליחה עצורה (עצירת חירום)</div>`}
            ${data && html`<div class="pill">קצב: עד ${data.daily_cap} ביום · בשעות עבודה בלבד</div>`}
          </div>
          ${msg && html`<div class=${msg.ok ? "notice" : "err"}>${msg.text}</div>`}
          <div class="toolbar" style=${{ padding: "10px 0" }}>
            ${[["ready", "מחכים לאישור" + (counts.ready != null ? " (" + counts.ready + ")" : "")],
               ["approved", "אושרו וממתינים לשליחה" + (counts.approved != null ? " (" + counts.approved + ")" : "")],
               ["nodraft", "בלי טיוטה" + (counts.nodraft != null ? " (" + counts.nodraft + ")" : "")]]
              .map(([v, l]) => html`<button key=${v} class=${"tab" + (view === v ? " active" : "")} onClick=${() => setView(v)}>${l}</button>`)}
          </div>
          ${view === "nodraft" && html`<div class="notice">ללידים האלה אין עדיין נוסח פנייה. "הכנת טיוטות" ממלאת להם את ההצעה של הסוכן שמצא אותם — אחר כך הם יופיעו ב"מחכים לאישור" וכך תראי כל נוסח לפני שהוא יוצא.
            <div style=${{ marginTop: "8px" }}><button class="btn sm" disabled=${busy || !counts.nodraft} onClick=${() => act("/send/prepare", {}, (r) => "הוכנו " + r.prepared + " טיוטות" + (r.skipped ? " · " + r.skipped + " דולגו (אין הצעה מתאימה)" : ""))}>הכנת טיוטות (עד 100 בכל לחיצה)</button></div></div>`}
          ${view === "ready" && html`<div class="row-actions" style=${{ gap: "8px", flexWrap: "wrap", marginBottom: "10px" }}>
            <button class="btn sm ghost" onClick=${toggleAll} disabled=${!data || !data.leads.length}>${allOnPage ? "ביטול סימון העמוד" : "סימון כל העמוד"}</button>
            <button class="btn" disabled=${busy || !chosen.length}
              onClick=${() => window.confirm("לאשר שליחה ל-" + chosen.length + " לידים? ההודעות יישלחו לאט, בשעות עבודה, בתקרה היומית.") && act("/send/approve", { ids: chosen }, (r) => "אושרו " + r.approved + " לידים (אצווה #" + r.batch + ")")}>
              ✔ אישור שליחה ל-${chosen.length} שנבחרו</button>
          </div>`}
          ${view === "approved" && html`<div class="row-actions" style=${{ marginBottom: "10px" }}>
            <button class="btn sm ghost" disabled=${busy || !counts.approved}
              onClick=${() => window.confirm("לבטל את האישור לכל מי שעוד לא נשלח?") && act("/send/revoke", { all: true }, (r) => "בוטל אישור ל-" + r.revoked + " לידים")}>ביטול אישור לכולם</button>
          </div>`}
        </div>
        <div class="scroll">
          ${!data ? html`<div class="loading">טוען…</div>` : data.leads.length === 0
            ? html`<div class="loading">${view === "ready" ? "אין כרגע לידים שמחכים לאישור." : view === "approved" ? "לא אושר דבר — אין מה שמחכה לשליחה." : "כל הלידים עם מייל כבר עם טיוטה."}</div>`
            : html`<table>
              <thead><tr>${view === "ready" && html`<th></th>`}<th>חברה</th><th>מייל</th><th class="hide-sm">תחום · עיר</th><th>הנוסח</th>${view === "approved" && html`<th></th>`}</tr></thead>
              <tbody>${data.leads.map((l) => html`<${React.Fragment} key=${l.id}>
                <tr>
                  ${view === "ready" && html`<td><input type="checkbox" checked=${!!sel[l.id]} onChange=${(e) => setSel({ ...sel, [l.id]: e.target.checked })} /></td>`}
                  <td><div class="company">${l.company}</div></td>
                  <td><div class="email">${l.email}</div></td>
                  <td class="hide-sm">${l.sector || "—"}${l.city ? " · " + l.city : ""}</td>
                  <td><button class="btn sm ghost" onClick=${() => setOpen(open === l.id ? null : l.id)}>${open === l.id ? "הסתרה" : "הצגת הנוסח"}</button></td>
                  ${view === "approved" && html`<td><button class="btn sm ghost" disabled=${busy} onClick=${() => act("/send/revoke", { ids: [l.id] }, () => "האישור בוטל")}>ביטול</button></td>`}
                </tr>
                ${open === l.id && html`<tr><td colspan="6"><div class="draft-box"><div><b>נושא: ${l.subject}</b></div><div class="draft-text">${l.draft}</div></div></td></tr>`}
              <//>`)}</tbody></table>`}
        </div>
        ${data && total > PAGE && html`<div class="pager">
          <button class="btn sm ghost" disabled=${page === 0} onClick=${() => { setPage(page - 1); load(view, page - 1); }}>→ הקודם</button>
          <span>עמוד ${page + 1} מתוך ${Math.ceil(total / PAGE)}</span>
          <button class="btn sm ghost" disabled=${(page + 1) * PAGE >= total} onClick=${() => { setPage(page + 1); load(view, page + 1); }}>הבא ←</button>
        </div>`}
      </div>`;
  }

  // ---------- Follow-up modal ----------
  function FollowupModal({ draft, onClose, title }) {
    const [copied, setCopied] = useState(false);
    function copy() {
      try { navigator.clipboard.writeText(draft.subject + "\n\n" + draft.body); setCopied(true); } catch (e) {}
    }
    return html`<div class="modal-bg" onClick=${onClose}>
      <div class="modal" onClick=${(e) => e.stopPropagation()}>
        <div class="m-head"><h3>${title || "מייל אחרון — טיוטה"}</h3><button class="btn sm ghost" onClick=${onClose}>סגירה</button></div>
        <div class="m-body">
          <div class="notice">זו טיוטה בלבד. שום דבר לא נשלח ללא אישורך ומקור שליחה מוגדר.</div>
          <div class="kv">אל: <b dir="ltr">${draft.to || "—"}</b></div>
          <div class="kv">נושא: <b>${draft.subject}</b></div>
          <textarea readonly>${draft.body}</textarea>
        </div>
        <div class="m-foot">
          <button class="btn" onClick=${copy}>${copied ? "הועתק ✓" : "העתק טקסט"}</button>
          <button class="btn ghost" onClick=${onClose}>סגור</button>
        </div>
      </div>
    </div>`;
  }

  // ---------- Lead record (CRM-style) ----------
  function LeadRecordModal({ lead, onClose, onAction }) {
    const [copied, setCopied] = useState(false);
    function copyEmail() {
      try { navigator.clipboard.writeText(lead.email || ""); setCopied(true); setTimeout(() => setCopied(false), 1400); } catch (e) {}
    }
    const rows = [
      ["תחום", lead.sector], ["עיר", lead.city], ["איש קשר", lead.contact], ["תפקיד", lead.role],
      ["טלפון", lead.phone], ["נוצר", (lead.created_at || "").replace("T", " ")], ["עודכן", (lead.updated_at || "").replace("T", " ")],
    ].filter((r) => r[1]);
    return html`<div class="modal-bg" onClick=${onClose}>
      <div class="modal record" onClick=${(e) => e.stopPropagation()}>
        <div class="m-head">
          <div><h3>${lead.company}</h3><div class="rec-sub">${lead.sector || ""}${lead.city ? " · " + lead.city : ""}</div></div>
          <button class="btn sm ghost" onClick=${onClose}>סגירה</button>
        </div>
        <div class="m-body">
          <div class="rec-top">
            <${Badge} s=${lead.status} />
            ${lead.email && html`<span class="rec-mail" dir="ltr">${lead.email}</span>`}
          </div>
          <div class="rec-grid">
            ${rows.map((r) => html`<div class="rec-cell"><span class="rec-k">${r[0]}</span><span class="rec-v">${r[1]}</span></div>`)}
          </div>
          ${lead.bounce_reason && html`<div class="err" style=${{ marginTop: "12px" }}>סיבת חזרה: ${lead.bounce_reason}</div>`}
          ${lead.notes && html`<div class="rec-notes"><span class="rec-k">הערות</span><div>${lead.notes}</div></div>`}
          ${lead.draft && html`<div class="rec-notes"><span class="rec-k">טיוטת הצעה</span><div class="rec-draft">${lead.draft}</div></div>`}
          <div class="rec-actions">
            ${lead.email && html`<button class="btn sm ghost" onClick=${copyEmail}>${copied ? "הועתק ✓" : "העתק מייל"}</button>`}
            ${lead.phone && html`<a class="btn sm ghost" href=${waLink(lead.phone)} target="_blank" rel="noopener noreferrer">וואטסאפ</a>`}
            ${lead.source_url && /^https?:\/\//i.test(lead.source_url) && html`<a class="btn sm ghost" href=${lead.source_url} target="_blank" rel="noopener noreferrer">מקור</a>`}
          </div>
        </div>
        <div class="m-foot">
          ${lead.status === "bounced"
            ? html`<button class="btn" onClick=${() => { onAction(lead, "refind"); onClose(); }}>אתר מייל</button>`
            : html`<button class="btn" onClick=${() => { onAction(lead, "followup"); onClose(); }}>מייל אחרון</button>`}
          ${lead.email && lead.status !== "bounced" && html`<button class="btn ghost" onClick=${() => { onAction(lead, "resend"); onClose(); }}>שלח שוב</button>`}
          <button class="btn ghost" onClick=${onClose}>סגור</button>
        </div>
      </div>
    </div>`;
  }

  // ---------- Client welcome / how it works ----------
  function ClientWelcome({ profile }) {
    const sectors = (profile && profile.target_sectors) || [];
    return html`
      <div class="card" style=${{ background: "linear-gradient(180deg,#fff,#faf8f4)" }}>
        <div class="head"><h2>המערכת מתחילה לעבוד עבורך 🚀</h2></div>
        <div style=${{ padding: "16px 18px" }}>
          <div class="kv">העסק שלך: <b>${(profile && profile.business_name) || "—"}</b> · ${(profile && profile.business_type) || ""}</div>
          <div class="kv">לידים שביקשת: <b>${sectors.length ? sectors.join(" · ") : "—"}</b></div>
          ${profile && profile.daily_enabled ? html`<div class="kv">לידים יומיים: <b>כל יום בשעה ${profile.daily_time || "08:00"}</b> ⏰</div>` : ""}
          <div class="steps">
            <div class="stepc"><span class="num">1</span> מאתרים לידים אמיתיים לפי מה שבחרת</div>
            <div class="stepc"><span class="num">2</span> מכינים לכל ליד פנייה מותאמת — את מאשרת</div>
            <div class="stepc"><span class="num">3</span> שולחים, עוקבים, ומסירים מי שלא רלוונטי — אוטומטית</div>
          </div>
          <div class="notice">הלידים הראשונים שלך יופיעו כאן בלוח ברגע שהאיתור מתחיל. בלי להמציא — רק כתובות אמיתיות.</div>
          <div class="kv" style=${{ marginTop: "10px" }}>סטטוס החשבון: <b>פעיל</b> · פרטי העסק נשמרו · חבילות ונקודות יתווספו בהמשך — עד אז אין שום חיוב.</div>
        </div>
      </div>`;
  }

  // ---------- AI Agents Connection & Auth Hub ----------
  const PLATFORMS = ["Base44", "Make", "n8n", "Dify", "Zapier", "Claude", "אחר"];
  // תבניות תפקיד: ממלאות את שדה ההוראות. אפשר לערוך הכל אחר כך.
  const ROLE_PRESETS = [
    ["מזכירה", "תפקיד: מזכירה דיגיטלית של העסק.\nמה היא עושה: עונה לפניות נכנסות בנימוס ובקצרה, קובעת פגישות לפי הזמינות ביומן, שולחת תזכורת לפני כל פגישה, ומסכמת בכל בוקר מה קרה ומה ממתין.\nמה היא לא עושה: לא מתחייבת על מחיר, לא שולחת הצעה ללקוח בלי אישור שלי, לא מוחקת מידע.\nמתי היא פונה אליי: כשהלקוח כועס, שואל על מחיר או חוזה, או מבקש משהו שלא הוגדר כאן."],
    ["שירות לקוחות", "תפקיד: שירות לקוחות.\nמה עושה: עונה על שאלות נפוצות לפי המידע שאני נותנת, מתעדת כל פנייה, ומעבירה אליי מה שאין לו תשובה.\nמה לא עושה: לא ממציא תשובות. אם אין מידע, אומר שיחזרו ללקוח ומעביר אליי."],
    ["מכירות ומעקב", "תפקיד: מעקב אחרי לידים.\nמה עושה: מזכיר לי לחזור לכל ליד שלא ענה אחרי 3 ימים, מכין טיוטת הודעת מעקב לאישורי, ומעדכן סטטוס.\nמה לא עושה: לא שולח שום הודעה בלי אישור שלי."],
  ];
  function AgentsHub() {
    const [agents, setAgents] = useState(null);
    const [keys, setKeys] = useState(null);
    const [addingAgent, setAddingAgent] = useState(false);
    const [genOpen, setGenOpen] = useState(false);
    const [newKey, setNewKey] = useState(null); // shown exactly once
    const [copied, setCopied] = useState("");
    const [msg, setMsg] = useState("");
    const baseUrl = window.location.origin + "/api";
    const [editing, setEditing] = useState(null); // סוכן לידים בעריכה ({} = חדש)
    const [running, setRunning] = useState(0);

    const loadAgents = useCallback(async () => { try { const r = await api("/agents"); setAgents(r.agents); } catch (e) { setAgents([]); } }, []);
    const loadKeys = useCallback(async () => { try { const r = await api("/keys"); setKeys(r.keys); } catch (e) { setKeys([]); } }, []);
    useEffect(() => { loadAgents(); loadKeys(); }, []);

    function copy(text, tag) { try { navigator.clipboard.writeText(text); setCopied(tag); setTimeout(() => setCopied(""), 1600); } catch (e) {} }
    function flash(t) { setMsg(t); setTimeout(() => setMsg(""), 3500); }

    async function testAgent(a) {
      flash("בודק חיבור ל" + a.name + "…");
      try { const r = await api("/agents/" + a.id + "/test", { method: "POST" }); flash((r.ok ? "✅ " : "⚠️ ") + r.detail); loadAgents(); }
      catch (ex) { flash("שגיאה: " + ex.message); }
    }
    const hunters = (agents || []).filter((a) => a.kind === "hunter");
    async function runNow(a) {
      setRunning(a.id); flash("הסוכן " + a.name + " מחפש עכשיו… (עד דקה)");
      try { const r = await api("/agents/" + a.id + "/run", { method: "POST" }); flash("✅ " + r.result); }
      catch (ex) { flash("שגיאה: " + ex.message); }
      setRunning(0); loadAgents();
    }
    async function toggleHunter(a) {
      await api("/agents/" + a.id + "/update", { method: "POST", body: JSON.stringify({ active: !Number(a.active) }) });
      loadAgents();
    }
    async function delAgent(a) { if (!confirm("למחוק את הסוכן " + a.name + "?")) return; await api("/agents/" + a.id + "/delete", { method: "POST" }); loadAgents(); }
    async function revoke(k) { if (!confirm("לבטל את המפתח " + k.name + "? סוכנים שמשתמשים בו יתנתקו.")) return; await api("/keys/" + k.id + "/revoke", { method: "POST" }); loadKeys(); }

    return html`
      <div>
        ${msg && html`<div class="notice">${msg}</div>`}

        <!-- Base URL -->
        <div class="card">
          <div class="head"><h2>כתובת המערכת (Base URL)</h2><span class="muted">זו הכתובת שהסוכנים מתחברים אליה</span></div>
          <div style=${{ padding: "16px 22px", display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" }}>
            <span class="code" style=${{ fontSize: "14px", padding: "9px 12px" }}>${baseUrl}</span>
            <button class="btn sm" onClick=${() => copy(baseUrl, "url")}>${copied === "url" ? "הועתק ✓" : "העתק"}</button>
          </div>
        </div>

        <!-- Lead hunters -->
        <div class="card">
          <div class="head"><h2>סוכני לידים — עובדים לבד כל שעה</h2>
            <button class="btn sm" onClick=${() => setEditing({})}>➕ סוכן לידים חדש</button></div>
          <div style=${{ padding: "12px 22px 4px" }}>
            <div class="notice">כל סוכן מחפש עסקים ברישומים ציבוריים, ולוקח מייל רק מהאתר של העסק או מהרישום שלו, עם קישור למקור. אין מייל מפורסם? הליד נשמר בלי מייל. אף מייל לא מומצא.</div>
          </div>
          <div style=${{ padding: "8px 22px 16px" }}>
            ${!agents ? html`<div class="loading">טוען…</div>` : hunters.length === 0
              ? html`<div class="loading">עוד אין סוכני לידים. לחצי "סוכן לידים חדש", כתבי לו מה לעשות ומה להציע, ובחרי סוגי עסקים.</div>`
              : html`<div class="agent-grid">${hunters.map((a) => html`
                <div class="agent-card" key=${a.id}>
                  <div class="agent-top">
                    <div><div class="agent-name">${a.name}</div><div class="agent-plat">${a.area || "—"}</div></div>
                    <span class="badge ${Number(a.active) ? "sent" : "bounced"}"><span class="dot"></span>${Number(a.active) ? "עובד" : "מושהה"}</span>
                  </div>
                  <div class="agent-meta">
                    <div>סוגי עסקים: <b>${a.targets || "לא נבחרו"}</b></div>
                    <div>לידים שמצא עד היום: <b>${a.found_total || 0}</b></div>
                    <div>ריצה אחרונה: ${a.last_run_at ? a.last_run_at.replace("T", " ") : "עוד לא רץ"}</div>
                    ${a.last_result && html`<div style=${{ color: "var(--ink-2, #666)" }}>${a.last_result}</div>`}
                  </div>
                  <div class="row-actions">
                    <button class="btn sm" onClick=${() => setEditing(a)}>תוכן והגדרות</button>
                    <button class="btn sm ghost" disabled=${running === a.id} onClick=${() => runNow(a)}>${running === a.id ? "מחפש…" : "הרץ עכשיו"}</button>
                    <button class="btn sm ghost" onClick=${() => toggleHunter(a)}>${Number(a.active) ? "השהיה" : "הפעלה"}</button>
                  </div>
                </div>`)}</div>`}
          </div>
        </div>

        <!-- Agents -->
        <div class="card">
          <div class="head"><h2>סוכנים חיצוניים (Make / n8n / Dify)</h2>
            <button class="btn sm" onClick=${() => setAddingAgent(true)}>➕ הוסף חיבור סוכן</button></div>
          <div style=${{ padding: "16px 22px" }}>
            ${!agents ? html`<div class="loading">טוען…</div>` : agents.length === 0
              ? html`<div class="loading">אין עדיין סוכנים. לחצי "הוסף חיבור סוכן" כדי להתחיל.</div>`
              : html`<div class="agent-grid">${agents.filter((a) => a.kind !== "hunter").map((a) => html`
                <div class="agent-card" key=${a.id}>
                  <div class="agent-top">
                    <div>
                      <div class="agent-name">${a.name}</div>
                      <div class="agent-plat">${a.platform || "—"}</div>
                    </div>
                    <span class="badge ${a.status === "connected" ? "sent" : "bounced"}">
                      <span class="dot"></span>${a.status === "connected" ? "מחובר" : "מנותק"}</span>
                  </div>
                  <div class="agent-meta">
                    <div>הרשאה: <b>${a.permissions === "read_write" ? "קריאה וכתיבה" : "קריאה בלבד"}</b></div>
                    <div>פעולה אחרונה: ${a.last_action_at ? a.last_action_at.replace("T", " ") : "—"}</div>
                    ${a.webhook_url && html`<div class="agent-wh">Webhook: <span dir="ltr">${a.webhook_url}</span></div>`}
                    ${a.instructions ? html`<div class="agent-instr">${a.instructions}</div>` : html`<div class="agent-instr none">לא הוגדרו תפקיד והוראות</div>`}
                  </div>
                  <div class="row-actions">
                    <button class="btn sm ghost" onClick=${() => testAgent(a)}>בדיקת חיבור</button>
                    <button class="btn sm ghost" onClick=${() => delAgent(a)}>מחיקה</button>
                  </div>
                </div>`)}</div>`}
          </div>
        </div>

        <!-- API keys -->
        <div class="card">
          <div class="head"><h2>מפתחות API</h2>
            <button class="btn sm" onClick=${() => setGenOpen(true)}>🔑 צור מפתח חדש</button></div>
          <div style=${{ padding: "12px 22px 4px" }}>
            <div class="notice">מפתח API מחליף את סיסמת המנהל — תני אותו לסוכן במקום הסיסמה. אפשר לבטל מפתח בכל רגע.</div>
          </div>
          <div class="scroll">
            ${!keys ? html`<div class="loading">טוען…</div>` : keys.length === 0
              ? html`<div class="loading">אין מפתחות עדיין.</div>`
              : html`<table>
                <thead><tr><th>שם</th><th>מפתח</th><th>הרשאה</th><th>שימוש אחרון</th><th>פעולה</th></tr></thead>
                <tbody>${keys.map((k) => html`<tr key=${k.id} style=${{ opacity: k.revoked ? .45 : 1 }}>
                  <td><div class="company">${k.name}</div></td>
                  <td><span class="code">${k.prefix}…••••</span></td>
                  <td>${k.permissions === "read_write" ? "קריאה+כתיבה" : "קריאה"}</td>
                  <td>${k.last_used_at ? k.last_used_at.replace("T", " ") : "לא בשימוש"}</td>
                  <td>${k.revoked ? html`<span class="badge removed">בוטל</span>` : html`<button class="btn sm ghost" onClick=${() => revoke(k)}>בטל</button>`}</td>
                </tr>`)}</tbody></table>`}
          </div>
        </div>

        ${editing && html`<${HunterModal} agent=${editing} onClose=${() => setEditing(null)} onSaved=${() => { setEditing(null); loadAgents(); flash("נשמר. הסוכן ימשיך לחפש לבד כל שעה."); }} />`}
        ${addingAgent && html`<${AddAgentModal} onClose=${() => setAddingAgent(false)} onSaved=${() => { setAddingAgent(false); loadAgents(); }} />`}
        ${genOpen && html`<${GenKeyModal} onClose=${() => setGenOpen(false)} onCreated=${(k) => { setGenOpen(false); setNewKey(k); loadKeys(); }} />`}
        ${newKey && html`<${ShowKeyModal} data=${newKey} onClose=${() => setNewKey(null)} />`}
      </div>`;
  }

  // ההצעות שהסוכן בוחר מהן לכל עסק. {הכאב} ו-{הצוות} מתמלאים לבד לפי סוג העסק.
  const DEFAULT_OFFERS = [{"name": "צוות סוכני AI לעסק", "types": [], "subject": "סוכן AI שעושה את העבודה השוטפת של העסק — ומדווח לכם כל בוקר", "text": "שלום {שם העסק},\n\n{מהאתר}\n\nאנחנו Segev MKG, מחלקת השיווק של קטי שגב. כ-15 שנה אנחנו עוסקים בפיתוח עסקי ובשיווק, והיום אנחנו בונים לעסקים צוותי סוכני AI שעושים את העבודה השוטפת — מאתרים לקוחות, עונים לפניות ומנהלים את המשרד — מסביב לשעון. את העסק שלכם אנחנו כבר מכירים: הפנייה הזו הוכנה על ידי הסוכן שלנו, שאיתר אתכם וקרא על העסק, ואנחנו רק עברנו עליה ושלחנו. בדיוק את זה הוא יכול לעשות גם עבורכם.\n\nהסוכן עובד בשלושה מישורים. איתור והרחבת לקוחות — מדי בוקר הוא מאתר לידים רלוונטיים לתחום ולאזור שלכם ממקורות ציבוריים בלבד, מכין לכל אחד פנייה מותאמת בשפה שלו, ומגיש לאישורכם לפני שליחה. מענה ושירות מסביב לשעון — הסוכן עונה לפניות בכל שעה, גם בלילה ובסוף השבוע ובכל שפה, קובע תורים ומבצע מעקב עד סגירה, כך שאף פנייה אינה נופלת בין הכיסאות. ניהול שוטף — תזכורות, מעקבים, עדכון רשומות ודוח בוקר קצר, כדי שתתחילו כל יום עם תמונה מסודרת.\n\nהניהול פשוט: אתם מכוונים את הסוכן בשיחה, אפשר אף בהודעה קולית בוואטסאפ — \"אתר לי לקוחות חדשים באזור\", \"השב למי שפנה וקבע לו פגישה\" — והוא מבצע, תמיד תחת אישורכם. שום דבר אינו יוצא ללא אישורכם.\n\nמבחינת ערך: עובד/ת במשרה עולה כ-8,000 ₪ בחודש בעלויות מעביד. צוות סוכנים מתחיל מ-1,000 ₪ לחודש, בהתאמה לצרכים, בלי ימי מחלה, בלי חופשות ובזמינות מלאה. המטרה אינה להחליף אתכם אלא להחזיר לכם זמן, ולוודא שאף הזדמנות עסקית אינה מתפספסת.\n\nצעד אחד ברור: השיבו למייל, ואכין עבורכם סריקת לקוחות לדוגמה בתחום ובאזור שתבחרו, ללא התחייבות. שיחה של 15 דקות מספיקה כדי לבדוק התאמה.\n\nבברכה,\nKety Segev\n054-3032349\nhttps://bit.ly/m/segevmastermkg\n\nזוהי הצעה חד פעמית. אם אינכם מעוניינים, השיבו \"הסר\" ותוסרו מרשימת התפוצה."}, {"name": "מטפלים וקליניקות", "types": ["פסיכותרפיסטים", "יועצים ומטפלים רגשיים", "מטפלים (קליניקה פרטית)", "רפואה משלימה", "פיזיותרפיסטים", "קלינאי תקשורת", "מרפאים בעיסוק", "קליניקות", "רופאי שיניים"], "subject": "מה הייתם עושים עם עוד שעתיים ביום, בין טיפול לטיפול?", "text": "שלום {שם העסק},\n\n{מהאתר}\n\nנעים מאוד, אני קטי שגב, בעלת SEGEV Master Marketing. כ-15 שנה אני עוסקת בפיתוח עסקי ובשיווק לעסקים, והיום אני מתכננת ובונה צוותים של סוכני AI שעושים את העבודה השוטפת של העסק.\n\nאולי תהיתם איך הגעתי דווקא אליכם, ואיך המייל הזה כל כך אישי. אז הנה סוד קטן: את העבודה עשה הסוכן המופלא שלי. הוא מצא את העסק שלכם, קרא עליו והכין לי את הפנייה, ואני רק עברתי עליה ולחצתי שלח. זה בדיוק מה שאני רוצה שיהיה גם לכם.\n\nאני מכירה את זה מבפנים, כי אני גם מטפלת: {הכאב}. ככה צוות סוכנים יכול לעבוד בקליניקה שלכם:\n{הצוות}\n\nאתם מנהלים את הצוות: שולחים הודעה קולית בוואטסאפ בין לבין, והסוכנים מכינים. שום דבר לא יוצא בלי האישור שלכם.\n\nמה זה חוסך:\n• זמן: נגיד שעה ביום על תורים, תזכורות ומיילים. זה בערך 20 שעות בחודש שחוזרות אליכם.\n• כסף: עובדת עולה כ-8,000 ₪ בחודש בעלויות מעביד. צוות דיגיטלי מתחיל מ-1,000 ₪ לחודש, בהתאמה לצרכים, בלי ימי מחלה ובלי חופשות.\n\nאפשר להתחיל בחודש ניסיון, בלי התחייבות. שיחה של 15 דקות מספיקה כדי לבדוק התאמה. מתי נוח לכם, בוקר או ערב?\n\nקטי שגב | SEGEV Master Marketing · 054-2306016\nלינקדאין: il.linkedin.com/in/ketysegev · וואטסאפ: {וואטסאפ}\n\nזוהי הצעה חד פעמית. אם אינכם מעוניינים, השיבו \"הסר\" ותוסרו מרשימת התפוצה."}, {"name": "צימרים, בתי הארחה ומלונות", "types": ["צימרים", "בתי הארחה", "מלונות"], "subject": "מי עונה לאורחים שכותבים לכם בשתיים בלילה?", "text": "שלום {שם העסק},\n\n{מהאתר}\n\nנעים מאוד, אני קטי שגב, בעלת SEGEV Master Marketing. כ-15 שנה אני עוסקת בפיתוח עסקי ובשיווק לעסקים, והיום אני מתכננת ובונה צוותים של סוכני AI שעושים את העבודה השוטפת של העסק.\n\nאולי תהיתם איך הגעתי דווקא אליכם, ואיך המייל הזה כל כך אישי. אז הנה סוד קטן: את העבודה עשה הסוכן המופלא שלי. הוא מצא את העסק שלכם, קרא עליו והכין לי את הפנייה, ואני רק עברתי עליה ולחצתי שלח. זה בדיוק מה שאני רוצה שיהיה גם לכם.\n\nכל מי שמנהל אירוח מכיר את זה: {הכאב}. ככה צוות סוכנים יכול לעבוד אצלכם, גם כשאתם ישנים:\n{הצוות}\n\nאתם מנהלים את הצוות: שולחים הודעה קולית בוואטסאפ בין לבין, והסוכנים מכינים. שום דבר לא יוצא בלי האישור שלכם.\n\nמה זה חוסך:\n• זמן: נגיד שעה ביום על תורים, תזכורות ומיילים. זה בערך 20 שעות בחודש שחוזרות אליכם.\n• כסף: עובדת עולה כ-8,000 ₪ בחודש בעלויות מעביד. צוות דיגיטלי מתחיל מ-1,000 ₪ לחודש, בהתאמה לצרכים, בלי ימי מחלה ובלי חופשות.\n\nאפשר להתחיל בחודש ניסיון, בלי התחייבות. שיחה של 15 דקות מספיקה כדי לבדוק התאמה. מתי נוח לכם, בוקר או ערב?\n\nקטי שגב | SEGEV Master Marketing · 054-2306016\nלינקדאין: il.linkedin.com/in/ketysegev · וואטסאפ: {וואטסאפ}\n\nזוהי הצעה חד פעמית. אם אינכם מעוניינים, השיבו \"הסר\" ותוסרו מרשימת התפוצה."}];
  function parseOffers(a) {
    try { const j = JSON.parse(a.offer || ""); if (Array.isArray(j) && j.length) return j; } catch (e) {}
    if (a.offer) return [{ name: "הצעה", types: [], subject: a.subject || "", text: a.offer }];
    return DEFAULT_OFFERS;
  }

  // ---------- סוכן לידים: מה לעשות, מה להציע, למי ואיפה ----------
  function HunterModal({ agent, onClose, onSaved }) {
    const isNew = !agent.id;
    const [cats, setCats] = useState([]);
    const [f, setF] = useState({
      name: agent.name || "סוכן עסקים קטנים",
      instructions: agent.instructions || "",
      targets: agent.targets || "",
      area: agent.area || "חיפה, קריית מוצקין, קריית ביאליק, קריית אתא, קריית ים",
      active: agent.id ? !!Number(agent.active) : true,
    });
    const [offers, setOffers] = useState(() => parseOffers(agent));
    const setOffer = (i, k, v) => setOffers(offers.map((o, n) => (n === i ? { ...o, [k]: v } : o)));
    const toggleOfferType = (i, c) => { const t = offers[i].types || []; setOffer(i, "types", t.includes(c) ? t.filter((x) => x !== c) : [...t, c]); };
    const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
    useEffect(() => { api("/hunt/categories").then((r) => setCats(r.categories)).catch(() => {}); }, []);
    const sel = f.targets.split(",").map((x) => x.trim()).filter(Boolean);
    const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
    function toggleCat(c) {
      const next = sel.includes(c) ? sel.filter((x) => x !== c) : [...sel, c];
      setF({ ...f, targets: next.join(", ") });
    }
    async function save() {
      if (!f.name.trim()) { setErr("צריך שם לסוכן"); return; }
      if (!sel.length) { setErr("בחרי לפחות סוג עסק אחד"); return; }
      if (!offers.some((o) => (o.text || "").trim())) { setErr("כתבי לפחות הצעה אחת"); return; }
      setErr(""); setBusy(true);
      try {
        const payload = { ...f, offer: JSON.stringify(offers), subject: (offers[0] && offers[0].subject) || "" };
        if (isNew) await api("/agents", { method: "POST", body: JSON.stringify({ ...payload, kind: "hunter" }) });
        else await api("/agents/" + agent.id + "/update", { method: "POST", body: JSON.stringify(payload) });
        onSaved();
      } catch (ex) { setErr(ex.message); setBusy(false); }
    }
    return html`<div class="modal-bg" onClick=${onClose}><div class="modal" onClick=${(e) => e.stopPropagation()}>
      <div class="m-head"><h3>${isNew ? "סוכן לידים חדש" : "תוכן והגדרות · " + agent.name}</h3><button class="btn sm ghost" onClick=${onClose}>סגירה</button></div>
      <div class="m-body">
        ${err && html`<div class="err">${err}</div>`}
        <div class="field"><label>שם הסוכן</label><input id="h-name" value=${f.name} onInput=${set("name")} /></div>
        <div class="field"><label>מה הסוכן עושה (ההוראות שלך)</label>
          <textarea id="h-instr" rows="4" value=${f.instructions} onInput=${set("instructions")} placeholder="למשל: לחפש עסקים קטנים שאין להם מענה מהיר ללקוחות. להתמקד בעסקים עם אתר. לא לפנות לרשתות גדולות."></textarea></div>
        <div class="field"><label>סוגי עסקים לחיפוש</label>
          <div class="chips">${cats.map((c) => html`<button type="button" key=${c} class=${"chip" + (sel.includes(c) ? " on" : "")} onClick=${() => toggleCat(c)}>${c}</button>`)}</div></div>
        <div class="field"><label>ערים / אזורים (מופרדים בפסיק)</label><input id="h-area" value=${f.area} onInput=${set("area")} placeholder="חיפה, קריית מוצקין, או: כל הארץ" /></div>
        <div class="field"><label>סוגי ההצעות שלך</label>
          <div class="muted" style=${{ fontSize: "13px" }}>הסוכן בוחר לכל עסק את ההצעה שסימנת לסוג שלו (או את הכללית), ומתאים אותה. {שם העסק}, {עיר}, {וואטסאפ} מתמלאים לבד. {הכאב} ו-{הצוות} = מה הבעיה של העסק ואיזה צוות סוכנים יעבוד אצלו, לפי התחום. {מהאתר} = משפט מהאתר של העסק (אם יש), אחרת השורה יורדת.</div></div>
        ${offers.map((o, i) => html`<div key=${i} style=${{ border: "1px solid var(--line, #e5e5e5)", borderRadius: "12px", padding: "12px", display: "grid", gap: "8px" }}>
          <div style=${{ display: "flex", gap: "8px", alignItems: "center" }}>
            <input id=${"o-name-" + i} class="ta" value=${o.name || ""} onInput=${(e) => setOffer(i, "name", e.target.value)} placeholder="שם ההצעה" style=${{ flex: 1, fontWeight: 600 }} />
            ${offers.length > 1 && html`<button type="button" class="btn sm ghost" onClick=${() => setOffers(offers.filter((_, n) => n !== i))}>הסרה</button>`}
          </div>
          <div class="muted" style=${{ fontSize: "13px" }}>למי ההצעה (בלי סימון = לכולם):</div>
          <div class="chips">${sel.map((c) => html`<button type="button" key=${c} class=${"chip" + ((o.types || []).includes(c) ? " on" : "")} onClick=${() => toggleOfferType(i, c)}>${c}</button>`)}</div>
          <input id=${"o-subject-" + i} class="ta" value=${o.subject || ""} onInput=${(e) => setOffer(i, "subject", e.target.value)} placeholder="נושא המייל" />
          <textarea id=${"o-text-" + i} class="ta" rows="8" value=${o.text || ""} onInput=${(e) => setOffer(i, "text", e.target.value)}></textarea>
        </div>`)}
        <div><button type="button" class="btn sm ghost" onClick=${() => setOffers([...offers, { name: "הצעה חדשה", types: [], subject: "", text: "" }])}>➕ סוג הצעה נוסף</button></div>
        <label class="check" style=${{ display: "flex", gap: "8px", alignItems: "center" }}><input id="h-active" type="checkbox" checked=${f.active} onChange=${(e) => setF({ ...f, active: e.target.checked })} /> הסוכן עובד (מחפש לבד כל שעה)</label>
      </div>
      <div class="m-foot"><button class="btn" disabled=${busy} onClick=${save}>${busy ? "שומר…" : "שמירה"}</button><button class="btn ghost" onClick=${onClose}>ביטול</button></div>
    </div></div>`;
  }

  function AddAgentModal({ onClose, onSaved }) {
    const [f, setF] = useState({ name: "", platform: "Make", permissions: "read", webhook_url: "", instructions: "" });
    const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
    const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
    async function save() {
      if (!f.name.trim()) { setErr("צריך שם לסוכן"); return; }
      setErr(""); setBusy(true);
      try { await api("/agents", { method: "POST", body: JSON.stringify(f) }); onSaved(); }
      catch (ex) { setErr(ex.message); setBusy(false); }
    }
    return html`<div class="modal-bg" onClick=${onClose}><div class="modal" onClick=${(e) => e.stopPropagation()}>
      <div class="m-head"><h3>הוספת חיבור סוכן</h3><button class="btn sm ghost" onClick=${onClose}>סגירה</button></div>
      <div class="m-body">
        ${err && html`<div class="err">${err}</div>`}
        <div class="notice">זה כרטיס <b>חיבור</b>: הסוכן עצמו רץ בפלטפורמה שבחרת (Base44, Make…) ומתחבר למערכת עם מפתח API. כאן מגדירים מה התפקיד שלו, כדי שההוראות יהיו מסודרות במקום אחד, ואפשר להעתיק אותן לפלטפורמה.</div>
        <div class="field"><label>שם הסוכן *</label><input value=${f.name} onInput=${set("name")} placeholder="לדוגמה: מזכירה" /></div>
        <div class="field"><label>תפקיד והוראות</label>
          <div class="chips" style=${{ marginBottom: "8px" }}>${ROLE_PRESETS.map(([n, t]) => html`<button type="button" key=${n} class="chip" onClick=${() => setF({ ...f, name: f.name || n, instructions: t })}>תבנית: ${n}</button>`)}</div>
          <textarea class="ta" id="a-instr" rows="7" value=${f.instructions} onInput=${set("instructions")} placeholder="מה הסוכן עושה, מה הוא לא עושה, ומתי הוא פונה אליך"></textarea></div>
        <div class="field"><label>פלטפורמה</label>
          <div class="chips">${PLATFORMS.map((p) => html`<button type="button" key=${p} class=${"chip" + (f.platform === p ? " on" : "")} onClick=${() => setF({ ...f, platform: p })}>${p}</button>`)}</div></div>
        <div class="field"><label>רמת הרשאה</label>
          <div class="chips">
            <button type="button" class=${"chip" + (f.permissions === "read" ? " on" : "")} onClick=${() => setF({ ...f, permissions: "read" })}>קריאה בלבד</button>
            <button type="button" class=${"chip" + (f.permissions === "read_write" ? " on" : "")} onClick=${() => setF({ ...f, permissions: "read_write" })}>קריאה וכתיבה</button>
          </div></div>
        <div class="field"><label>כתובת Webhook (אופציונלי)</label><input value=${f.webhook_url} onInput=${set("webhook_url")} dir="ltr" placeholder="https://hook.make.com/..." /></div>
      </div>
      <div class="m-foot"><button class="btn" disabled=${busy} onClick=${save}>${busy ? "שומר…" : "הוסף סוכן"}</button><button class="btn ghost" onClick=${onClose}>ביטול</button></div>
    </div></div>`;
  }

  function GenKeyModal({ onClose, onCreated }) {
    const [name, setName] = useState(""); const [perm, setPerm] = useState("read");
    const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
    async function gen() {
      if (!name.trim()) { setErr("צריך שם למפתח"); return; }
      setErr(""); setBusy(true);
      try { const r = await api("/keys", { method: "POST", body: JSON.stringify({ name, permissions: perm }) }); onCreated(r); }
      catch (ex) { setErr(ex.message); setBusy(false); }
    }
    return html`<div class="modal-bg" onClick=${onClose}><div class="modal" onClick=${(e) => e.stopPropagation()}>
      <div class="m-head"><h3>יצירת מפתח API</h3><button class="btn sm ghost" onClick=${onClose}>סגירה</button></div>
      <div class="m-body">
        ${err && html`<div class="err">${err}</div>`}
        <div class="field"><label>שם המפתח *</label><input value=${name} onInput=${(e) => setName(e.target.value)} placeholder="לדוגמה: מפתח ל-Make" /></div>
        <div class="field"><label>רמת הרשאה</label>
          <div class="chips">
            <button type="button" class=${"chip" + (perm === "read" ? " on" : "")} onClick=${() => setPerm("read")}>קריאה בלבד</button>
            <button type="button" class=${"chip" + (perm === "read_write" ? " on" : "")} onClick=${() => setPerm("read_write")}>קריאה וכתיבה</button>
          </div></div>
      </div>
      <div class="m-foot"><button class="btn" disabled=${busy} onClick=${gen}>${busy ? "יוצר…" : "צור מפתח"}</button><button class="btn ghost" onClick=${onClose}>ביטול</button></div>
    </div></div>`;
  }

  function ShowKeyModal({ data, onClose }) {
    const [copied, setCopied] = useState(false);
    function copy() { try { navigator.clipboard.writeText(data.key); setCopied(true); } catch (e) {} }
    return html`<div class="modal-bg" onClick=${onClose}><div class="modal" onClick=${(e) => e.stopPropagation()}>
      <div class="m-head"><h3>המפתח נוצר — ${data.name}</h3><button class="btn sm ghost" onClick=${onClose}>סגירה</button></div>
      <div class="m-body">
        <div class="err">⚠️ שמרי את המפתח עכשיו במקום מאובטח. לא ניתן יהיה לצפות בו שוב.</div>
        <div class="keybox" dir="ltr">${data.key}</div>
        <button class="btn block" onClick=${copy}>${copied ? "הועתק ✓" : "העתק מפתח"}</button>
      </div>
    </div></div>`;
  }

  // ---------- WhatsApp link: status + QR, inside the system ----------
  function WhatsAppLink() {
    const [st, setSt] = useState(null);
    useEffect(() => {
      let live = true;
      const tick = async () => {
        try { const r = await api("/wa/status"); if (live) setSt(r); }
        catch (e) { if (live) setSt({ status: "לא הצלחתי לבדוק", qr: null, lastEvent: e.message }); }
      };
      tick();
      const id = setInterval(tick, 3000);
      return () => { live = false; clearInterval(id); };
    }, []);
    const connected = !!st && st.status === "מחובר";
    return html`<div class=${"wa-link" + (connected ? " ok" : "")}>
      <div class="wa-text">
        <div class="wa-title">${connected ? "וואטסאפ מחובר ✓" : "חיבור הוואטסאפ"}</div>
        ${!st ? html`<div class="wa-sub">בודק…</div>`
          : connected ? html`<div class="wa-sub">מחובר למספר ${st.me || ""}. עכשיו מצטרפים לקבוצות בטלפון, והמערכת מתחילה לקרוא אותן.</div>`
          : st.qr ? html`<ol class="wa-steps">
              <li>בטלפון: פתחי את וואטסאפ</li>
              <li>הקישי על ⋮ (או "הגדרות") ← <b>מכשירים מקושרים</b></li>
              <li>הקישי <b>קישור מכשיר</b> וסרקי את הקוד שמימין</li></ol>`
          : html`<div class="wa-sub">${st.lastEvent || st.status}. הקוד יופיע כאן תוך כמה שניות.</div>`}
      </div>
      ${!connected && st && st.qr && html`<img class="wa-qr" src=${st.qr} alt="קוד לסריקה" />`}
    </div>`;
  }

  // ---------- Progress by the audit stages ----------
  const PROGRESS_DATE = "23.12.2026";
  const STAGES = [
    ["1", "מיפוי המערכת הקיימת (אודיט)", "done", "מה עובד, מה חסר ומה מסוכן."],
    ["2", "אפיון מוצר ומפת מסכים", "wait", "מסע הלקוח, המסכים והחבילות. ממתין לאישור שלך על 10 החלטות."],
    ["3", "אבטחה, פרטיות והפרדת לקוחות", "doing", "הפרדת לקוחות נבדקה ותוקנה (117 בדיקות עוברות). נשאר: הסכמות מתועדות בהרשמה, מחיקה וייצוא של חשבון, מסמכי פרטיות ותנאי שימוש."],
    ["4", "חשבונות ואזור אישי", "doing", "נעשה: בחירת עיצוב, דוח עם יומן תאריכים וייצוא, החלפת סיסמה, שכחתי סיסמה, אישור שליחה לכל רשימה, עימוד ברשימת הלידים. נשאר: אימות מייל בהרשמה, רשימות שמורות, אנגלית, והעיצוב שתבחרי בכל המסכים."],
    ["5", "קרדיטים וחבילות", "todo", "ארנק קרדיטים, מדידת עלויות, שלוש חבילות."],
    ["6", "תשלומים ומנויים", "todo", "תשלום מאובטח, חידוש וביטול. בלי חיוב אמיתי לפני אישורך."],
    ["7", "ממשק ניהול", "todo", "הכנסות, לקוחות, עלויות ותקלות במקום אחד."],
    ["8", "תפעול וניטור", "todo", "גיבויים, התראות על תקלות, ייצוב איסוף הלידים."],
    ["9", "בדיקות והשקה", "todo", "בדיקה מלאה לפני שפותחים ללקוחות."],
  ];
  const STAGE_LABEL = { done: ["הושלם", "sent"], wait: ["ממתין לך", "no_reply"], doing: ["בתהליך", "no_reply"], next: ["הבא בתור", "queued"], todo: ["עוד לא התחיל", "new"] };
  const TODAY = [
    ["הפרדת לקוחות", "נבדק", "sent", "לקוח לא רואה ולא משנה מידע של לקוח אחר. 117 בדיקות אוטומטיות עוברות."],
    ["איסוף לידים אוטומטי", "עובד", "sent", "בערך 7 לידים ביום. היעד 25 עד 30 עוד לא הושג."],
    ["מרכז לידים וייצוא לרשימה", "עובד", "sent", "מסננים ומורידים קובץ."],
    ["כרטיס ליד", "עובד", "sent", "לחיצה על שורה פותחת את הפרטים."],
    ["חיבור וואטסאפ וקבוצות", "בתיקון", "no_reply", "הסריקה עכשיו בתוך המסך 'קבוצות וואטסאפ'."],
    ["אישור שליחה", "עובד", "sent", "מסך 'אישור שליחה': רואים את הנוסח של כל ליד ומאשרים רשימה. בלי אישור לא יוצא כלום."],
    ["שליחת מיילים", "כבויה", "bounced", "תיבת segevmkg לא מחוברת. שום דבר לא נשלח."],
    ["סוכנים חיצוניים", "כרטיס חיבור בלבד", "new", "הסוכן עצמו רץ בפלטפורמה החיצונית."],
    ["טלגרם", "לא נבנה", "new", "אפשרי דרך בוט. ממתין להחלטה."],
  ];
  function Progress() {
    const pill = (map, k) => html`<span class=${"badge " + map[k][1]}><span class="dot"></span>${map[k][0]}</span>`;
    return html`<div>
      <div class="card">
        <div class="head"><h2>התקדמות לפי שלבי האודיט</h2><span class="muted">עודכן ${PROGRESS_DATE}</span></div>
        <div class="scroll"><table>
          <thead><tr><th>שלב</th><th>מה זה</th><th>מצב</th></tr></thead>
          <tbody>${STAGES.map(([n, t, st, d]) => html`<tr key=${n}>
            <td><div class="company">${n}. ${t}</div></td>
            <td class="muted-cell">${d}</td>
            <td>${pill(STAGE_LABEL, st)}</td></tr>`)}</tbody>
        </table></div>
      </div>
      <div class="card">
        <div class="head"><h2>מה עובד היום</h2><span class="muted">מצב אמיתי, לא תכנון</span></div>
        <div class="scroll"><table>
          <thead><tr><th>יכולת</th><th>מצב</th><th>הערה</th></tr></thead>
          <tbody>${TODAY.map(([n, label, cls, note]) => html`<tr key=${n}>
            <td><div class="company">${n}</div></td>
            <td><span class=${"badge " + cls}><span class="dot"></span>${label}</span></td>
            <td class="muted-cell">${note}</td></tr>`)}</tbody>
        </table></div>
      </div>
    </div>`;
  }

  // ---------- file download that carries the login token ----------
  async function downloadFile(path) {
    try {
      const t = token.get();
      const res = await fetch(path, { headers: t ? { Authorization: "Bearer " + t } : {} });
      if (!res.ok) throw new Error("download failed");
      const cd = res.headers.get("Content-Disposition") || "";
      const m = /filename="([^"]+)"/.exec(cd);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const el = document.createElement("a");
      el.href = url; el.download = m ? m[1] : "segev.csv";
      document.body.appendChild(el); el.click(); el.remove();
      URL.revokeObjectURL(url);
      return true;
    } catch (e) { return false; }
  }

  // ---------- Reports: pick a date range -> short summary -> export ----------
  function Reports() {
    const pad = (n) => String(n).padStart(2, "0");
    const ymd = (d) => d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate());
    const ago = (n) => { const d = new Date(); d.setDate(d.getDate() - n); return ymd(d); };
    const [from, setFrom] = useState(ago(6));
    const [to, setTo] = useState(ago(0));
    const [data, setData] = useState(null);
    const [err, setErr] = useState("");
    const [note, setNote] = useState("");
    const load = useCallback(async () => {
      setErr("");
      try { setData(await api("/report?from=" + from + "&to=" + to)); }
      catch (e) { setData(null); setErr(e.message); }
    }, [from, to]);
    useEffect(() => { load(); }, [load]);
    const monthStart = () => { const d = new Date(); d.setDate(1); return ymd(d); };
    const ranges = [
      ["היום", () => [ago(0), ago(0)]], ["אתמול", () => [ago(1), ago(1)]],
      ["7 ימים", () => [ago(6), ago(0)]], ["30 ימים", () => [ago(29), ago(0)]], ["החודש", () => [monthStart(), ago(0)]],
    ];
    async function dl(kind, label) {
      setNote("מכין את הקובץ…");
      const ok = await downloadFile("/api/report/export?kind=" + kind + "&from=" + from + "&to=" + to);
      setNote(ok ? "הקובץ ירד למחשב: " + label : "לא הצלחתי להוריד. נסי שוב");
      setTimeout(() => setNote(""), 4500);
    }
    const tiles = data ? [
      ["נמצאו", data.found, "#C9A96E"], ["עם מייל", data.with_email, STATUS.new.dot], ["נשלחו", data.sent, STATUS.sent.dot],
      ["ענו", data.replied, STATUS.replied.dot], ["ביקשו שיחזרו", data.callback, STATUS.callback.dot],
      ["חזרו", data.bounced, STATUS.bounced.dot], ["הוסרו", data.removed, "#888"],
    ] : [];
    const maxDay = data ? Math.max(1, ...data.by_day.map((d) => Math.max(d.found, d.sent))) : 1;
    const h = (v) => (v > 0 ? Math.max(3, Math.round((v / maxDay) * 100)) : 0) + "%";
    return html`<div>
      <div class="card">
        <div class="head"><h2>דוח פעילות</h2><span class="muted">בוחרים תאריכים, רואים סיכום ומורידים</span></div>
        <div class="range-bar">
          <div class="range-quick">${ranges.map(([l, f]) => html`<button key=${l} class="chip" onClick=${() => { const [a, b] = f(); setFrom(a); setTo(b); }}>${l}</button>`)}</div>
          <div class="range-dates">
            <label>מתאריך <input type="date" value=${from} max=${to} onInput=${(e) => setFrom(e.target.value)} /></label>
            <label>עד תאריך <input type="date" value=${to} min=${from} onInput=${(e) => setTo(e.target.value)} /></label>
          </div>
        </div>
        ${err && html`<div class="err" style=${{ margin: "14px 18px 0" }}>${err}</div>`}
        ${!data && !err && html`<div class="loading">טוען…</div>`}
        ${data && html`<div style=${{ padding: "16px 18px 6px" }}>
          <div class="stats" style=${{ marginBottom: "14px", gridTemplateColumns: "repeat(auto-fit,minmax(108px,1fr))" }}>${tiles.map(([l, n, c]) => html`<div class="tile" key=${l}>
            <div class="n">${n}</div><div class="l"><span class="dot" style=${{ background: c }}></span>${l}</div></div>`)}</div>
          <div class="bars-wrap">
            <div class="bars-title">מה קרה בכל יום <span class="bars-key"><i class="k found"></i>נמצאו <i class="k sent"></i>נשלחו</span></div>
            <div class="bars">${data.by_day.map((d) => html`<div class="bar-col" key=${d.day} title=${d.day + ": נמצאו " + d.found + ", נשלחו " + d.sent}>
              <div class="bar-stack"><div class="bar found" style=${{ height: h(d.found) }}></div><div class="bar sent" style=${{ height: h(d.sent) }}></div></div>
              ${data.by_day.length <= 14 && html`<div class="bar-lab">${d.day.slice(8)}/${d.day.slice(5, 7)}</div>`}</div>`)}</div>
          </div>
        </div>`}
        <div class="export-bar">
          <b>ייצוא לקובץ (נפתח באקסל):</b>
          <button class="btn sm" onClick=${() => dl("found", "לידים שנמצאו")}>⬇ לידים שנמצאו</button>
          <button class="btn sm ghost" onClick=${() => dl("sent", "מה שנשלח")}>⬇ מה שנשלח</button>
          <button class="btn sm ghost" onClick=${() => dl("replied", "מי שענה")}>⬇ מי שענה</button>
          ${note && html`<span class="muted">${note}</span>`}
        </div>
      </div>
      ${data && data.by_sector.length > 0 && html`<div class="card">
        <div class="head"><h2>לפי תחום</h2><span class="muted">מה נמצא בטווח שבחרת</span></div>
        <div class="scroll"><table><thead><tr><th>תחום</th><th>לידים</th></tr></thead>
          <tbody>${data.by_sector.map((r) => html`<tr key=${r.sector}><td><div class="company">${r.sector}</div></td><td class="tnum">${r.count}</td></tr>`)}</tbody></table></div>
      </div>`}
      <details class="log-details"><summary>פירוט כל הפעולות (יומן, לבירור תקלות)</summary><${Activity} /></details>
    </div>`;
  }

  // ---------- Design themes ----------
  // preview colours: [page, card, button, text]
  const THEMES = [
    ["gold", "זהב חם", "בהיר, חם ורגוע. העיצוב הנוכחי.", ["#ECE7DF", "#FFFFFF", "#C7982F", "#201D18"]],
    ["violet", "כהה וסגול", "כהה ויוקרתי, נעים לעבודה בערב.", ["#08090D", "#111421", "#8C49EA", "#DADDF2"]],
    ["soft", "רך וידידותי", "בהיר ועגול, בגווני ירוק ואלמוגים.", ["#F4F7F3", "#FFFFFF", "#C8552B", "#24302B"]],
  ];
  const themeStore = {
    get: () => { try { return localStorage.getItem("segev_theme") || "gold"; } catch (e) { return "gold"; } },
    set: (t) => { try { localStorage.setItem("segev_theme", t); } catch (e) {} },
  };
  function applyTheme(t) {
    const r = document.documentElement;
    if (t === "gold") r.removeAttribute("data-theme"); else r.setAttribute("data-theme", t);
  }
  applyTheme(themeStore.get());
  function ThemeModal({ onClose }) {
    const [cur, setCur] = useState(themeStore.get());
    function pick(id) { themeStore.set(id); applyTheme(id); setCur(id); }
    return html`<div class="modal-bg" onClick=${onClose}><div class="modal" onClick=${(e) => e.stopPropagation()}>
      <div class="m-head"><h3>בחירת עיצוב</h3><button class="btn sm ghost" onClick=${onClose}>סגירה</button></div>
      <div class="m-body">
        <div class="muted" style=${{ marginBottom: "12px", fontSize: "13.5px" }}>לחצי על עיצוב והמערכת כולה משתנה מיד. אפשר לעבור ביניהם כמה שרוצים. הבחירה נשמרת במחשב הזה.</div>
        <div class="theme-grid">${THEMES.map(([id, name, desc, c]) => html`<button key=${id} class=${"theme-card" + (cur === id ? " on" : "")} onClick=${() => pick(id)}>
          <span class="theme-sw" style=${{ background: c[0] }}><i style=${{ background: c[1], color: c[3] }}>אבג</i><b style=${{ background: c[2] }}></b></span>
          <span class="theme-name">${name}${cur === id ? " ✓" : ""}</span><span class="theme-desc">${desc}</span></button>`)}</div>
      </div>
    </div></div>`;
  }

  // ---------- My account: details + change password ----------
  function AccountModal({ user, onClose }) {
    const [f, setF] = useState({ current: "", next: "", again: "" });
    const [msg, setMsg] = useState(null);
    const [busy, setBusy] = useState(false);
    const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
    async function save() {
      if (f.next !== f.again) { setMsg({ ok: false, text: "הסיסמה החדשה והחזרה עליה לא זהות" }); return; }
      setBusy(true); setMsg(null);
      try {
        await api("/account/password", { method: "POST", body: JSON.stringify({ current: f.current, new: f.next }) });
        setMsg({ ok: true, text: "הסיסמה הוחלפה. מכשירים אחרים נותקו." });
        setF({ current: "", next: "", again: "" });
      } catch (e) { setMsg({ ok: false, text: e.message }); }
      setBusy(false);
    }
    return html`<div class="modal-bg" onClick=${onClose}><div class="modal" onClick=${(e) => e.stopPropagation()}>
      <div class="m-head"><h3>החשבון שלי</h3><button class="btn sm ghost" onClick=${onClose}>סגירה</button></div>
      <div class="m-body">
        <div class="kv">שם: <b>${user.name}</b></div>
        <div class="kv">אימייל להתחברות: <b dir="ltr">${user.email}</b></div>
        <h4 style=${{ margin: "18px 0 10px" }}>החלפת סיסמה</h4>
        ${msg && html`<div class=${msg.ok ? "notice" : "err"}>${msg.text}</div>`}
        <div class="field"><label>הסיסמה הנוכחית</label><input type="password" autocomplete="current-password" value=${f.current} onInput=${set("current")} /></div>
        <div class="field"><label>סיסמה חדשה (לפחות 8 תווים)</label><input type="password" autocomplete="new-password" value=${f.next} onInput=${set("next")} /></div>
        <div class="field"><label>סיסמה חדשה, פעם נוספת</label><input type="password" autocomplete="new-password" value=${f.again} onInput=${set("again")} /></div>
      </div>
      <div class="m-foot"><button class="btn" disabled=${busy || !f.current || !f.next} onClick=${save}>${busy ? "שומר…" : "החלפת סיסמה"}</button></div>
    </div></div>`;
  }

  // ---------- System map: what exists today and how it connects ----------
  // state: sent=עובד (ירוק) · no_reply=חלקי/ממתין (כתום) · bounced=כבוי (אדום) · new=לא נבנה (אפור)
  const MAP_LANES = [
    ["1", "מאיפה מגיעים לידים", [
      ["מאגר עסקים ציבורי", "sent", "עובד", "סוכן האיסוף רץ לבד כל שעה, לפי תחום ועיר."],
      ["אתרי העסקים עצמם", "sent", "עובד", "מייל וטלפון שמפורסמים באתר. לא ממציאים כתובות."],
      ["חיפוש ברשת", "no_reply", "חלקי", "מחזיר מעט. ליד משם נשמר בלי טיוטה."],
      ["הוספה ידנית", "sent", "עובד", "הכפתור 'ליד חדש' במרכז הלידים."],
      ["קבוצות וואטסאפ", "no_reply", "ממתין לסריקה", "הקוד מוכן במסך 'קבוצות וואטסאפ'."],
      ["פייסבוק וטלגרם", "new", "לא נבנה", "ממתין להחלטה שלך."],
    ]],
    ["2", "מרכז לידים", [
      ["רשימת הלידים", "sent", "עובד", "סינון, חיפוש, ועמודים של 50 ברשומה."],
      ["כרטיס ליד", "sent", "עובד", "לחיצה על שורה: פרטים, מקור והערות."],
      ["ייצוא לרשימה", "sent", "עובד", "קובץ אחד לפי הסינון שבחרת."],
      ["הפרדת לקוחות", "sent", "נבדק", "כל לקוח רואה רק את הלידים שלו."],
    ]],
    ["3", "הכנת פנייה", [
      ["טיוטת הצעה", "no_reply", "חלקי", "נוצרת לליד מהמאגר הציבורי. הטיוטות הישנות נמחקו."],
      ["התאמה אישית ב-AI", "no_reply", "מחובר, לא נבדק", "מפתח Claude מוגדר. עוד לא נבדק על לידים חדשים."],
    ]],
    ["4", "אישור ושליחה", [
      ["מסך אישור לפני שליחה", "sent", "עובד", "מאשרים לכל רשימה, ורואים כל נוסח לפני שהוא יוצא."],
      ["שליחת מייל", "bounced", "כבויה", "אין סיסמת מייל. גם כשתחובר, יישלחו רק לידים שאושרו במסך אישור שליחה."],
    ]],
    ["5", "אחרי השליחה", [
      ["קריאת תשובות", "bounced", "כבויה", "תרוץ פעם ביום ב-20:00 אחרי חיבור המייל."],
      ["הסרות וחזרות", "no_reply", "מוכן, לא פעיל", "מי שביקש הסרה לא יקבל שוב. רשימת ההסרה קיימת."],
    ]],
    ["6", "ניהול", [
      ["לקוחות רשומים", "sent", "עובד", "נרשמים בעצמם ורואים רק את שלהם."],
      ["חיבורי סוכנים", "no_reply", "כרטיס חיבור", "מפתחות והגדרות. הסוכן עצמו רץ בפלטפורמה חיצונית."],
      ["דוחות", "no_reply", "חלקי", "היום יומן שורות. מסך עם יומן תאריכים בשלב 4."],
      ["התקדמות ומפת מערכת", "sent", "עובד", "המסכים האלה."],
    ]],
    ["7", "עוד לא קיים (מהאפיון)", [
      ["אימות מייל בהרשמה", "new", "לא נבנה", "שלב 4. איפוס סיסמה כבר קיים."],
      ["קרדיטים וחבילות", "new", "לא נבנה", "שלב 5."],
      ["תשלום ומנויים", "new", "לא נבנה", "שלב 6."],
      ["קונסולת ניהול מלאה", "new", "לא נבנה", "שלב 7."],
      ["אנגלית", "new", "לא נבנה", "שלב 4."],
    ]],
  ];
  function SystemMap() {
    return html`<div>
      <div class="notice">המפה מראה איך מסע של ליד עובר במערכת: <b>מאיפה הוא מגיע ← איפה רואים אותו ← הכנת פנייה ← אישור ושליחה ← תשובות</b>. הצבע בכל קופסה הוא המצב האמיתי היום (${PROGRESS_DATE}).</div>
      <div class="map-legend">
        <span class="badge sent"><span class="dot"></span>עובד</span>
        <span class="badge no_reply"><span class="dot"></span>חלקי או ממתין</span>
        <span class="badge bounced"><span class="dot"></span>כבוי</span>
        <span class="badge new"><span class="dot"></span>לא נבנה</span>
      </div>
      ${MAP_LANES.map(([n, title, cards], i) => html`<div key=${n}>
        ${i > 0 && i < 5 && html`<div class="map-arrow">▼</div>`}
        <div class="map-lane">
          <div class="map-title"><span class="map-num">${n}</span>${title}</div>
          <div class="map-grid">${cards.map(([name, cls, label, note]) => html`<div class="map-card" key=${name}>
            <div class="map-name">${name}</div>
            <span class=${"badge " + cls}><span class="dot"></span>${label}</span>
            <div class="map-note">${note}</div></div>`)}</div>
        </div>
      </div>`)}
    </div>`;
  }

  // ---------- WhatsApp groups ----------
  function Groups() {
    const [groups, setGroups] = useState(null);
    const [text, setText] = useState("");
    const [busy, setBusy] = useState(false);
    const [msg, setMsg] = useState("");
    const load = useCallback(async () => {
      try { const r = await api("/groups"); setGroups(r.groups || []); } catch (e) { setGroups([]); }
    }, []);
    useEffect(() => { load(); }, [load]);

    async function add() {
      if (!text.trim()) return;
      setBusy(true); setMsg("");
      try {
        const r = await api("/groups", { method: "POST", body: JSON.stringify({ text }) });
        setMsg("נוספו " + (r.added || 0) + " קבוצות.");
        setText(""); load();
      } catch (e) { setMsg("⚠️ " + (e.message || "לא נוספו קבוצות")); }
      setBusy(false);
      setTimeout(() => setMsg(""), 4000);
    }
    async function del(g) {
      if (!confirm("להסיר את הקבוצה «" + g.name + "» מהמעקב?")) return;
      await api("/groups/" + g.id + "/delete", { method: "POST" }); load();
    }
    const statusLabel = { pending: "ממתינה להודעה ראשונה", active: "פעילה · אוספת", failed: "לא זמינה" };

    return html`
      <div class="card">
        <div class="head"><h2>קבוצות וואטסאפ — איתור לידים</h2>
          <span class="muted">המערכת מאזינה לקבוצות שאת כבר חברה בהן, ואוספת רק פניות של מי שמבקש שירות</span></div>
        <div class="m-body">
          <${WhatsAppLink} />
          <div class="notice" style=${{ lineHeight: 1.7 }}>
            <b>איך זה עובד — 3 צעדים:</b>
            <ol style=${{ margin: "8px 0", paddingInlineStart: "22px" }}>
              <li><b>מחברים את הוואטסאפ שלך</b> בסריקת הקוד בכרטיס שלמעלה (פעם אחת).</li>
              <li><b>מצטרפים לקבוצות בטלפון</b>, כרגיל. המערכת <u>לא</u> מצטרפת לקבוצות בעצמה. היא קוראת רק קבוצות שהטלפון המחובר כבר חבר בהן.</li>
              <li><b>הרשימה למטה היא למעקב בלבד:</b> שם הקבוצה וכמה לידים יצאו ממנה. קבוצה הופכת ל"פעילה" כשמגיעה ממנה הודעה ראשונה.</li>
            </ol>
            המערכת שומרת ליד רק כשמישהו <b>מבקש שירות</b> ("מחפשת מעצבת", "דרוש אינסטלטור"). היא לא שולחת הודעות בקבוצות ולא אוספת את המספרים של כל החברים.
          </div>

          <h3 style=${{ marginBottom: "6px" }}>הקבוצות שלי (למעקב)</h3>
          <div class="muted" style=${{ fontSize: "13px", marginBottom: "6px" }}>
            שורה לכל קבוצה: שם הקבוצה, ואם יש — קישור הזמנה (chat.whatsapp.com/…). אפשר להדביק עמודה שלמה מאקסל.</div>
          <textarea class="ta" id="g-text" rows="5" dir="auto" value=${text} onInput=${(e) => setText(e.target.value)}
            placeholder=${"ממליצים חיפה והקריות\nדרושים צפון https://chat.whatsapp.com/XXXX\nבעלי עסקים קריית אתא"}></textarea>
          <button class="btn" style=${{ marginTop: "10px" }} disabled=${busy} onClick=${add}>${busy ? "מוסיף…" : "הוסף קבוצות"}</button>
          ${msg && html`<span class="muted" style=${{ marginInlineStart: "10px" }}>${msg}</span>`}

          <h3 style=${{ margin: "18px 0 6px" }}>הקבוצות במעקב</h3>
          ${!groups ? html`<div class="loading">טוען…</div>`
            : groups.length === 0
              ? html`<div class="loading">עוד אין קבוצות. הדביקי קבוצות למעלה כדי להתחיל.</div>`
              : html`<table>
                  <thead><tr><th>קבוצה</th><th>קישור</th><th>סטטוס</th><th>לידים</th><th>פעילות אחרונה</th><th></th></tr></thead>
                  <tbody>${groups.map((g) => html`<tr key=${g.id}>
                    <td>${g.name}</td>
                    <td>${g.invite ? html`<a href=${g.invite} target="_blank" rel="noopener" dir="ltr">קישור</a>` : html`<span class="muted">—</span>`}</td>
                    <td>${statusLabel[g.status] || g.status}</td>
                    <td>${g.lead_count || 0}</td>
                    <td class="muted">${g.last_seen_at || "—"}</td>
                    <td><button class="btn sm ghost" onClick=${() => del(g)}>הסר</button></td>
                  </tr>`)}</tbody></table>`}
        </div>
      </div>`;
  }

  // ---------- Shell ----------
  function Shell({ user, profile, onLogout }) {
    const isClient = user.role === "client";
    const [tab, setTab] = useState("dashboard");
    const [stats, setStats] = useState(null);
    const [draft, setDraft] = useState(null);
    const [toast, setToast] = useState("");
    const loadStats = useCallback(() => api("/stats").then(setStats).catch(() => {}), []);
    useEffect(() => { loadStats(); }, [tab]);

    const onAction = useCallback(async (lead, kind) => {
      if (kind === "followup") {
        const d = await api("/leads/" + lead.id + "/followup", { method: "POST" });
        setDraft(d);
      } else if (kind === "refind") {
        await api("/leads/" + lead.id + "/refind", { method: "POST" });
        setToast("התחלתי לאתר מייל חדש ל" + lead.company);
      } else if (kind === "resend") {
        const r = await api("/leads/" + lead.id + "/resend", { method: "POST" });
        setToast(r.message || "נכנס לתור");
      }
      loadStats();
      setTimeout(() => setToast(""), 3500);
    }, [loadStats]);

    const [navOpen, setNavOpen] = useState(false);
    const [modal, setModal] = useState(null); // "theme" | "account"
    const tabs = isClient
      ? [["dashboard", "לוח בקרה", "◧"]]
      : [["dashboard", "לוח בקרה", "◧"], ["progress", "התקדמות", "✔"], ["map", "מפת המערכת", "▦"], ["agents", "חיבורי סוכנים", "⚡"], ["groups", "קבוצות וואטסאפ", "💬"], ["send", "אישור שליחה", "✉"], ["bounces", "חזרו", "↩"], ["activity", "דוחות", "▤"], ["users", "משתמשים", "👥"]];
    const cur = tabs.find((t) => t[0] === tab) || tabs[0];

    return html`
      <div class=${"app crm" + (navOpen ? " navopen" : "")}>
        <div class="scrim" onClick=${() => setNavOpen(false)}></div>
        <aside class="sidebar">
          <div class="side-brand">
            <div class="logo"><img class="logo-img" src="/logo.svg" alt="Segev" /></div>
            <div><div class="title">Segev MKG</div><div class="sub">מערכת לידים</div></div>
          </div>
          <nav class="side-nav">
            ${tabs.map(([v, l, ic]) => html`<button key=${v} class=${"snav" + (tab === v ? " active" : "")} onClick=${() => { setTab(v); setNavOpen(false); }}><span class="ic">${ic}</span>${l}</button>`)}
          </nav>
          <div class="side-user">
            <div class="av">${(user.name || "?").slice(0, 2)}</div>
            <div><b>${user.name}</b><small>${isClient ? "לקוח" : "מנהלת"}</small></div>
          </div>
        </aside>
        <div class="mainarea">
          <div class="topbar">
            <div class="left">
              <button class="burger" onClick=${() => setNavOpen((v) => !v)} aria-label="תפריט">☰</button>
              <div><div class="title">${cur[1]}</div><div class="sub">שלום, ${user.name}</div></div>
            </div>
            <div class="who">
              <button class="btn sm ghost" onClick=${() => setModal("theme")}>🎨 עיצוב</button>
              <button class="btn sm ghost" onClick=${() => setModal("account")}>החשבון שלי</button>
              <button class="btn sm ghost" onClick=${onLogout}>יציאה</button>
            </div>
          </div>
          <div class="container">
            ${toast && html`<div class="notice">${toast}</div>`}
            ${tab === "dashboard" && html`<${React.Fragment}>
              ${isClient && html`<${ClientWelcome} profile=${profile} />`}
              <${Stats} stats=${stats} />
              <${LeadsTable} onAction=${onAction} />
            <//>`}
            ${tab === "progress" && html`<${Progress} />`}
            ${tab === "map" && html`<${SystemMap} />`}
            ${tab === "send" && html`<${SendApproval} />`}
            ${tab === "bounces" && html`<${Bounces} onAction=${onAction} />`}
            ${tab === "activity" && html`<${Reports} />`}
            ${tab === "agents" && html`<${AgentsHub} />`}
            ${tab === "groups" && html`<${Groups} />`}
            ${tab === "users" && html`<${Users} />`}
          </div>
        </div>
        ${draft && html`<${FollowupModal} draft=${draft} onClose=${() => setDraft(null)} />`}
        ${modal === "theme" && html`<${ThemeModal} onClose=${() => setModal(null)} />`}
        ${modal === "account" && html`<${AccountModal} user=${user} onClose=${() => setModal(null)} />`}
      </div>`;
  }

  // ---------- App root ----------
  function App() {
    const [user, setUser] = useState(null);
    const [profile, setProfile] = useState(undefined); // undefined=loading, null=none
    const [ready, setReady] = useState(false);

    const loadProfile = useCallback(async () => {
      try { const r = await api("/profile"); setProfile(r.profile); }
      catch (e) { setProfile(null); }
    }, []);

    useEffect(() => {
      if (!token.get()) { setReady(true); return; }
      api("/me").then(async (r) => { setUser(r.user); await loadProfile(); })
        .catch(() => token.clear()).finally(() => setReady(true));
    }, []);

    function onAuth(u) { setUser(u); setReady(false); loadProfile().finally(() => setReady(true)); }
    function logout() { api("/logout", { method: "POST" }).catch(() => {}); token.clear(); setUser(null); setProfile(undefined); }

    if (!ready) return html`<div class="loading">טוען…</div>`;
    if (!user) return html`<${Login} onLogin=${onAuth} />`;
    // A client who hasn't finished onboarding sees the wizard first.
    if (user.role === "client" && (!profile || !profile.business_type)) {
      return html`<${Onboarding} user=${user} onDone=${() => loadProfile()} />`;
    }
    return html`<${Shell} user=${user} profile=${profile} onLogout=${logout} />`;
  }

  ReactDOM.createRoot(document.getElementById("root")).render(html`<${App} />`);
})();
