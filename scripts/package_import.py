# -*- coding: utf-8 -*-
"""ייבוא חבילת התוכן של קטי (content/package/*.md) לעמודי האתר.

כללים (לפי 99-הנחיות-לקלוד-להעלאה-לאתר.md):
- מייבאים רק את "התוכן להדבקה באתר": טבלת SEO, הערות פנימיות, מיפויים והערות "ממתין לאישור" לא מתפרסמים.
- מחיר (350 ש"ח) לא מתפרסם בלי אישור: משפט עם המחיר מוחלף בניסוח "מחיר נמסר בשיחת ההיכרות".
- המלצות: רק הציטוט הקיים. כל הערה בסוגריים מרובעים שאינה קישור נמחקת.
- מילים אסורות (הנחיות קטי) מוחלפות אוטומטית.
"""
import os, re, html

PKG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "content", "package")

# ---------- החלפת מילים אסורות ----------
WORDS = [
    (r"הבעיה מתחילה", "הקושי מתחיל"), (r"הבעיה היא", "הקושי הוא"), (r"הבעיה אינה", "הקושי אינו"), (r"הבעיה", "הקושי"),
    (r"כבעיה", "כקושי"), (r"בעיה", "קושי"),
    (r"אינו אויב", "אינו נגדך"), (r"לא אויב", "לא נגדך"),
    (r"תסמין גופני", "סימן גופני"), (r"תסמינים גופניים", "סימנים גופניים"), (r"לא תמיד נראה כמו משבר", "לא תמיד נראה כמו תקופה קשה"),
    (r"לפני שמנסים לתקן", "לפני שמנסים לשנות"), (r"לתקן את המצגת", "לשפר את המצגת"),
    (r"מצוקה חריפה", "קושי חריף"), (r"מצוקה משמעותית", "קושי משמעותי"), (r"מצוקה מתמשכת", "קושי מתמשך"), (r"מצוקה גבוהה", "קושי גבוה"),
    (r"מצוקה", "קושי"),
    (r"אזעקה", "התרעה"),
    (r"(?<![א-ת])([ובלמהשכ]{0,2})לחץ(?![א-ת])", r"\1מתח"),
]


AGE = [(r",?\s*לקהל מגיל 11 ומעלה", ""), (r"ומעלה מגיל 11", "ומעלה"), (r"\s+מגיל 11 ומעלה", ""), (r"\s+מגיל 11", "")]


def deage(t):
    """כותרות ותתי-כותרות בלי גיל התחלה (הנחיית קטי 24.12)."""
    for a, b in AGE:
        t = re.sub(a, b, t)
    return t


def clean_words(t):
    for a, b in WORDS:
        t = re.sub(a, b, t)
    return t


# ---------- קריאה ופירוק ----------
def read(name):
    p = os.path.join(PKG, name)
    t = open(p, encoding="utf-8").read()
    return t.replace('<div dir="rtl">', "").replace("</div>", "")


def table_rows(lines):
    rows = {}
    for l in lines:
        if not l.startswith("|"):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", l.strip().strip("|"))]
        if len(cells) >= 2 and not set(cells[0]) <= set("-: "):
            rows[cells[0].lower()] = cells[1]
    return rows


def seo_from(text):
    lines = text.splitlines()
    rows = table_rows(lines)
    def get(*keys):
        for k, v in rows.items():
            if any(x in k for x in keys):
                return v.replace("\\|", "|").replace("`", "")
        return ""
    return dict(slug=get("slug"), title=get("title"), meta=get("meta"), h1=get("h1"))


def body_of(text, marker=None):
    """החלק להדבקה באתר: מה-H1 הראשון אחרי הטבלה/הסמן."""
    if marker:
        i = text.index(marker)
        text = text[i:]
    else:
        # קבצים 01-10: אחרי טבלת ה-SEO, אחרי '---' ראשון
        m = re.search(r"^---\s*$", text, re.M)
        text = text[m.end():] if m else text
    m = re.search(r"^# .+$", text, re.M)
    return text[m.start():]


# ---------- Markdown -> HTML ----------
def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?![\*\w])", r"<i>\1</i>", s)
    def link(m):
        u = m.group(2).replace("/digital-support", "/today")
        ext = ' target="_blank" rel="noopener"' if u.startswith("http") else ""
        return f'<a href="{u}"{ext}>{m.group(1)}</a>'
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, s)
    return s


NOTE_WORDS = ("אישור", "אימות", "הערה", "ממתין", "לפרסם", "פנימי", "להטמעה")


def is_note(line):
    l = line.strip()
    return l.startswith("[") and l.endswith("]") and "](" not in l


def strip_price(par):
    par = re.sub(r"\s*[—–-]\s*\d{1,2}:\d{2}(?=\D|$)", "", par)  # משכי הקלטות (דקות:שניות) לא מוצגים
    """משפטים עם מחיר מפורש מוחלפים בניסוח מאושר (99: מחיר רק באישור קטי)."""
    if "350" not in par and "₪" not in par:
        return par
    parts = re.split(r"(?<=[\.\!\?])\s+", par)
    out, done = [], False
    for p in parts:
        if "350" in p or "₪" in p:
            if not done:
                out.append("מחיר המפגש נמסר בשיחת ההיכרות.")
                done = True
        else:
            out.append(p)
    return " ".join(out)


def md_blocks(md):
    md = re.sub(r"\[(?:מקום|לאימות|הערה)[^\]]*\]", "", md)
    """מחזיר רשימת בלוקים: ('h1'|'h2'|'h3'|'p'|'ul'|'ol'|'quote'|'table'|'cta', data)."""
    lines = md.splitlines()
    out, i = [], 0
    while i < len(lines):
        l = lines[i].rstrip()
        s = l.strip()
        if not s or re.fullmatch(r"-{3,}", s):
            i += 1; continue
        if s.startswith("### "): out.append(("h3", s[4:])); i += 1; continue
        if s.startswith("## "): out.append(("h2", s[3:])); i += 1; continue
        if s.startswith("# "): out.append(("h1", s[2:])); i += 1; continue
        if is_note(s): i += 1; continue
        if s.startswith("|"):
            tb = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tb.append(lines[i].strip()); i += 1
            out.append(("table", tb)); continue
        if s.startswith(">"):
            q = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q.append(lines[i].strip().lstrip(">").strip()); i += 1
            out.append(("quote", " ".join(x for x in q if x))); continue
        if re.match(r"^[-*] ", s):
            it = []
            while i < len(lines) and re.match(r"^\s*[-*] ", lines[i]):
                it.append(re.sub(r"^\s*[-*] ", "", lines[i]).strip()); i += 1
            out.append(("ul", it)); continue
        if re.match(r"^\d+\. ", s):
            it = []
            while i < len(lines) and re.match(r"^\s*\d+\. ", lines[i]):
                it.append(re.sub(r"^\s*\d+\. ", "", lines[i]).strip()); i += 1
            out.append(("ol", it)); continue
        # כפתור: שורה של טקסט מודגש בלבד
        m = re.fullmatch(r"\*\*(.+?)\*\*", s)
        if m and ("שיחת" in m.group(1) or "כפתור" in m.group(1) or "לקבוע" in m.group(1)):
            label = re.sub(r"^\[?כפתור[^:]*:\s*", "", m.group(1)).strip("[] ")
            lm = re.fullmatch(r"\[?(.+?)\]\((/[^)]*)\)", label)
            if lm:
                label = lm.group(1) + "||" + lm.group(2)
            out.append(("cta", label)); i += 1; continue
        out.append(("p", s)); i += 1
    return out


def render_table(tb):
    rows = [[c.strip() for c in r.strip("|").split("|")] for r in tb]
    rows = [r for r in rows if not all(set(c) <= set("-: ") for c in r)]
    if not rows: return ""
    head, body = rows[0], rows[1:]
    h = "".join(f"<th>{inline(c)}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
    return f'<div class="tbl"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


# הכשרות שטרם אומתו (99: לא מתפרסמות עד אימות בתעודה ואישור קטי)
UNVERIFIED = ("UPW", "בית הספר לאימון של טוני רובינס", "Robbins-Madanes", "Children Practitioner", "איגוד")


def verified(items):
    return [x for x in items if not any(u in x for u in UNVERIFIED)]


def render_blocks(blocks, cta_html):
    out = []
    for k, d in blocks:
        if k == "h3": out.append(f"<h3>{inline(d)}</h3>")
        elif k == "p": out.append(f"<p>{inline(strip_price(d))}</p>")
        elif k == "ul": out.append('<ul class="list">' + "".join(f"<li>{inline(strip_price(x))}</li>" for x in verified(d)) + "</ul>")
        elif k == "ol": out.append("<ol>" + "".join(f"<li>{inline(strip_price(x))}</li>" for x in verified(d)) + "</ol>")
        elif k == "quote": out.append(f'<blockquote class="pq">{inline(d)}</blockquote>')
        elif k == "table": out.append(render_table(d))
        elif k == "cta": out.append(cta_html(d))
    return "".join(out)


def render_folded(blocks, cta_html, opened=False):
    """מקטע עם 3 כותרות-משנה ומעלה: כל כותרת-משנה נפתחת בלחיצה, כדי לקצר את הגלילה (התוכן המלא נשאר בדף)."""
    if sum(1 for k, _ in blocks if k == "h3") < 3:
        return render_blocks(blocks, cta_html)
    out, i = [], 0
    while i < len(blocks) and blocks[i][0] != "h3":
        out.append(blocks[i]); i += 1
    html_ = render_blocks(out, cta_html)
    while i < len(blocks):
        title = blocks[i][1]; i += 1
        grp = []
        while i < len(blocks) and blocks[i][0] != "h3":
            grp.append(blocks[i]); i += 1
        html_ += f'<details class="fold"{" open" if opened else ""}><summary>{inline(title)}</summary><div class="fold-in">{render_blocks(grp, cta_html)}</div></details>'
    return html_


def faq_pairs(blocks):
    pairs, q, a = [], None, []
    for k, d in blocks:
        if k == "h3":
            if q: pairs.append((q, a))
            q, a = d, []
        elif q and k in ("p", "ul", "ol"):
            a.append((k, d))
    if q: pairs.append((q, a))
    return pairs


def plain(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(s))).strip()


def build_body(md, cta_html, photo=None, alt=""):
    """מחזיר (h1, body_html, faq_list)."""
    blocks = md_blocks(clean_words(md))
    blocks = [(k, deage(d)) if k in ("h1", "h2", "h3") else (k, d) for k, d in blocks]
    # הסרת מקטעים פנימיים
    clean, skip = [], False
    for k, d in blocks:
        if k == "h2":
            skip = any(w in d for w in ("פנימי", "מיפוי", "ממתין"))
        if not skip:
            clean.append((k, d))
    blocks = clean
    h1 = next(d for k, d in blocks if k == "h1")
    rest = blocks[1:]
    # hero: עד ה-H2 הראשון
    idx = next((n for n, (k, d) in enumerate(rest) if k == "h2"), len(rest))
    intro, secs = rest[:idx], rest[idx:]
    lead = ""
    if intro and intro[0][0] == "p":
        lead = inline(deage(strip_price(intro[0][1]))); intro = intro[1:]
    elif intro and intro[0][0] == "cta":
        pass
    ctas = [d for k, d in intro if k == "cta"]
    paras = [(k, d) for k, d in intro if k != "cta"]
    # אם הפסקה הראשונה היא כותרת-משנה מודגשת בלבד, היא ה-lead
    intro_html = render_blocks(paras, cta_html)
    btn = cta_html(ctas[0]) if ctas else cta_html("לקבוע שיחת היכרות של 20 דקות")
    fig = f'<figure><img src="{photo}" alt="{html.escape(alt)}" width="640" height="800" fetchpriority="high"></figure>' if photo else ""
    cls = "hero photo" if photo else "hero"
    hero = f'<section class="{cls}"><div class="wrap hero-in"><div><h1>{html.escape(h1)}</h1><p class="lead">{lead}</p>{intro_html}{btn}</div>{fig}</div></section>'
    # מקטעים
    body, faq_all = [hero], []
    n = 0
    while n < len(secs):
        k, d = secs[n]
        assert k == "h2"
        m = n + 1
        while m < len(secs) and secs[m][0] != "h2":
            m += 1
        inner = secs[n + 1:m]
        if "שאלות" in d and any(x[0] == "h3" for x in inner):
            pairs = faq_pairs(inner)
            det = ""
            for q, a in pairs:
                ans = render_blocks(a, cta_html)
                det += f"<details><summary>{inline(q)}</summary>{ans}</details>"
                faq_all.append((plain(inline(q)), plain(ans)))
            tail = render_blocks([x for x in inner if x[0] not in ("h3",) and not any(x is y for _, aa in pairs for y in aa)] if False else [], cta_html)
            body.append(f'<section class="sec"><div class="wrap"><h2>{inline(d)}</h2><div class="faq">{det}</div></div></section>')
        else:
            body.append(f'<section class="sec"><div class="wrap"><h2>{inline(d)}</h2><div class="txt">{render_folded(inner, cta_html, "הקלטות" in d)}</div></div></section>')
        n = m
    return h1, "".join(body), faq_all
