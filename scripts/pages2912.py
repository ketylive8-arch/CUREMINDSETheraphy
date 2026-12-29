# -*- coding: utf-8 -*-
"""29.12.2026: מדריך השיפוץ דף-דף שקטי העלתה (content/brief-2912).
כותרות, כפתור, שורות קבועות ו-SEO: מילה במילה מהקבצים. גוף הטקסט: קיצור של הטקסט הקיים
(content/snapshot-2912), לפי מספר פסקה ומשפטים. לא כותבים כאן ניסוחים חדשים."""
import glob, html, json, os, re
from bs4 import BeautifulSoup

CAL = "https://calendly.com/ketysegev/meet-with-me"
WA = "https://wa.me/972543032349?text=" + "%D7%A9%D7%9C%D7%95%D7%9D%20%D7%A7%D7%98%D7%99%2C%20%D7%90%D7%A9%D7%9E%D7%97%20%D7%9C%D7%A9%D7%99%D7%97%D7%AA%20%D7%94%D7%99%D7%9B%D7%A8%D7%95%D7%AA"
CTA = "לקבוע שיחת היכרות של 20 דקות"
UNDER = "בלי התחייבות ובלי מכירה. מבינים מה קורה, מה כבר ניסית ומה הצעד הבא. גם אם התשובה היא שזה לא בשבילך, אגיד את זה ישר."
BOUND = "אימון רגשי בשיטת NLP. לא פסיכותרפיה, לא אבחון ולא תחליף לטיפול נפשי או רפואי. בקושי או בסיכון: ער״ן 1201. בחירום רפואי: מד״א 101."
AUD = "ליווי לנוער, לצעירים ולמבוגרים מגיל 11, עם דגש על צעירים. כשמדובר בנוער, ההורים שותפים."
DIGITAL = "בהמשך ייפתחו באתר גם תוכניות דיגיטליות עם סוכן קולי לפי נושא. כרגע הן בהכנה, ומתחילים בשיחת היכרות."
PRICE = "מחיר המפגש נמסר בשיחת ההיכרות, כדי שהמסלול ייבנה לפי הצורך."
STAGE4 = "העצמה היא החיבור לחיים עצמם. בונים שגרה, גבולות וצעד הבא שאפשר להחזיק גם ביום עמוס וגם ביום קשה, ובודקים במפגש הבא מה עבד ומה מבקש דיוק. לא מסיימים רק כשמרגישים טוב באותו יום. בונים דרך."
QUOTE = "החזרת לי את האוויר. חזרתי לחיות."
QNOTE = "מילים של לקוח שעבר תהליך. אין הבטחה לתוצאה זהה."
KRAYOT = "טיפול-רגשי-בקריות/index.html"
ROOT = ""
_cache = {}


def esc(t):
    return html.escape(t, quote=False)


def blocks(p):
    if p not in _cache:
        s = BeautifulSoup(open(os.path.join(ROOT, "content/snapshot-2912", p + ".html"), encoding="utf-8").read(), "html.parser")
        _cache[p] = [x for x in s.find("main").find_all(["h1", "h2", "h3", "summary", "p", "li"])
                     if not (x.name in ("p", "li") and x.find(["p", "li"])) and x.get_text(strip=True)]
    return _cache[p]


def sents(t):
    return [x for x in re.split(r"(?<=[.!?])\s+", t.strip()) if x]


def T(page, i, sl=None):
    """טקסט פסקה, או משפטים מתוכה (sl: '0-2' או '1,3')."""
    t = " ".join(blocks(page)[i].get_text(" ", strip=True).split())
    t = re.sub(r" ([,.:;?!])", r"\1", t)
    if sl is None:
        return t
    ss = sents(t)
    out = []
    for part in sl.split(","):
        a, _, b = part.partition("-")
        out += ss[int(a):int(b or a) + 1]
    return " ".join(out)


def paras(t):
    """מפצל לפסקאות קצרות (עד כארבע שורות בנייד), בלי לשנות מילה."""
    out, cur = [], ""
    for s in sents(t):
        if cur and len(cur) + len(s) > 190:
            out.append(cur)
            cur = s
        else:
            cur = (cur + " " + s).strip()
    out.append(cur)
    return "".join(f"<p>{esc(x)}</p>" for x in out)


def P(page, *refs):
    return "".join(paras(T(page, *r) if isinstance(r, tuple) else T(page, r)) for r in refs)


def UL(page, *ids):
    return '<ul class="list">' + "".join(f"<li>{esc(T(page, i))}</li>" for i in ids) + "</ul>"


def OL(items):
    return '<ul class="list">' + "".join(f"<li>{esc(x)}</li>" for x in items) + "</ul>"


def sec(h2, body, wide=False):
    head = f'<div class="heading-section text-center mb-4"><h2>{esc(h2)}</h2></div>' if h2 else ""
    return f'<section class="ftco-section"><div class="container"><div class="row justify-content-center"><div class="col-lg-{11 if wide else 8}">{head}{body}</div></div></div></section>'


def cols(items, icons=None):
    """טורים בלי מסגרות (קטי: בלי ריבועים). items: (כותרת, טקסט, קישור או None)."""
    out = ""
    for i, (t, p, u) in enumerate(items):
        mark = f'<span class="ic {icons[i % len(icons)]}" aria-hidden="true"></span>' if icons else ""
        title = f'<a href="{u}">{esc(t)}</a>' if u else esc(t)
        out += f"<div>{mark}<h3>{title}</h3><p>{esc(p)}</p></div>"
    return f'<div class="cols n{min(len(items), 4) if len(items) != 6 else 3}">{out}</div>'


def cure(steps):
    """ארבעת שלבי CURE ממוספרים. steps: שלושה משפטים קיימים לשלבים 1-3; שלב 4 מהקובץ."""
    names = ("בהירות", "שחרור", "חיווט מחדש", "העצמה")
    body = list(steps) + [STAGE4]
    return '<ol class="cure">' + "".join(f"<li><h3>{n}</h3>{paras(b)}</li>" for n, b in zip(names, body)) + "</ol>"


def quote():
    return f'<section class="ftco-section quote-sec"><div class="container text-center"><blockquote class="pq">״{QUOTE}״</blockquote><p>{QNOTE}</p></div></section>'


def cta(href=CAL, under=False):
    note = f'<p class="under">{UNDER}</p>' if under else ""
    return f'<p class="cta-wrap"><a class="btn btn-primary cta" href="{href}" target="_blank" rel="noopener">{CTA}</a></p>{note}'


def links(*pairs):
    return '<p class="rel">' + " · ".join(f'<a href="{u}">{t}</a>' for u, t in pairs) + "</p>"


def end(rel_links="", button=True, aud=True, href=CAL, extra=""):
    a = f'<p class="aud">{AUD}</p>' if aud else ""
    b = cta(href) if button else ""
    return f'<section class="ftco-section end-sec"><div class="container"><div class="row justify-content-center"><div class="col-lg-8 text-center">{extra}{a}{b}<p class="bound">{BOUND}</p>{rel_links}</div></div></div></section>'


def hero(h1, sub, img=None, href=CAL, button=True, extra="", subraw=False):
    inner = f'<h1>{h1}</h1><p class="lead">{sub}</p>' + (cta(href, under=True) if button else "") + extra
    if img:
        src, alt = img
        art = " art" if src == "curemindset-teens" else ""
        return f'<div class="page-banner"><div class="container"><div class="row align-items-center"><div class="col-md-7">{inner}</div><div class="col-md-5"><img class="img-fluid banner-img{art}" src="/images/{src}.jpg" alt="{alt}" fetchpriority="high"></div></div></div></div>'
    return f'<div class="page-banner"><div class="container"><div class="row justify-content-center"><div class="col-lg-8">{inner}</div></div></div></div>'


KETY = "קטי שגב, מייסדת CureMindset"
A = "/programs/anxiety"
SC = "/programs/self-confidence"
RL = {"adults": ("/adults", "ליווי לצעירים ולמבוגרים"), "teens": ("/teens", "ליווי לנוער ולהורים"), "anx": (A, "חרדה ורוגע"),
      "sc": (SC, "ביטחון עצמי ודימוי עצמי"), "method": ("/method", "שיטת CureMindset"), "today": ("/today", "כלים בקולי בין המפגשים"),
      "contact": ("/contact", "יצירת קשר"), "programs": ("/programs", "תוכניות CureMindset"), "fears": ("/programs/fears", "פחדים"),
      "first": ("/first-aid", "עזרה ראשונה לחרדה"), "proc": ("/procrastination", "דחיינות"), "flag": ("/articles/successful-outside-noisy-inside", "מצליח מבחוץ, רועש מבפנים")}


def L(*keys):
    return links(*[RL[k] for k in keys])


# ---------------------------------------------------------------- בית
def home():
    topics = [("חרדה", T("index", 9), A), ("ביטחון עצמי", T("index", 11), SC),
              ("פחדים", "לפרק פחד מסוים בצעדים מדורגים ולחזור לעשות את מה שנמנעתם ממנו.", "/programs/fears"),
              ("דחיינות", "להבין למה דוחים, ולבנות התחלה, התמדה וסיום של משימות.", "/procrastination")]
    who = [(T("index", 4), T("index", 5), "/adults"), (T("index", 6), T("index", 7), "/teens"), (T("index", 8), T("index", 9), A)]
    faq = "".join(f"<details><summary>{esc(T('index', q))}</summary>{paras(a)}</details>" for q, a in
                  ((74, T("index", 75)), (76, T("index", 77, "0-1")), (78, T("index", 79)), (80, PRICE), (82, T("index", 83, "0"))))
    sub = ("קטי שגב, מייסדת CureMindset, אימון רגשי בשיטת NLP ותהליכים שמחזירים ביטחון ותנועה, לקהל מגיל 11 ומעלה. "
           "מבחוץ הכל נראה בסדר. מבפנים הרעש לא עוצר. אם זה מוכר, הגעת למקום הנכון.")
    m = f'<div class="hero-wrap home"><div class="slider-item" style="background-image:url(/images/kety-folder.jpg)" role="img" aria-label="{KETY}"><div class="overlay"></div><div class="container"><div class="row no-gutters slider-text align-items-center justify-content-start"><div class="col-md-6"><div class="text w-100"><h1>ביטחון פנימי שמחזיר אותך לתנועה</h1><p class="lead2">{sub}</p>{cta(under=True)}</div></div></div></div></div></div>'
    m += sec("עם מה אפשר להגיע", cols(topics, ["flaticon-stress", "flaticon-marriage", "flaticon-goal", "flaticon-event"]), True)
    m += quote()
    m += sec(T("index", 15), P("index", (16, "0-3"), (17, "1-2")))
    m += sec(T("index", 19), cols(who), True)
    m += sec(T("index", 30), cure([T("index", 33, "0-1"), T("index", 35, "0-1"), T("index", 37, "0-1")]) + '<p class="rel"><a href="/method">איך שיטת CureMindset עובדת</a></p>', True)
    m += sec(T("index", 42), P("index", (44, "0-1")) + UL("index", 54, 55, 56, 57, 58))
    m += sec(T("index", 62), f'<p class="text-center">{T("index", 63)}</p><p class="text-center"><a href="/about">לסיפור של קטי ולהכשרות</a></p>')
    m += sec(T("index", 73), f'<div class="faq">{faq}</div>')
    m += end(L("adults", "teens", "anx", "method", "today", "contact"), aud=False)
    return m


# ---------------------------------------------------------------- אודות
def about():
    m = hero("אני קטי שגב. אני מחזירה לאנשים את האוויר.",
             "מייסדת CureMindset, מנטורית לריפוי רגשי NLP. מתוך הדרך האישית שלי בניתי שיטה שמתחילה בביטחון עצמי ומחזירה אנשים לתנועה.",
             ("kety-about", KETY))
    m += sec(T("about", 6), P("about", (7, "0-2"), (9, "0-2"), (13, "0")))
    m += sec(T("about", 43), OL([T("about", 46), T("about", 48), T("about", 50)]) + P("about", (47, "0"), (49, "1-2")))
    m += sec("שיטת CureMindset", cure([T("method", 12, "0"), T("method", 16, "0"), T("method", 20, "0")]), True)
    m += sec(T("about", 27), UL("about", 29, 30, 31))
    m += sec("למי אני עוזרת", paras(T("about", 3, "1")) + L("adults", "teens", "anx", "sc"))
    m += quote()
    m += end(L("method", "programs", "contact"), aud=False)
    return m


# ---------------------------------------------------------------- שיטה
def method():
    m = hero("שיטת CureMindset: ארבעה שלבים, בלי קסמים",
             "בהירות, שחרור, חיווט מחדש והעצמה. תהליך אימון רגשי בשיטת NLP, בקצב אישי, עם כלי תרגול בקולי בין המפגשים.")
    m += sec(T("method", 3), OL([T("method", 4, "0"), T("method", 5, "0"), T("method", 6, "0")]))
    m += sec(T("method", 10), cure([T("method", 12, "0-1"), T("method", 16, "0-1"), T("method", 20, "0-1")]), True)
    m += sec(T("method", 26), UL("method", 51, 52, 53, 54))
    m += sec("בין המפגשים", P("method", (32, "0"), (33, "0-1")) + P("method", (35, "0")))
    m += end(L("programs", "adults", "today", "contact"))
    return m


# ---------------------------------------------------------------- תוכניות
CARD = [("/adults", "צעירים ומבוגרים", "חרדה, השוואה, מחשבות בלופ וקושי להחליט.", "brand-transformation"),
        ("/teens", "נוער, עם ההורים כשותפים", "ליווי מגיל 11, בשפה ובקצב שמתאימים לגיל.", "curemindset-teens"),
        (A, "חרדה ורוגע", "לזהות מה מפעיל את הגוף, להרגיע ולהתקדם בצעדים קטנים.", "brand-mind"),
        (SC, "ביטחון עצמי ודימוי עצמי", "לעבוד על ביקורת עצמית והשוואה, ולבנות ביטחון שמחזיק.", "kety-about"),
        ("/programs/fears", "פחדים", "לפרק פחד מסוים בצעדים מדורגים ולחזור לעשות את מה שנמנעתם ממנו.", "kety-digital")]


def programs():
    m = hero("תוכניות CureMindset: בוחרים נושא, מתחילים בשיחה",
             "תוכנית אישית של 5 עד 12 מפגשים ומעלה, פרונטלי בקריית מוצקין או בקריית חיים, או בזום. המסלול המדויק נבנה אחרי שיחת היכרות.")
    where = "".join(f"<li>{esc(T('programs', i))}</li>" for i in (46, 47, 48, 49, 50))
    m += sec(T("programs", 44).rstrip("?"), P("programs", 45) + f'<ul class="list">{where}</ul>')
    cards = "".join(f'<a class="prog-card" href="{u}"><img src="/images/{img}.jpg" alt="" loading="lazy" width="400" height="260"><span class="pc-body"><b>{t}</b><span>{d}</span></span></a>' for u, t, d, img in CARD)
    m += sec("התוכניות", f'<div class="prog-cards">{cards}</div>' + links(("/procrastination", "דחיינות: להבין את המנגנון ולחזור לתנועה")), True)
    m += sec("מה כלול בתוכנית אישית", UL("programs", 54, 55, 56, 57))
    icons = ["flaticon-stress", "flaticon-marriage", "flaticon-account", "flaticon-skills", "flaticon-goal", "flaticon-performance", "flaticon-event", "flaticon-crm"]
    topic = []
    for i in range(8, 39, 3):
        name = T("programs", i)
        topic.append((name, T("programs", i + 1, "0"), {"חרדה ורוגע": A, "ביטחון עצמי": SC, "פחד": "/programs/fears"}.get(name)))
    m += sec(T("programs", 6), cols(topic, icons), True)
    m += sec(T("programs", 98), paras(T("programs", 99, "0,2-3")))
    m += sec("מחיר ומקום", paras(PRICE) + UL("programs", 76, 77) + f'<p class="digital">{DIGITAL}</p>')
    m += end(L("contact", "proc"))
    return m


# ---------------------------------------------------------------- מבוגרים
def adults():
    m = hero("הכל מסודר חוץ מהראש",
             "ליווי רגשי בשיטת NLP לצעירים ולמבוגרים מוכשרים שחיים עם חרדה, השוואה, מחשבות בלופ וקושי להחליט. ביטחון עצמי תחילה, ואז תנועה.",
             ("kety-920", KETY))
    m += sec(T("adults", 7), P("adults", (2, "0-1")) + UL("adults", 8, 9, 10, 11, 12))
    m += sec(T("adults", 17), P("adults", (18, "0-1"), (19, "0-1"), 20))
    m += sec(T("adults", 35), cure([T("adults", 38), T("adults", 40, "0-1"), T("adults", 42)]), True)
    m += sec("מה כלול", P("adults", (63, "0-2")) + UL("adults", 68, 69))
    m += quote()
    q = "".join(f"<details><summary>{esc(T('adults', i))}</summary>{paras(T('adults', i + 1))}</details>" for i in (78, 80, 82, 88))
    m += sec(T("adults", 77), f'<div class="faq">{q}</div>')
    m += end(L("method", "sc", "flag", "contact"))
    return m


# ---------------------------------------------------------------- נוער והורים
def teens():
    m = hero("כשהנער נראה בסדר, אבל לא מרגיש בסדר",
             "ליווי רגשי בשיטת NLP לנוער מגיל 11, עם ההורים כשותפים. שיחת ההיכרות הראשונה היא עם ההורים, בלי התחייבות.",
             ("curemindset-teens", "איור של בני נוער בלמידה"))
    m += sec("מה רואים בבית", P("cure-teens", (2, "0-2")) + UL("cure-teens", 9, 10, 11, 12, 13, 14))
    m += sec(T("cure-teens", 22), P("cure-teens", (3, "0"), (23, "0-1"), 24))
    m += sec(T("cure-teens", 58), cure([T("cure-teens", 61), T("cure-teens", 63, "0"), T("cure-teens", 65)]) , True)
    rules = [(re.sub(r"^\d\.\s*", "", T("cure-teens", i)), T("cure-teens", i + 1, "0-1"), None) for i in (52, 54, 56)]
    m += sec(T("cure-teens", 51), cols(rules), True)
    stat = T("cure-teens", 21, "0")
    m += sec("", f'<p class="stat">{esc(stat)} <a href="https://www.who.int/News-Room/Fact-Sheets/Detail/Adolescent-Mental-Health" target="_blank" rel="noopener">מקור: ארגון הבריאות העולמי</a></p>')
    free = '<p><a href="/first-aid">תרגול הרגעה חינמי של שבע דקות</a></p>'
    m += end(L("anx", "today", "contact"), extra=free)
    return m


# ---------------------------------------------------------------- חרדה
def anxiety():
    m = hero("כשהגוף מגיב לפני שהראש מספיק להבין",
             "ליווי רגשי בשיטת NLP לחרדה ולרוגע, בצעדים קטנים ובקצב שלך. מזהים מה מפעיל, מרגיעים את הגוף ובונים תגובה חדשה.")
    m += sec("איך זה מרגיש בגוף", P("anxiety", 2, 3) + UL("anxiety", 10, 11, 12, 13, 14))
    m += sec(T("anxiety", 18), P("anxiety", (19, "0-2")) + UL("anxiety", 21, 22, 23, 24, 25, 26))
    m += sec(T("anxiety", 39), cure([T("anxiety", 41), T("anxiety", 44, "0-1"), T("anxiety", 46, "0-1")]), True)
    m += sec(T("anxiety", 50), P("anxiety", 51, 52) + '<p><a href="/first-aid">תרגול הרגעה חינמי של שבע דקות</a></p>')
    m += sec("", f'<p class="stat">{esc(T("anxiety", 1, "0"))}</p>')
    m += end(L("first", "method", "today", "contact"))
    return m


# ---------------------------------------------------------------- ביטחון עצמי
def confidence():
    m = hero("ביטחון עצמי שלא תלוי במחמאה האחרונה",
             "עבודה רגשית בשיטת NLP על ביקורת עצמית, השוואה ודימוי עצמי, כדי להישאר עם עצמך גם כשהרעש עולה ולבחור צעד.")
    m += sec(T("self-confidence", 7), P("self-confidence", 2) + UL("self-confidence", 8, 9, 10, 11, 12, 13))
    m += sec(T("self-confidence", 16), P("self-confidence", 18, (19, "0-2")) + UL("self-confidence", 46, 47, 48, 49, 50))
    m += sec(T("self-confidence", 32), cure([T("self-confidence", 34, "0"), T("self-confidence", 36, "0"), T("self-confidence", 38, "0")]), True)
    m += quote()
    m += end(L("adults", "flag", "contact"))
    return m


# ---------------------------------------------------------------- פחדים
def fears():
    m = hero("לא קופצים לפחד הכי גדול. מתחילים בצעד שאפשר לעמוד בו",
             "ליווי רגשי בשיטת NLP לפחדים, בהדרגה ובקצב אישי, עם כלי תרגול בקולי בין המפגשים.")
    m += sec(T("fears", 17), P("fears", (2, "0-2"), 3, (19, "0-1")))
    m += sec(T("fears", 21), P("fears", 22, (23, "0-2"), (24, "0-1")))
    m += sec(T("fears", 31), cure([T("fears", 33), T("fears", 35, "0"), T("fears", 37, "0")]), True)
    m += end(L("anx", "method", "contact"))
    return m


# ---------------------------------------------------------------- דחיינות
def procrastination():
    m = hero("יודע בדיוק מה צריך לעשות. ועדיין דוחה",
             "ליווי רגשי בשיטת NLP לדחיינות, מהמנגנון שמתחת לפני השטח ועד צעד קטן שאפשר באמת לעשות השבוע.")
    m += sec(T("procrastination", 11), P("procrastination", 1, 2) + UL("procrastination", 12, 13, 14, 15, 16, 18))
    folds = "".join(f'<details><summary>{esc(T("procrastination", i))}</summary>{paras(T("procrastination", i + 1))}</details>' for i in (22, 24, 26, 28, 30))
    m += sec(T("procrastination", 20), P("procrastination", (8, "0-1"), 10) + f'<div class="faq">{folds}</div>')
    m += sec("כלי אחד קטן", P("procrastination", 52))
    m += sec(T("procrastination", 39), cure([T("procrastination", 41), T("procrastination", 43, "0"), T("procrastination", 45, "0-1")]), True)
    m += end(L("adults", "sc", "contact"))
    return m


# ---------------------------------------------------------------- כלים בקולי
def today():
    player = f'<div class="one-player"><audio controls preload="none" src="/audio/morning-meditation.m4a" aria-label="תרגול בוקר בקולה של קטי"></audio></div>'
    m = hero("הקול שלי איתך גם בין המפגשים",
             "תרגולים והקלטות בקולי האמיתי, ככלי תרגול עצמי בתוך תהליך מלווה. לא שירות חירום ולא מענה בזמן אמת.",
             extra=player)
    m += sec(T("app-today", 5), P("app-today", 6, (7, "0-1")))
    need = [("תרגול בוקר בקולי", "פתיחת יום עם פחות מתח ויותר בהירות.", None),
            ("תרגול מודרך", "כפתור חירום ותרגול להרגעת הגוף ברגע של עומס.", "/practice"),
            ("עזרה ראשונה לחרדה", "תרגול מוקלט של שבע דקות לרגע שבו החרדה עולה.", "/first-aid")]
    m += sec("לפי הרגע שבו אתם נמצאים", cols(need, ["flaticon-event", "flaticon-skills", "flaticon-stress"]), True)
    m += sec(T("app-today", 16), UL("app-today", 18, 19, 21) + f'<p class="digital">{DIGITAL}</p>')
    m += end(L("method", "programs", "contact"))
    return m


# ---------------------------------------------------------------- שאלות נפוצות
def faq():
    def d(i, text):
        return f'<details><summary>{esc(T("faq", i))}</summary>{paras(text)}</details>'

    m = hero("שאלות נפוצות, תשובות ישרות",
             "מי אני, למי הליווי מתאים, כמה מפגשים, איפה נפגשים ומה הגבולות. בלי אותיות קטנות.")
    groups = [
        ("מי ומה", [d(4, T("faq", 5)), d(7, T("faq", 8)), d(9, T("faq", 10, "0-1")), d(11, T("faq", 12, "0-2")), d(77, T("faq", 78, "0-1"))]),
        (T("faq", 14), [d(15, T("faq", 16)), d(18, T("faq", 19)), d(20, T("faq", 21)), d(49, T("faq", 50, "0-1")), d(52, T("faq", 53))]),
        (T("faq", 24), [d(25, PRICE), d(28, T("faq", 29, "0-1")), d(31, T("faq", 32, "0")), d(34, T("faq", 35, "0")), d(37, T("faq", 38, "0"))]),
        (T("faq", 39), [d(40, T("faq", 41)), d(43, T("faq", 44, "0-1")), d(46, T("faq", 47))]),
        ("גבולות", [d(55, T("faq", 56)), d(63, T("faq", 64, "0-1"))]),
    ]
    for h, items in groups:
        m += sec(h, f'<div class="faq">{"".join(items)}</div>')
    m += end(L("contact", "programs", "method"))
    return m


# ---------------------------------------------------------------- יצירת קשר
FORM = ('<form class="lead-form" id="leadForm" novalidate>'
        '<label for="f-name">שם</label><input autocomplete="name" id="f-name" name="name" required type="text">'
        '<label for="f-phone">טלפון</label><input autocomplete="tel" id="f-phone" name="phone" required type="tel">'
        '<label for="f-note">נושא, במשפט אחד</label><input id="f-note" name="note" type="text">'
        '<label class="c"><input id="consent" required type="checkbox"><span>קראתי ואני מאשר/ת את <a href="/terms" rel="noopener" target="_blank">תנאי השימוש</a> ואת <a href="/privacy" rel="noopener" target="_blank">מדיניות הפרטיות</a>, ומסכים/ה שאחזור אליי.</span></label>'
        '<label class="c"><input id="minor" type="checkbox"><span>הפנייה היא עבור קטין/ה (מתחת ל-18). אני ההורה או האפוטרופוס, ואני מסכים/ה לליווי.</span></label>'
        '<p id="leadMsg" role="status"></p><button class="btn" type="submit">שליחה</button></form>')
FORMJS = """<script>
(function(){var f=document.getElementById('leadForm');
f.addEventListener('submit',function(e){e.preventDefault();var m=document.getElementById('leadMsg'),n=f.name.value.trim(),p=f.phone.value.trim();
if(!n||!p){m.textContent='נא למלא שם וטלפון.';return}
if(!document.getElementById('consent').checked){m.textContent='כדי לשלוח צריך לאשר את תנאי השימוש ומדיניות הפרטיות.';return}
var mi=document.getElementById('minor').checked?'\\nהפנייה עבור קטין/ה, ההורה מסכים/ה.':'';
var t='שלום קטי, אשמח לשיחת היכרות.\\nשם: '+n+'\\nטלפון: '+p+(f.note.value.trim()?'\\nנושא: '+f.note.value.trim():'')+mi;
m.textContent='פותח את וואטסאפ עם ההודעה. אפשר לערוך לפני שליחה.';
window.open('https://wa.me/972543032349?text='+encodeURIComponent(t),'_blank','noopener');});})();
</script>"""


def contact():
    m = hero("שיחת היכרות של 20 דקות. בלי התחייבות ובלי מכירה",
             "בשיחה מבינים מה קורה, מה כבר ניסית ומה הצעד הבא. גם אם התשובה היא שזה לא בשבילך, אגיד את זה ישר.",
             ("kety-personal-candid", KETY), href=WA)
    m = m.replace(f'<p class="under">{UNDER}</p>', "")  # תת-הכותרת כבר אומרת את זה
    m += sec(T("contact", 6), OL([T("contact", 7, "0"), T("contact", 8), T("contact", 9, "0-1")]))
    m += sec(T("contact", 4), FORM + paras(PRICE) + paras(T("contact", 5)))
    m += end(button=False)
    return m


# ---------------------------------------------------------------- זום
def online():
    m = hero("אותו תהליך, מהבית שלך", "מפגשי אימון רגשי בשיטת NLP בזום לכל הארץ, עם כלי והקלטה בקולי בין המפגשים.")
    m += sec(T("online", 5), P("online", 1, 2, 6))
    m += sec(T("online", 15), P("online", 16, 17))
    m += sec(T("online", 9), UL("online", 10, 11, 12, 13))
    m += sec("מה כלול", P("online", 7, (8, "0-1")))
    m += end(L("programs", "contact"))
    return m


# ---------------------------------------------------------------- קריות
def krayot():
    m = hero("ליווי רגשי NLP בקריות ובחיפה",
             "מפגשים במרכז דיאלוג בקריית מוצקין ובמרכז תכלת בקריית חיים, ובזום לכל הארץ. למבוגרים, לצעירים ולנוער מגיל 11.")
    m += sec(T("contact", 26), cols([("מרכז דיאלוג", "קק״ל 5, קריית מוצקין.", None), ("מרכז תכלת", "קריית חיים.", None)]))
    m += sec("למי זה מתאים", P("krayot", 14, (3, "0-1")))
    m += sec(T("krayot", 6), P("krayot", (8, "0-1"), (9, "0-1")) + '<ul class="list">' + "".join(f"<li>{esc(T('krayot', i))}</li>" for i in (21, 22, 23, 24)) + "</ul>")
    m += end(L("programs", "contact"), aud=False)
    return m


# ---------------------------------------------------------------- תנאים
def terms():
    m = hero("תנאי שימוש ופרטיות", "הפרטים שתשאירו ישמשו רק ליצירת קשר חוזר. שיחת ההיכרות ללא עלות ובלי התחייבות.", button=False)
    m += sec(T("terms", 2), P("terms", 3))
    m += sec(T("terms", 4), P("terms", 5, 6) + "<p>תנאי התהליך, התשלום והביטול יימסרו בכתב לפני תחילת הליווי. הליווי מיועד לגיל 11 ומעלה, וקטינים מלווים בשיתוף ההורים.</p>")
    old = T("terms", 8).replace("13+", "11+")
    m += sec(T("terms", 7), paras(old) + P("terms", 9))
    m += sec(T("terms", 10), P("terms", 11) + links(("/privacy", "מדיניות הפרטיות")))
    m += end(L("contact"), aud=False)
    return m


PAGES = {
    "index.html": (home, "קטי שגב CureMindset | אימון רגשי NLP לביטחון עצמי בקריית מוצקין ובזום", "אימון רגשי בשיטת NLP עם קטי שגב, מייסדת CureMindset. ביטחון עצמי תחילה, תהליך אישי וכלי בקולה בין המפגשים. מגיל 11, בקריית מוצקין, קריית חיים ובזום."),
    "about.html": (about, "אודות קטי שגב | מייסדת CureMindset, אימון רגשי NLP", "הסיפור, ההכשרות והדרך של קטי שגב, מייסדת CureMindset. NLP Master ממכללת מטרות והכשרת Tony Robbins. מפגשים בקריית מוצקין, קריית חיים ובזום."),
    "method.html": (method, "שיטת CureMindset | ארבעה שלבי CURE לאימון רגשי NLP — קטי שגב", "איך עובדת שיטת CureMindset של קטי שגב: Clarity, Unblock, Rewire, Empower. מפגש אישי, כלי אחד והקלטה בקולה בין המפגשים."),
    "programs.html": (programs, "תוכניות CureMindset | אימון רגשי NLP לפי נושא — קטי שגב", "חמש תוכניות ואחד־עשר נושאי תהליך בשיטת CureMindset: חרדה, ביטחון עצמי, פחדים, דחיינות ועוד. מתחילים בשיחת היכרות של 20 דקות."),
    "adults.html": (adults, "ליווי למבוגרים וצעירים | CureMindset, קטי שגב", "אימון רגשי NLP לצעירים ולמבוגרים שמצליחים מבחוץ ורועש להם מבפנים. תהליך אישי וכלי בקולה של קטי בין המפגשים, בקריית מוצקין ובזום."),
    "cure-teens.html": (teens, "ליווי לנוער מגיל 11 ולהורים | CureMindset, קטי שגב", "אימון רגשי NLP לנוער עם חרדה, הסתגרות, ביקורת עצמית וקושי בבית הספר. ההורים שותפים, שיחת היכרות ראשונה איתם. קריית מוצקין, קריית חיים וזום."),
    "programs/anxiety.html": (anxiety, "חרדה ורוגע | תוכנית CureMindset, קטי שגב", "אימון רגשי NLP לחרדה בקריית מוצקין, קריית חיים ובזום. תהליך אישי, כלי רוגע והקלטה בקולה של קטי בין המפגשים. מגיל 11."),
    "programs/self-confidence.html": (confidence, "ביטחון עצמי ודימוי עצמי | CureMindset, קטי שגב", "אימון רגשי NLP לביטחון עצמי בקריית מוצקין ובזום, עם קטי שגב. תהליך אישי וכלי תרגול בקולה בין המפגשים."),
    "programs/fears.html": (fears, "פחדים | תוכנית CureMindset, קטי שגב", "אימון רגשי NLP לפחדים בקריית מוצקין, קריית חיים ובזום. צעדים הדרגתיים בליווי אישי, מגיל 11."),
    "procrastination.html": (procrastination, "דחיינות | CureMindset, קטי שגב", "אימון רגשי NLP לדחיינות בקריית מוצקין ובזום. להבין את המנגנון, לבנות ביטחון ולחזור לתנועה בצעד קטן."),
    "app-today.html": (today, "כלים בקולי בין המפגשים | CureMindset, קטי שגב", "הקלטות תרגול בקולה האמיתי של קטי שגב לרגעי מתח, מחשבות בלופ ובוקר רגוע, כחלק מליווי אישי בשיטת CureMindset."),
    "faq.html": (faq, "שאלות נפוצות על אימון רגשי NLP | קטי שגב CureMindset", "תשובות על שיטת CureMindset, גיל 11 ומעלה, מפגשים בקריית מוצקין, קריית חיים ובזום, מחיר וגבולות מקצועיים."),
    "contact.html": (contact, "יצירת קשר | קטי שגב CureMindset", "קביעת שיחת היכרות של 20 דקות עם קטי שגב, CureMindset. מפגשים בקריית מוצקין, קריית חיים ובזום לכל הארץ."),
    "online.html": (online, "ליווי רגשי NLP בזום | קטי שגב CureMindset", "מפגשי CureMindset בזום עם קטי שגב, לצעירים, למבוגרים ולנוער מגיל 11, מכל מקום בארץ."),
    KRAYOT: (krayot, "ליווי רגשי NLP בקריות ובחיפה | קטי שגב CureMindset", "מפגשי אימון רגשי NLP עם קטי שגב במרכז דיאלוג קריית מוצקין ובמרכז תכלת קריית חיים, ובזום. מגיל 11."),
    "terms.html": (terms, "תנאי שימוש ופרטיות | CureMindset, קטי שגב", "פרטיות, תנאי שיחת היכרות, גיל 11 ומעלה וגבולות כלי הקול באתר CureMindset של קטי שגב."),
}
# דפים שלא בקובץ 'לגעת כמעט': רק כותרת, כפתור ו-SEO
FIRST = ("עזרה ראשונה לחרדה | CureMindset, קטי שגב", "תרגול קצר וברור לרגע של חרדה, עם גבולות בטיחות ומספרי חירום. מאת קטי שגב, CureMindset.")
ARTS = ("מאמרים | CureMindset, קטי שגב", "מאמרים של קטי שגב על ביטחון עצמי, חרדה, מחשבות בלופ והשוואה, עם כלים מעשיים משיטת CureMindset.")

FIX = [("לא בעיית מידע", "לא חוסר מידע"), ("שיעור בעייתי", "שיעור מטעה"), ("בבעיית נגישות", "בקושי בנגישות"),
       ("לקרוא עוד על הנושא", "מאמרים בנושא"), ("לקרוא עוד", "לקריאה")]

STICKY = """<script>(function(){var b=document.querySelector('.sticky-cta');if(!b||!window.IntersectionObserver)return;
var seen=new Set(),io=new IntersectionObserver(function(es){es.forEach(function(e){e.isIntersecting?seen.add(e.target):seen.delete(e.target)});b.classList.toggle('on',!seen.size)});
document.querySelectorAll('.cta,.lead-form').forEach(function(x){io.observe(x)});})();</script>"""


def set_seo(s, title, desc):
    s.title.string = title
    for m in s.find_all("meta"):
        key = m.get("name") or m.get("property") or ""
        if key in ("description", "og:description", "twitter:description"):
            m["content"] = desc
        elif key in ("og:title", "twitter:title"):
            m["content"] = title


def set_ld(s, rel):
    main = s.find("main")
    qs = [(d.summary.get_text(" ", strip=True), " ".join(p.get_text(" ", strip=True) for p in d.find_all("p"))) for d in main.select(".faq details")]
    h1 = main.find("h1").get_text(" ", strip=True)
    for sc in s.find_all("script", type="application/ld+json"):
        data = json.loads(sc.get_text())
        kind = data.get("@type")
        if kind == "FAQPage":
            sc.decompose()
            continue
        if kind == "BreadcrumbList":
            data["itemListElement"][-1]["name"] = h1 if rel != "index.html" else data["itemListElement"][-1]["name"]
            sc.string = json.dumps(data, ensure_ascii=False)
    if rel == "faq.html":
        data = {"@context": "https://schema.org", "@type": "FAQPage",
                "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qs]}
        tag = s.new_tag("script", type="application/ld+json")
        tag.string = json.dumps(data, ensure_ascii=False)
        s.head.append(tag)


def chrome(s, rel, sticky):
    """לכל הדפים: כפתור אחד בנוסח אחד, בלי 'לקרוא עוד', כפתור דביק בנייד."""
    for a in s.select(".tplhdr .btn.book"):
        a.decompose()
    for a in s.select("main a.more, main .pc-more"):
        a.decompose()
    for a in s.find_all("a"):
        if a.get_text(strip=True) == "טיפול רגשי בקריות":
            a.string = "ליווי רגשי NLP בקריות"
    main = s.find("main")
    for t in main.find_all(string=True):  # מילים שקטי אסרה, ו'לקרוא עוד' (אסור לפי המדריך)
        new = str(t)
        for a, b in FIX:
            new = new.replace(a, b)
        if new != str(t):
            t.replace_with(new)
    if not main.select_one(".cta") and rel not in ("terms.html", "first-aid.html"):
        h1 = main.find("h1")
        if h1:
            box = h1.parent
            box.append(BeautifulSoup(cta(under=False), "html.parser"))
    if sticky:
        s.body.append(BeautifulSoup(f'<a class="sticky-cta" href="{WA if rel == "contact.html" else CAL}" target="_blank" rel="noopener">{CTA}</a>{STICKY}', "html.parser"))


def stripe(main):
    for i, sc in enumerate(main.select("section.ftco-section:not(.end-sec):not(.quote-sec)")):
        cls = [c for c in sc.get("class", []) if c != "bg-light"]
        sc["class"] = cls + (["bg-light"] if i % 2 else [])


def run(root):
    global ROOT
    ROOT = root
    _cache.clear()
    n = 0
    for pat in ("*.html", "programs/*.html", "articles/*.html", "*/index.html"):
        for path in sorted(glob.glob(os.path.join(root, pat))):
            rel = os.path.relpath(path, root)
            if rel.startswith(("tpl/", "dental/", "team/", "content/")):
                continue
            src = open(path, encoding="utf-8").read()
            s = BeautifulSoup(src, "html.parser")
            if not s.body or "tpl" not in s.body.get("class", []) or (s.body.get("data-p2912") and rel not in PAGES):
                continue
            for x in s.select(".sticky-cta"):
                x.decompose()
            for x in s.body.find_all("script", recursive=False):
                if "sticky-cta" in x.get_text() or ("leadForm" in x.get_text() and rel in PAGES):
                    x.decompose()
            main = s.find("main")
            sticky = rel != "first-aid.html"
            if rel in PAGES:
                fn, title, desc = PAGES[rel]
                main.clear()
                main.append(BeautifulSoup(fn(), "html.parser"))
                stripe(main)
                set_seo(s, title, desc)
                set_ld(s, rel)
                col = s.select_one("footer .col-md-4:nth-of-type(3)")
                if col:
                    col.decompose()  # שורת הגבול מופיעה פעם אחת, בסוף הדף
                if rel == "contact.html":
                    for x in s.find_all("script"):
                        if "leadForm" in x.get_text():
                            x.decompose()
                    s.body.append(BeautifulSoup(FORMJS, "html.parser"))
            elif rel == "first-aid.html":
                banner = main.select_one(".page-banner")
                banner.find("h1").string = "רגע אחד. נשימה אחת. צעד אחד"
                for p in banner.find_all("p"):
                    p.decompose()
                banner.find("h1").insert_after(BeautifulSoup('<p class="lead">תרגול קצר לרגע שבו החרדה עולה. זהו כלי תרגול עצמי, לא תחליף לטיפול ולא שירות חירום. בקושי או בסיכון: ער״ן 1201. בחירום רפואי: מד״א 101.</p>', "html.parser"))
                main.append(BeautifulSoup(end(L("anx", "contact"), aud=False), "html.parser"))
                set_seo(s, *FIRST)
                set_ld(s, rel)
            elif rel == "articles.html":
                banner = main.select_one(".page-banner")
                banner.find("h1").string = "מאמרים שמסדרים את הראש"
                for p in banner.find_all("p"):
                    p.decompose()
                banner.find("h1").insert_after(BeautifulSoup('<p class="lead">ביטחון עצמי, חרדה, מחשבות בלופ, השוואה, קושי להחליט ונוער והורים. כל מאמר מסתיים בכלי קטן ובצעד הבא.</p>' + cta(under=True), "html.parser"))
                flag = [(T("articles", i), T("articles", i + 1, "0"), u) for i, u in
                        ((15, "/articles/self-confidence-inner-critic"), (30, "/articles/teen-closed-door"), (12, "/articles/anxiety-body-and-mind"))]
                banner.insert_after(BeautifulSoup(sec("שלושה להתחיל מהם", cols(flag), True), "html.parser"))
                main.append(BeautifulSoup(end(aud=False), "html.parser"))
                set_seo(s, *ARTS)
                stripe(main)
            s.body["data-p2912"] = "1"
            chrome(s, rel, sticky)
            open(path, "w", encoding="utf-8").write(str(s))
            n += 1
    print("דפים לפי המדריך:", n)
