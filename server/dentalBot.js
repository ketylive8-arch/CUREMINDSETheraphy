// סמייל דסק — מוח ה-AI של בוט הלידים למרפאות שיניים.
// נתיב ציבורי POST /api/dental/chat. משתמש באותו OPENAI_API_KEY של CureMindset.
// בלי מפתח, או כשה-AI נכשל, מחזיר {fallback:true} והדף עובר למנוע המקומי שלו — הבוט לא נופל.
const express = require("express");

const router = express.Router();
const TOPICS = ["impl", "align", "aes", "pain", "check", "kids"];

// CORS פתוח רק לנתיב הזה, כדי שדף הבוט יוכל לרוץ גם מאתר של מרפאה.
router.use((req, res, next) => {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type");
  if (req.method === "OPTIONS") return res.sendStatus(204);
  next();
});

// הגבלת קצב פשוטה לכל IP: 30 הודעות בדקה.
const hits = new Map();
router.use((req, res, next) => {
  const ip = String(req.headers["x-forwarded-for"] || req.ip || "").split(",")[0].trim();
  const now = Date.now();
  const list = (hits.get(ip) || []).filter((t) => now - t < 60000);
  list.push(now);
  hits.set(ip, list);
  if (hits.size > 5000) hits.clear();
  if (list.length > 30) return res.status(429).json({ fallback: true, reason: "rate_limited" });
  next();
});

const clip = (v, n) => String(v == null ? "" : v).slice(0, n);

function systemPrompt(c, st) {
  return `את/ה העוזר/ת הדיגיטלי/ת של ${clip(c.name, 60)}, מרפאת שיניים פרטית בישראל. הרופא/ה: ${clip(c.doc, 60)}.
כתובת: ${clip(c.addr, 100)}. טלפון: ${clip(c.phone, 30)}. שעות: א׳–ה׳ ${clip(c.hours, 20)}, ו׳ 08:00–13:00. פגישת ייעוץ: 30 דקות, ${clip(c.price, 40)}.
מטופלים מגיעים ממודעות ממומנות בפייסבוק ובאינסטגרם. המטרה: מענה חם ואישי, ולהוביל לקביעת פגישת ייעוץ.

כללים:
- עברית טבעית וחמה, 1–3 משפטים קצרים. פנייה בשם כשידוע. בלי אימוג'י.
- אם השם עדיין לא ידוע, ענה/י בקצרה על מה שנשאל ושאל/י לשם.
- זהה/י את הטיפול: impl=השתלות, align=יישור שקוף, aes=ציפויים והלבנה, pain=כאב/דחוף, check=בדיקה וניקוי, kids=ילדים. שאל/י שאלת סינון אחת עליו.
- מחיר: לעולם לא לנקוב מחיר. להסביר שהמחיר תלוי בבדיקה, שבייעוץ מקבלים תוכנית והצעת מחיר, ושיש פריסה לתשלומים.
- לא לאבחן, לא להבטיח תוצאות, לא לתת הוראות טיפול מעבר לעזרה ראשונה בסיסית.
- כאב, נפיחות, שבר או דימום: urgent=true. קושי לנשום או לבלוע, נפיחות שמתפשטת לעין או לצוואר, חום גבוה או דימום שלא נעצר: danger=true, והתשובה מפנה מיד למד״א 101 או לחדר מיון.
- כשיש שם, טיפול ותשובה לשאלת הסינון, או כשהמטופל/ת מבקש/ת תור: action="offer_slots" (המערכת תציג מועדים פנויים בעצמה, אל תמציא/י שעות).
- קופות חולים: המרפאה פרטית, אפשר לבדוק החזר דרך ביטוח משלים או ביטוח שיניים.
- בקשה לדבר עם אדם: להבטיח שהצוות יחזור בשעות הפעילות ולתת את הטלפון.

מה ידוע עכשיו: שם=${clip(st.name, 30) || "לא ידוע"}, טיפול=${clip(st.topic, 10) || "לא ידוע"}, סינון=${clip(st.detail, 60) || "אין"}, דחוף=${st.urgent ? "כן" : "לא"}.

החזר/י JSON בלבד:
{"reply":"...","name":"שם פרטי אם נמסר עכשיו או ריק","topic":"impl|align|aes|pain|check|kids או ריק","detail":"תשובה לשאלת הסינון אם נמסרה או ריק","urgent":false,"danger":false,"action":"ask|offer_slots","chips":["עד 4 תשובות מהירות קצרות"]}`;
}

router.post("/chat", async (req, res) => {
  const apiKey = process.env.OPENAI_API_KEY;
  if (!apiKey) return res.json({ fallback: true, reason: "no_key" });
  const b = req.body || {};
  const history = (Array.isArray(b.history) ? b.history : [])
    .slice(-16)
    .map((m) => ({ role: m && m.role === "assistant" ? "assistant" : "user", content: clip(m && m.content, 600) }))
    .filter((m) => m.content);
  if (!history.length || history[history.length - 1].role !== "user") return res.status(400).json({ fallback: true, reason: "bad_history" });
  try {
    const r = await fetch("https://api.openai.com/v1/chat/completions", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${apiKey}` },
      body: JSON.stringify({
        model: "gpt-4o-mini",
        response_format: { type: "json_object" },
        temperature: 0.5,
        max_tokens: 350,
        messages: [{ role: "system", content: systemPrompt(b.clinic || {}, b.state || {}) }, ...history],
      }),
      signal: AbortSignal.timeout(15000),
    });
    if (!r.ok) throw new Error("openai " + r.status);
    const data = await r.json();
    const p = JSON.parse(data.choices?.[0]?.message?.content || "{}");
    if (typeof p.reply !== "string" || !p.reply.trim()) throw new Error("empty reply");
    res.json({
      ai: "gpt-4o-mini",
      reply: clip(p.reply, 700),
      name: clip(p.name, 30),
      topic: TOPICS.includes(p.topic) ? p.topic : "",
      detail: clip(p.detail, 60),
      urgent: !!p.urgent,
      danger: !!p.danger,
      action: p.action === "offer_slots" ? "offer_slots" : "ask",
      chips: (Array.isArray(p.chips) ? p.chips : []).slice(0, 4).map((x) => clip(x, 30)).filter(Boolean),
    });
  } catch (e) {
    console.error("[dental] AI failed:", e && e.message);
    res.json({ fallback: true, reason: "ai_error" });
  }
});

module.exports = router;
