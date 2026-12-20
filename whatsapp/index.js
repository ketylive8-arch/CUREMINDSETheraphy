// ============================================================
//  Segev MKG · WhatsApp control
//  Link the account with a QR (WhatsApp Web), then operate the lead system
//  by text or voice note. Auth state lives on a persistent disk so the link
//  survives restarts. Voice is transcribed with OpenAI Whisper.
// ============================================================
import express from "express";
import baileys, { DisconnectReason, useMultiFileAuthState, downloadMediaMessage, initAuthCreds, BufferJSON, proto, fetchLatestWaWebVersion, fetchLatestBaileysVersion } from "@whiskeysockets/baileys";
import { Boom } from "@hapi/boom";
import pino from "pino";
import QRCode from "qrcode";
import fs from "fs";

const makeWASocket = baileys.default || baileys;
const log = pino({ level: "warn" });

const PORT = process.env.PORT || 10000;
const AUTH_DIR = process.env.AUTH_DIR || "/data/auth";                 // persistent disk
const API = (process.env.LEADS_API || "https://segev-mkg-leads.onrender.com").replace(/\/$/, "");
const ADMIN_EMAIL = process.env.ADMIN_EMAIL || "segevmkg@gmail.com";
const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || ""; // set as an env var on the service; never hardcoded
const OWNER = String(process.env.OWNER_NUMBER || "").replace(/\D/g, ""); // who may give commands
const OPENAI_KEY = process.env.OPENAI_API_KEY || "";
const HUNT_SECRET = process.env.HUNT_SECRET || "";                     // shared secret for /api/wa/ingest
const GROUP_INGEST = (process.env.GROUP_INGEST || "1") !== "0";        // passive group lead collection on/off

// Prefer the persistent disk (AUTH_DIR, e.g. /data/auth). If it is not mounted
// or not writable, fall back to a local folder so the service still starts and
// shows the QR — the link is then only temporary until a disk is added.
let AUTH_PATH = AUTH_DIR;
let persistent = true;
try {
  fs.mkdirSync(AUTH_PATH, { recursive: true });
} catch {
  persistent = false;
  AUTH_PATH = "./.wa-auth";
  try { fs.mkdirSync(AUTH_PATH, { recursive: true }); } catch { /* ignore */ }
}

// When a shared secret is set we persist the WhatsApp link in the lead system's
// Postgres (via /api/wa/auth) — no disk needed; the link survives restarts.
const REMOTE_AUTH = !!HUNT_SECRET;
const view = {
  status: "starting", qr: null, me: null, handled: 0,
  lastEvent: REMOTE_AUTH ? "מתחיל… (זיכרון קבוע במסד הנתונים)"
    : (persistent ? "מתחיל…" : "אין דיסק קבוע — החיבור זמני עד שיתווסף דיסק"),
  persistent: REMOTE_AUTH || persistent,
};

/* ---------------- lead-system API (admin session, cached) ---------------- */
let token = null;
async function api(path, opts = {}) {
  if (!token) {
    const r = await fetch(API + "/api/login", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: ADMIN_EMAIL, password: ADMIN_PASSWORD }),
    });
    const j = await r.json().catch(() => ({}));
    token = j.token || null;
    if (!token) throw new Error("לא הצלחתי להתחבר למערכת הלידים");
  }
  const r = await fetch(API + path, { ...opts, headers: { ...(opts.headers || {}), Authorization: "Bearer " + token } });
  if (r.status === 401) { token = null; return api(path, opts); }
  return r.json().catch(() => ({}));
}

/* ---------------- voice → text (Whisper) ---------------- */
async function transcribe(msg) {
  if (!OPENAI_KEY) return null;
  try {
    const buffer = await downloadMediaMessage(msg, "buffer", {}, { logger: log });
    const form = new FormData();
    form.append("file", new Blob([buffer], { type: "audio/ogg" }), "voice.ogg");
    form.append("model", process.env.STT_MODEL || "whisper-1");
    form.append("language", "he");
    const r = await fetch("https://api.openai.com/v1/audio/transcriptions", {
      method: "POST", headers: { Authorization: "Bearer " + OPENAI_KEY }, body: form,
    });
    if (!r.ok) return null;
    const j = await r.json();
    return (j.text || "").trim() || null;
  } catch { return null; }
}

/* ---------------- commands ---------------- */
const HELP =
  "אפשר לכתוב או להקליט הודעה קולית:\n" +
  "• “סטטוס” — כמה לידים ומה מצבם\n" +
  "• “אתר לידים” — הפעלת חיפוש עכשיו\n" +
  "• “עזרה” — התפריט הזה\n\n" +
  "בקרוב: שליחה ושינוי הצעות בפקודה.";

async function handleCommand(text) {
  const t = (text || "").trim();
  if (!t) return "לא הבנתי. כתבי “עזרה” לרשימת הפקודות.";
  if (/^(עזרה|פקודות|מה אפשר|help)/i.test(t)) return HELP;
  if (/(סטטוס|כמה לידים|מצב|דו״ח|דוח)/.test(t)) {
    const s = await api("/api/stats");
    return `דוח מצב לידים:\n` +
      `• סה״כ: ${s.total ?? "-"}\n` +
      `• חדשים: ${s.new ?? "-"}\n` +
      `• נשלחו: ${s.sent ?? "-"}\n` +
      `• ללא מענה: ${s.no_reply ?? "-"}`;
  }
  if (/(אתר|חפש|חיפוש|תמצא|מצא).*ליד|ליד.*(אתר|חפש|תמצא)|הפעל.*חיפוש/.test(t)) {
    try {
      const secret = process.env.HUNT_SECRET || "";
      const r = await fetch(API + "/api/hunt/run", { method: "POST", headers: { "X-Hunt-Secret": secret } });
      const j = await r.json().catch(() => ({}));
      return j && j.ok ? "התחלתי חיפוש לידים. אעדכן אותך בדוח הבא." : "ניסיתי להפעיל חיפוש — צריך להגדיר הרשאת הפעלה. אטפל בזה.";
    } catch { return "לא הצלחתי להפעיל חיפוש כרגע."; }
  }
  // free-form — acknowledge; richer intent handling comes next
  return "קיבלתי: “" + t + "”.\nבגרסה הזו אני יודע: סטטוס · אתר לידים · עזרה. בקרוב אבצע גם פקודות חופשיות.";
}

/* ---------------- auth state kept in Postgres (no disk) ----------------
 * The link's credentials + signal keys live as one JSON blob in the lead
 * system's database, loaded on startup and saved (debounced) on every change.
 * This replaces the need for a persistent disk entirely. Falls back to the
 * local folder if no shared secret is configured.
 */
async function loadAuthBlob() {
  try {
    const r = await fetch(API + "/api/wa/auth", { headers: { "X-Hunt-Secret": HUNT_SECRET } });
    if (!r.ok) return null;
    const j = await r.json();
    return j && j.blob ? j.blob : null;
  } catch { return null; }
}
async function saveAuthBlob(blob) {
  try {
    await fetch(API + "/api/wa/auth", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Hunt-Secret": HUNT_SECRET },
      body: JSON.stringify({ blob }),
    });
  } catch { /* a failed save is retried on the next change */ }
}
async function useRemoteAuthState() {
  const raw = await loadAuthBlob();
  const parsed = raw ? JSON.parse(raw, BufferJSON.reviver) : null;
  const creds = parsed?.creds || initAuthCreds();
  const keys = parsed?.keys || {};
  let timer = null;
  const persist = () => {
    clearTimeout(timer);
    timer = setTimeout(() => saveAuthBlob(JSON.stringify({ creds, keys }, BufferJSON.replacer)), 1200);
  };
  return {
    state: {
      creds,
      keys: {
        get: (type, ids) => {
          const out = {};
          for (const id of ids) {
            let v = keys[type]?.[id];
            if (type === "app-state-sync-key" && v) v = proto.Message.AppStateSyncKeyData.fromObject(v);
            out[id] = v;
          }
          return out;
        },
        set: (data) => {
          for (const type in data) {
            keys[type] = keys[type] || {};
            for (const id in data[type]) {
              const v = data[type][id];
              if (v) keys[type][id] = v; else delete keys[type][id];
            }
          }
          persist();
        },
      },
    },
    saveCreds: persist,
  };
}

/* ---------------- WhatsApp connection ---------------- */
let sock = null;
let retries = 0;          // consecutive failed attempts (drives the back-off)
let retryTimer = null;
const say = (m) => console.log("[wa] " + new Date().toISOString().slice(11, 19) + " " + m);

/** WhatsApp rejects clients that announce an old version (that is the 405). Ask for the current one each time. */
async function currentWaVersion() {
  for (const get of [fetchLatestWaWebVersion, fetchLatestBaileysVersion]) {
    try {
      const r = await Promise.race([get(), new Promise((_, rej) => setTimeout(() => rej(new Error("timeout")), 8000))]);
      if (r && Array.isArray(r.version)) return r.version;
    } catch { /* try the next source */ }
  }
  return undefined; // fall back to the version bundled in the library
}

/** Plain-Hebrew explanation for the status page. */
function whyDown(code) {
  switch (code) {
    case 405: return "וואטסאפ דחתה את הגרסה של החיבור (405). מנסה שוב עם גרסה עדכנית";
    case 401: return "החיבור הקודם הוסר מהטלפון. מכינה קוד חדש";
    case 440: return "החשבון מחובר במקום אחר (440). ודאי שרק שירות אחד פעיל";
    case 428: case 408: return "הקשר נקטע (" + code + "). מתחבר שוב";
    case 515: return "הפעלה מחדש אחרי הסריקה";
    default: return "נותק (" + (code || "?") + ")";
  }
}

function scheduleReconnect(code, qrExpired = false) {
  clearTimeout(retryTimer);
  // after a successful scan WhatsApp asks for an immediate restart (515); an unscanned QR simply
  // expires after ~1 minute (not an error: show a fresh one within 2s); otherwise back off 3s → 60s
  const wait = qrExpired ? 2000 : code === DisconnectReason.restartRequired ? 500 : Math.min(60000, 3000 * 2 ** Math.min(retries, 5));
  if (!qrExpired) retries++;
  say("reconnect in " + Math.round(wait / 1000) + "s (attempt " + retries + ", code " + (code || "?") + ")");
  retryTimer = setTimeout(() => connect().catch((e) => { view.lastEvent = "שגיאת חיבור: " + e.message; scheduleReconnect(0); }), wait);
}

async function connect() {
  try { sock?.ev?.removeAllListeners(); } catch { /* old socket already gone */ }
  const { state, saveCreds } = REMOTE_AUTH
    ? await useRemoteAuthState()
    : await useMultiFileAuthState(AUTH_PATH);
  const version = await currentWaVersion();
  say("connecting · WA version " + (version ? version.join(".") : "library default"));
  sock = makeWASocket({ auth: state, logger: log, version, syncFullHistory: false, browser: ["Segev MKG", "Chrome", "1.0"] });

  sock.ev.on("creds.update", saveCreds);

  sock.ev.on("connection.update", async (u) => {
    const { connection, lastDisconnect, qr } = u;
    if (qr) {
      view.qr = await QRCode.toDataURL(qr).catch(() => null);
      view.status = "ממתין לסריקת QR";
      view.lastEvent = "קוד QR חדש — סרקי מהטלפון";
      say("QR ready");
    }
    if (connection === "open") {
      retries = 0;
      view.qr = null;
      view.status = "מחובר";
      view.me = sock.user?.id?.split(":")[0] || null;
      view.lastEvent = "התחברות הצליחה";
      say("connected as " + view.me);
    }
    if (connection === "close") {
      const code = new Boom(lastDisconnect?.error)?.output?.statusCode;
      view.qr = null;
      view.status = "מנותק";
      const qrExpired = code === 408 && /QR refs attempts ended/i.test(lastDisconnect?.error?.message || "");
      view.lastEvent = qrExpired ? "הקוד פג תוקף. מציג קוד חדש" : whyDown(code);
      say("closed, code " + (code || "?") + (lastDisconnect?.error?.message ? " · " + lastDisconnect.error.message : ""));
      if (code === DisconnectReason.loggedOut || code === DisconnectReason.badSession) {
        // the saved link is no longer valid: start from clean credentials so a fresh QR appears
        if (REMOTE_AUTH) await saveAuthBlob(JSON.stringify({ creds: initAuthCreds(), keys: {} }, BufferJSON.replacer));
        else try { fs.rmSync(AUTH_PATH, { recursive: true, force: true }); fs.mkdirSync(AUTH_PATH, { recursive: true }); } catch { /* ignore */ }
      }
      scheduleReconnect(code, qrExpired);
    }
  });

  sock.ev.on("messages.upsert", async ({ messages, type }) => {
    if (type !== "notify") return;
    for (const m of messages) {
      try {
        if (m.key.fromMe) continue;
        const jid = m.key.remoteJid || "";
        // Group message → passive lead collection (listen only, never reply).
        if (jid.endsWith("@g.us")) {
          if (GROUP_INGEST && HUNT_SECRET) await ingestGroupMessage(m);
          continue;
        }
        // Direct messages: only the owner may operate the system by command.
        // In WhatsApp 7.x the chat id can be an opaque "@lid"; the real phone is in remoteJidAlt.
        const pn = phoneOf(m.key.remoteJidAlt, m.key.remoteJid);
        if (OWNER && pn !== OWNER) continue;
        const inner = m.message || {};
        let text = inner.conversation || inner.extendedTextMessage?.text || "";
        const audio = inner.audioMessage;
        if (!text && audio) {
          const spoken = await transcribe(m);
          if (!spoken) { await reply(m.key.remoteJid, "לא הצלחתי לתמלל את ההקלטה. ודאי שמחובר מפתח OpenAI, או כתבי בטקסט."); continue; }
          text = spoken;
        }
        if (!text) continue;
        const answer = await handleCommand(text);
        await reply(m.key.remoteJid, answer);
        view.handled++;
        view.lastEvent = "טיפלתי בפקודה: " + text.slice(0, 40);
      } catch (e) {
        view.lastEvent = "שגיאה בטיפול בהודעה: " + e.message;
      }
    }
  });
}

async function reply(jid, text) {
  try { await sock.sendMessage(jid, { text }); } catch { /* ignore */ }
}

/* ---------------- passive group lead collection ----------------
 * For groups the linked account is already a member of, we listen only —
 * never send, react, or mark read. Each text message is forwarded to the
 * lead system, which classifies it and keeps ONLY genuine service requests
 * ("מחפשת…", "דרוש…", "ממליצים על…"). We never harvest members' numbers in bulk.
 */
/** digits of the first id that is a real phone JID (…@s.whatsapp.net); "" if none (e.g. only an @lid) */
function phoneOf(...jids) {
  for (const j of jids) {
    if (j && String(j).endsWith("@s.whatsapp.net")) return String(j).replace(/@.*/, "").replace(/:.*/, "").replace(/\D/g, "");
  }
  return "";
}
const groupNames = new Map(); // jid -> subject (cached)
async function groupName(jid) {
  if (groupNames.has(jid)) return groupNames.get(jid);
  let name = "";
  try { name = (await sock.groupMetadata(jid))?.subject || ""; } catch { /* ignore */ }
  groupNames.set(jid, name);
  return name;
}

async function ingestGroupMessage(m) {
  const jid = m.key.remoteJid || "";
  const inner = m.message || {};
  const text = inner.conversation || inner.extendedTextMessage?.text || "";
  if (!text || text.trim().length < 15) return;                 // skip media/system/short
  // only a real phone number is sent on; an opaque "@lid" id is NOT a phone and is left empty
  const participant = phoneOf(m.key.participantAlt, m.key.participant);
  const payload = {
    group: await groupName(jid),
    group_jid: jid,
    sender_name: m.pushName || "",
    sender_phone: participant,
    text,
  };
  try {
    const r = await fetch(API + "/api/wa/ingest", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Hunt-Secret": HUNT_SECRET },
      body: JSON.stringify(payload),
    });
    const j = await r.json().catch(() => ({}));
    if (j && j.stored) {
      view.lastEvent = "ליד חדש מקבוצה: " + (j.category || "") + " · " + (payload.group || jid);
    }
  } catch { /* a single message failing never stops the listener */ }
}

/* ---------------- web page: QR + status ---------------- */
const app = express();
app.get("/", (_req, res) => {
  res.set("Content-Type", "text/html; charset=utf-8");
  res.end(`<!doctype html><html dir="rtl" lang="he"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Segev · חיבור וואטסאפ</title>
<style>body{font-family:-apple-system,Segoe UI,Heebo,Arial,sans-serif;background:#ECE7DF;color:#201D18;margin:0;
display:flex;min-height:100vh;align-items:center;justify-content:center}
.card{background:#fff;border:1px solid #E3DCD0;border-radius:18px;box-shadow:0 10px 28px rgba(0,0,0,.06);
padding:28px;max-width:420px;width:92%;text-align:center}
.logo{width:48px;height:48px;border-radius:14px;background:linear-gradient(150deg,#2B3C62,#15203A);color:#D4A94E;
display:grid;place-items:center;font-weight:800;margin:0 auto 14px}
h1{font-size:19px;margin:0 0 4px}.sub{color:#6A635A;font-size:13px;margin-bottom:18px}
img{width:240px;height:240px;border:1px solid #eee;border-radius:12px}
.st{font-weight:700;margin-top:14px}.ev{color:#6A635A;font-size:12px;margin-top:4px}
.ok{color:#0E9F6E}.wait{color:#B4690E}</style></head>
<body><div class="card"><div class="logo">SM</div>
<h1>חיבור וואטסאפ · Segev MKG</h1>
<div class="sub">סרקי את הקוד מהטלפון: וואטסאפ → מכשירים מקושרים → קישור מכשיר</div>
<div id="box">טוען…</div>
<div class="st" id="st"></div><div class="ev" id="ev"></div></div>
<script>
async function tick(){
 try{const r=await fetch('/status');const j=await r.json();
  const box=document.getElementById('box');
  if(j.status==='מחובר'){box.innerHTML='<div style="font-size:60px">✅</div>';}
  else if(j.qr){box.innerHTML='<img src="'+j.qr+'">';}
  else{box.textContent='מתחבר…';}
  const st=document.getElementById('st');st.textContent=j.status;st.className='st '+(j.status==='מחובר'?'ok':'wait');
  document.getElementById('ev').textContent=j.lastEvent+(j.me?(' · '+j.me):'');
 }catch(e){}
}
tick();setInterval(tick,2500);
</script></body></html>`);
});
app.get("/status", (_req, res) => res.json(view));
app.get("/healthz", (_req, res) => res.json({ ok: true, status: view.status }));
app.listen(PORT, () => log.info("web on " + PORT));

connect().catch((e) => { view.lastEvent = "שגיאת חיבור: " + e.message; });
