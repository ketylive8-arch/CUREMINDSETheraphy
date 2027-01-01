#!/usr/bin/env python3
# בונה את אתר CureMindset (דפים סטטיים) מהתוכן שבקובץ זה. להרצה: python3 scripts/build-site.py
# התוכן נגזר מחבילת התוכן של קטי ומהמסמך "CureMindset_Content_Sections_1_and_2".
import glob
import re, json, os, html, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://www.ketysegev.com"
CAL = "https://calendly.com/ketysegev/meet-with-me"
WA = "https://wa.me/972543032349"
CSSV = "20261227a"

DISCLAIMER = ('התכנים באתר הם אימון ותמיכה רגשית בשיטת NLP ו-CureMindset. הם אינם טיפול פסיכולוגי או פסיכיאטרי, '
              'אבחון או תחליף לייעוץ רפואי. הליווי משלים טיפול מקצועי ואינו מחליף אותו, ומי שמטופל כבר מוזמן לעדכן את המטפל/ת. '
              ' '
              'ליווי של קטינים נעשה בהסכמת הורה או אפוטרופוס.')

NAV = [("/", "בית"), ("/who", "למי המרכז מתאים"), ("/parents", "מידע להורים"), ("/method", "CureMindset"), ("/today", "הכלים הדיגיטליים"), ("/about", "אודות"), ("/articles", "מאמרים"), ("/contact", "יצירת קשר")]
APP_PATHS = {"/practice", "/progress", "/today", "/first-aid"}


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import articles_data as AD
import programs_data as PD
import package_import as PI
NOINDEX = set()
CRUMB_NAME = {}
PAGES = []
TODAY = "2027-01-01"

def esc(s):
    return html.escape(s, quote=True)


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + '</script>'


def head(title, desc, path, extra=""):
    url = SITE + path
    crumbs = [{"@type": "ListItem", "position": 1, "name": "בית", "item": SITE + "/"}]
    if path.startswith("/programs/"):
        crumbs.append({"@type": "ListItem", "position": 2, "name": "תוכניות", "item": SITE + "/programs"})
        crumbs.append({"@type": "ListItem", "position": 3, "name": CRUMB_NAME.get(path, title.split("|")[0].strip()), "item": url})
    elif path != "/":
        crumbs.append({"@type": "ListItem", "position": 2, "name": title.split("|")[0].strip(), "item": url})
    robots = "noindex, nofollow" if path in NOINDEX else "index, follow, max-image-preview:large"
    return f'''<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{robots}">
<meta name="theme-color" content="#C29A4B">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="CureMindset · קטי שגב">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/images/kety-920.jpg">
<meta property="og:locale" content="he_IL">
<link rel="icon" href="/images/logo.png" type="image/png">
<link rel="preload" href="/fonts/heebo-hebrew-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/site.css?v={CSSV}">
{ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": crumbs})}
{extra}
</head>'''


CUR = {"p": "/"}

def header(path):
    CUR["p"] = path
    cur = ' aria-current="page"'
    links = "".join('<a href="%s"%s>%s</a>' % (h, cur if h == path else "", tt) for h, tt in NAV)
    cls = (' class="app pkg"' if path in ("/today", "/first-aid") else ' class="app"') if path in APP_PATHS else ""
    return f'''<body{cls}>
<a class="skip" href="#main">דלגו לתוכן</a>
<header class="hdr"><div class="wrap">
<a class="brand" href="/" aria-label="קטי שגב, לדף הבית">קטי שגב</a>
<nav class="nav" id="nav" aria-label="ניווט ראשי">{links}</nav>
<a class="btn" href="{CAL}" target="_blank" rel="noopener">שיחת היכרות</a>
<button class="menu-btn" type="button" aria-label="תפריט" aria-expanded="false" aria-controls="nav"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>
</div></header>
<main id="main">'''


SOCIAL = [
    ("יוטיוב", "https://www.youtube.com/@ketynlplive", '<path d="M21.6 7.2a2.5 2.5 0 00-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.5 2.5 0 002.4 7.2C2 8.8 2 12 2 12s0 3.2.4 4.8a2.5 2.5 0 001.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4a2.5 2.5 0 001.8-1.8c.4-1.6.4-4.8.4-4.8s0-3.2-.4-4.8zM10 15V9l5.2 3z"/>'),
    ("אינסטגרם", "https://instagram.com/kety_nlp", '<path d="M7.5 2h9A5.5 5.5 0 0122 7.5v9a5.5 5.5 0 01-5.5 5.5h-9A5.5 5.5 0 012 16.5v-9A5.5 5.5 0 017.5 2zm0 2A3.5 3.5 0 004 7.5v9A3.5 3.5 0 007.5 20h9a3.5 3.5 0 003.5-3.5v-9A3.5 3.5 0 0016.5 4zM12 7a5 5 0 110 10 5 5 0 010-10zm0 2a3 3 0 100 6 3 3 0 000-6zm5.3-3.2a1.2 1.2 0 110 2.4 1.2 1.2 0 010-2.4z"/>'),
    ("פייסבוק", "https://www.facebook.com/Ketyse", '<path d="M13.5 22v-8.2h2.8l.5-3.4h-3.3V8.2c0-1 .3-1.7 1.7-1.7h1.7V3.5c-.3 0-1.3-.1-2.5-.1-2.5 0-4.2 1.5-4.2 4.3v2.7H7.2v3.4H10V22z"/>'),
    ("ספוטיפיי", "https://open.spotify.com/episode/3XMpL3GBhi9YQ2FVIZNXd3", '<path d="M12 2a10 10 0 100 20 10 10 0 000-20zm4.6 14.4a.75.75 0 01-1 .3c-2.8-1.7-6.300-2.100-10.400-1.100a.75.75 0 11-.3-1.500c4.500-1 8.400-.6 11.500 1.300.4.2.5.7.2 1zm1.300-3a.94.94 0 01-1.300.3c-3.200-2-8.100-2.500-11.900-1.400a.94.94 0 11-.5-1.800c4.300-1.300 9.700-.7 13.400 1.600.4.2.5.8.3 1.300zm.1-3.100c-3.800-2.300-10.200-2.500-13.900-1.400a1.130 1.130 0 11-.7-2.100c4.200-1.300 11.200-1 15.600 1.600a1.130 1.130 0 01-1 2z"/>'),
]


def social_html():
    return '<ul class="social" aria-label="הרשתות של קטי שגב">' + "".join(
        f'<li><a href="{u}" target="_blank" rel="noopener" aria-label="{n}"><svg viewBox="0 0 24 24" aria-hidden="true">{p}</svg></a></li>' for n, u, p in SOCIAL) + "</ul>"


def tabbar():
    if CUR["p"] not in APP_PATHS:
        return ""
    t = [("/practice", "היום", "M12 3v18M3 12h18"), ("#bot", "קיורטי", "M4 5h16v11H9l-5 4z"), ("/articles", "ספרייה", "M5 4h10a3 3 0 013 3v13H8a3 3 0 01-3-3z"), ("/practice#emergency", "הרגע שלי", "M12 21s-8-5-8-11a5 5 0 018-3 5 5 0 018 3c0 6-8 11-8 11z")]
    items = "".join(f'<a href="{h}"{" data-bot=1" if h == "#bot" else ""}><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{d}"/></svg><span>{n}</span></a>' for h, n, d in t)
    return f'<nav class="tabbar" aria-label="ניווט בליווי הדיגיטלי">{items}</nav><script>document.querySelector("[data-bot]").addEventListener("click",function(e){{e.preventDefault();var b=document.getElementById("cmFloatBtn");if(b)b.click();}});</script>'


def footer():
    return f'''</main>
<footer class="ftr"><div class="wrap">
<div class="cols">
<div><h2>CureMindset · קטי שגב</h2><p>מטפלת רגשית ומאמנת מנטלית (NLP). שיטה שנבנתה מניסיון אישי.</p>
<p><a style="display:inline;padding:0" href="tel:0543032349">054-3032349</a> · <a style="display:inline;padding:0" href="{WA}" target="_blank" rel="noopener">וואטסאפ</a></p><h2 style="margin-top:14px">ברשת</h2>{social_html()}</div>
<div><h2>איפה פוגשים</h2><p>מקבלת בקריות ובזום, לכל הארץ.</p><a class="zoomBtn" href="{CAL}" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7a2 2 0 012-2h9a2 2 0 012 2v10a2 2 0 01-2 2H5a2 2 0 01-2-2zm14 3l4-2.5v9L17 14z"/></svg>פגישת זום חינם</a><p class="zoomNote">ייעוץ ראשוני בזום, בלי התחייבות. בוחרים מועד ביומן.</p></div>
<div><h2>מידע</h2><a href="/faq">שאלות נפוצות</a><a href="/contact">יצירת קשר</a><a href="/privacy">מדיניות פרטיות</a><a href="/terms">תנאי שימוש</a><a href="/accessibility">נגישות</a><a href="/responsibility">הבהרת אחריות</a></div>
</div>
<p class="legal">© 2026 CureMindset · קטי שגב.</p>
</div></footer>
<script>
(function(){{var b=document.querySelector('.menu-btn'),n=document.getElementById('nav');
if(b&&n)b.addEventListener('click',function(){{var o=n.classList.toggle('open');b.setAttribute('aria-expanded',o?'true':'false');}});}})();
</script>
<script src="/curebot-float.js" defer></script>
<script src="/accessibility-widget.js" defer></script>
<script src="/booking-float.js" defer></script>
{tabbar()}
</body>
</html>
'''


def btns(primary="לקביעת שיחת היכרות", extra=None):
    # קריאה אחת לפעולה: קביעת שיחת היכרות ביומן (Calendly). אין כפתור שני לכיוון אחר.
    return f'<div class="btns"><a class="btn" href="{CAL}" target="_blank" rel="noopener">{primary}</a></div>'


def hero(h1, lead, photo=None, alt="", extra_btns=None, paras=()):
    ps = "".join(f"<p>{p}</p>" for p in paras)
    fig = f'<figure><img src="{photo}" alt="{esc(alt)}" width="640" height="800" fetchpriority="high"></figure>' if photo else ""
    cls = "hero photo" if photo else "hero"
    return f'''<section class="{cls}"><div class="wrap hero-in"><div><h1>{h1}</h1><p class="lead">{lead}</p>{ps}{extra_btns or btns()}</div>{fig}</div></section>'''


def sec(h2, body):
    return f'<section class="sec"><div class="wrap"><h2>{h2}</h2><div class="txt">{body}</div></div></section>'


def ul(items):
    return '<ul class="list">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def quote(t):
    return f'<div class="wrap"><p class="quote">{t}</p></div>'


def cta(h2="שיחת היכרות, בלי התחייבות", p="20 דקות, בטלפון או בזום. מבינים מה קורה ומה נכון לעשות עכשיו."):
    return f'<section class="band"><div class="wrap"><h2>{h2}</h2><p>{p}</p>{btns()}</div></section>'


def note(extra=""):
    return f'<div class="wrap"><p class="note">{DISCLAIMER}{extra}</p></div>'


def related(items):
    return '<div class="wrap related">עוד באתר: ' + "".join(f'<a href="{h}">{t}</a>' for h, t in items) + "</div>"


ORG = {"@context": "https://schema.org", "@type": "Organization", "name": "CureMindset · קטי שגב", "url": SITE,
       "logo": SITE + "/images/logo.png", "telephone": "+972-54-3032349", "areaServed": "IL",
       "founder": {"@type": "Person", "name": "קטי שגב"}, "sameAs": ["https://www.youtube.com/@ketynlplive", "https://instagram.com/kety_nlp", "https://www.facebook.com/Ketyse", "https://open.spotify.com/episode/3XMpL3GBhi9YQ2FVIZNXd3"],
       "knowsAbout": ["חרדה", "חוסן רגשי", "ביטחון עצמי", "NLP", "אימון רגשי", "ליווי נוער"],
       "address": [{"@type": "PostalAddress", "addressLocality": "קריית מוצקין", "addressCountry": "IL"}, {"@type": "PostalAddress", "addressLocality": "קריית חיים", "addressCountry": "IL"}]}
PERSON = {"@context": "https://schema.org", "@type": "Person", "name": "קטי שגב", "jobTitle": "מטפלת רגשית ומאמנת מנטלית (NLP)",
          "url": SITE + "/about", "worksFor": {"@type": "Organization", "name": "CureMindset", "url": SITE}, "sameAs": ["https://www.youtube.com/@ketynlplive"]}
SERVICE_NAMES = {"/teens": "ליווי רגשי ואימון מנטלי לנוער מגיל 11", "/young-adults": "ליווי רגשי לצעירים 18-25",
                 "/adults": "ליווי רגשי ואימון מנטלי למבוגרים", "/anxiety": "ליווי לעומס וחרדה בשיטת CureMindset"}


def gift_section():
    return '''<section class="sec"><div class="wrap"><h2>מתנה חינם: הפודקאסט Mindset TRAINBRAIN</h2><p>שיחות על המוח, על דפוסים ועל מה שבאמת עוזר, בגובה העיניים. בלי הרשמה ובלי תשלום.</p>
<div class="video-embed"><iframe src="https://www.youtube.com/embed/videoseries?list=UURNxka7LYKNPFqko72-8U1Q" title="הפודקאסט Mindset TRAINBRAIN, קטי שגב" allow="encrypted-media; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen loading="lazy"></iframe></div>
<p><a href="https://www.youtube.com/@ketynlplive/videos" target="_blank" rel="noopener">לכל הפרקים בערוץ היוטיוב ←</a></p>
<p>ועוד מתנה: <a href="/first-aid">עזרה ראשונה לחרדה</a>, תרגול מוקלט של שבע דקות.</p></div></section>'''


def readmore(path):
    slugs = AD.READMORE.get(path)
    if not slugs:
        return ""
    rows = "".join(f'<li><a href="/articles/{s}"><b>{esc(AD.BY[s]["h1"])}</b></a><span>{esc(AD.BY[s]["short"])}</span><a class="more" href="/articles/{s}">לקרוא עוד</a></li>' for s in slugs)
    return f'<section class="sec"><div class="wrap"><h2>לקרוא עוד על הנושא</h2><ul class="reads">{rows}</ul><p><a href="/articles">לכל המאמרים</a></p></div></section>'


def page(path, file, title, desc, body, extra_ld=""):
    if path not in NOINDEX:
        PAGES[:] = [x for x in PAGES if x[0] != path]
        PAGES.append((path, file))
    if path == "/":
        extra_ld += ld(ORG)
    if path == "/about":
        extra_ld += ld(PERSON)
    if path in SERVICE_NAMES:
        extra_ld += ld({"@context": "https://schema.org", "@type": "Service", "name": SERVICE_NAMES[path], "provider": {"@type": "ProfessionalService", "name": "קטי שגב · CureMindset", "url": SITE + "/", "telephone": "+972-54-3032349",
                                     "address": {"@type": "PostalAddress", "streetAddress": "מרכז דיאלוג, קק\"ל 5", "addressLocality": "קריית מוצקין", "addressCountry": "IL"}},
                        "areaServed": [{"@type": "City", "name": c} for c in ("קריית מוצקין", "קריית ביאליק", "קריית ים", "קריית אתא", "קריית חיים", "חיפה")] + [{"@type": "Country", "name": "ישראל"}],
                        "serviceType": "ליווי רגשי ואימון מנטלי", "url": SITE + path})
    if path == "/first-aid":
        extra_ld += ld({"@context": "https://schema.org", "@type": "WebPage", "name": "עזרה ראשונה לחרדה: תרגול הרגעה", "url": SITE + path, "inLanguage": "he",
                        "isPartOf": {"@type": "WebSite", "name": "CureMindset · קטי שגב", "url": SITE + "/"},
                        "author": {"@type": "Person", "name": "קטי שגב", "url": SITE + "/about"},
                        "about": "תרגול הרגעה עצמי לחרדה: נשימת קופסה, נשימת 4-7-8 ותרגול מוקלט של שבע דקות"})
    rm = (gift_section() if path == "/anxiety" else "") + readmore(path)
    if rm:
        body = body.replace('<section class="band">', rm + '<section class="band">', 1) if '<section class="band">' in body else body + rm
    out = head(title, desc, path, extra_ld) + header(path) + body + footer()
    with open(os.path.join(ROOT, file), "w", encoding="utf-8") as f:
        f.write(out)


FAQ = [
    ("מה זה CureMindset?", "שיטה שפיתחה קטי שגב, מטפלת רגשית ומאמנת NLP, לעבודה על שורש הדפוסים הרגשיים: חרדה, עומס, דימוי עצמי וחסמים. העבודה נעשית עם התת-מודע, כלים של NLP ותרגול מעשי, בארבעה שלבים: בהירות, שחרור, חיווט מחדש והעצמה."),
    ("למי זה מתאים?", "לנוער 12 עד 17, לצעירים 18 עד 25 ולמבוגרים. בקצרה: לכל מי שהקושי מוכר לו והפתרון עוד לא נמצא."),
    ("זה מחליף טיפול פסיכולוגי או טיפול תרופתי?", "לא. התהליך אינו מחליף אבחון, טיפול נפשי או טיפול תרופתי, ואינו ייעוץ רפואי. במקרים שדורשים טיפול נפשי אפנה לגורם מתאים או אעבוד בשיתוף איתו."),
    ("מה ההבדל בין זה לבין CBT או שיחה?", "CBT עובד במידה רבה על דפוסי חשיבה והתנהגות, וזה כלי מצוין. CureMindset עובדת על השכבה שמתחת: איפה הדפוס נרשם ואיך משנים את התגובה האוטומטית של הגוף והמחשבה. בפועל, רבים משלבים."),
    ("כמה מפגשים צריך?", "קבוצת נוער או צעירים: שלושה מפגשים. ליווי אישי ממוקד: 6 עד 10 מפגשים, לפי הצורך. תהליך מעמיק יותר נקבע בשיחה כנה על מה מתאים."),
    ("מה קורה במפגש הראשון?", "מכירים. מה מביא אתכם, מה כבר ניסיתם ומה המטרה. יוצאים עם הבנה ברורה של המסלול, בלי התחייבות להמשיך."),
    ("אפשר בזום?", "כן. ליווי אישי וקבוצות מתקיימים גם בזום, לכל הארץ."),
    ("הורים יכולים לדבר איתכם לפני שהילד או הילדה מתחילים?", "כן, וזה מומלץ. שיחת היכרות להורים, ובה אפשר להבין אם ומתי נכון לדבר עם הנער או הנערה עצמם."),
    ("כמה זמן עד שמרגישים שינוי?", "בדרך כלל כבר במפגש הראשון יוצאים עם כלי אמיתי לוויסות. שינוי שמחזיק נבנה לאורך התהליך, וכל אחד בקצב שלו."),
    ("מה אם אני לא יודע/ת מה בדיוק קורה לי?", "זו נקודת פתיחה מצוינת. מגיעים עם \"משהו לא מסתדר\" ומשם מתחילים."),
    ("מה זה הליווי הדיגיטלי?", "ליווי דיגיטלי, זמין בכל שעה, עם תרגילים קצרים, הדרכה קולית וקבצי שמע. הוא כלי תמיכה ותרגול לצד מפגשים אישיים, ולא במקומם."),
    ("איפה המפגשים מתקיימים?", "מקבלת בקריות ובזום, לכל הארץ."),
    ("איך מתחילים?", "בשיחת היכרות קצרה: טלפון 054-3032349, וואטסאפ או קביעה ביומן."),
]


def listen_row():
    ic = {n: pth for n, u, pth in SOCIAL}
    links = [("יוטיוב", SOCIAL[0][1]), ("ספוטיפיי", SOCIAL[3][1]), ("אינסטגרם", SOCIAL[1][1])]
    return '<div class="listen">' + "".join(f'<a href="{u}" target="_blank" rel="noopener"><svg viewBox="0 0 24 24" aria-hidden="true">{ic[n]}</svg>{n}</a>' for n, u in links) + "</div>"


def _cta_btn(label):
    if "||" in label:
        txt, url = label.split("||", 1)
        return f'<div class="btns"><a class="btn" href="{url}">{esc(txt.strip())}</a></div>'
    label = re.sub(r"^[\[\]\*\u200e\u200f\s]+|[\[\]\*\u200e\u200f\s]+$", "", label)
    return f'<div class="btns"><a class="btn" href="{CAL}" target="_blank" rel="noopener">{esc(label)}</a></div>'


def _old_section(file, needle):
    """מחלץ מקטע <section> קיים (טופס, נגן וכו') מקובץ שנבנה קודם."""
    try:
        h = open(os.path.join(ROOT, file), encoding="utf-8").read()
    except OSError:
        return ""
    for m in re.finditer(r'<section class="sec">.*?</section>', h, re.S):
        if needle in m.group(0):
            return m.group(0)
    return ""


# כותרות לגוגל מסוכן ה-SEO (קטי אישרה: "תתקן הכל", 17.12 ו-28.12.2026)
SEO_TITLES = {"/teens": "ליווי רגשי לבני נוער עם חרדה בקריות, חיפה ובזום | קטי שגב",
              "/adults": "הכל מסודר חוץ מהראש | אימון רגשי למבוגרים — קטי שגב",
              "/programs": "תוכניות אימון רגשי: חרדה, ביטחון עצמי ונוער | קטי שגב",
              "/procrastination": "דחיינות: למה דוחים משימות ואיך חוזרים לתנועה | קטי שגב",
              "/programs/fears": "התמודדות עם פחדים: סולם הדרגתי | קטי שגב"}
_TEENS_LINK = '<p><a href="/teens">ליווי רגשי לבני נוער ולהוריהם, בקריות, בחיפה ובזום ←</a></p>'
_RELATED = lambda *links: '<section class="sec"><div class="wrap"><h2>להמשך</h2><div class="txt">' + "".join(links) + '</div></div></section>'
FIRST_AID_LINK = '<p><a href="/first-aid">תרגול הרגעה חינמי של שבע דקות ←</a></p>'
SEO_EXTRA_ARTICLES = {
    "/articles/emotional-therapist-teens-krayot": _RELATED(_TEENS_LINK, FIRST_AID_LINK),
    "/articles/teen-exam-anxiety": _RELATED(FIRST_AID_LINK),
    "/articles/teen-social-anxiety-parent-guide": _RELATED(FIRST_AID_LINK),
    "/articles/anxiety-at-night": _RELATED(FIRST_AID_LINK),
    "/articles/teen-closed-door": _RELATED(FIRST_AID_LINK),
}
SEO_EXTRA_END = {
    "/teens": '<section class="sec"><div class="wrap"><h2>להורים</h2><div class="txt"><p>אם אתם רואים אצל בן או בת הנוער חרדה, הסתגרות או מתח לפני בחינות, אפשר להתחיל בשיחת היכרות איתי. אני מלווה בקריית מוצקין ובקריית חיים, ובזום לכל הארץ.</p>' + FIRST_AID_LINK + '</div></div></section>',
    "/programs/anxiety": '<section class="sec"><div class="wrap"><h2>לתרגל כבר עכשיו</h2><div class="txt">' + FIRST_AID_LINK + '</div></div></section>',
    "/first-aid": '<section class="sec"><div class="wrap"><h2>שתי נשימות שאפשר לתרגל לבד</h2><div class="txt"><p><strong>נשימת קופסה:</strong> שואפים דרך האף בספירה של 4, עוצרים 4, נושפים 4 ועוצרים שוב 4. חוזרים על זה כמה סבבים.</p><p><strong>נשימת 4-7-8:</strong> שואפים בספירה של 4, עוצרים 7 ונושפים לאט בספירה של 8. אם העצירה לא נוחה, מקצרים אותה.</p><p>אלה כלים לתרגול עצמי. הם לא טיפול ולא מחליפים פנייה לעזרה כשצריך.</p></div></div></section>',
}

PKG_PAGES = [
    # (קובץ, נתיב, קובץ פלט, תמונה, alt)
    ("01-דף-בית.md", "/", "index.html", "/images/kety-920.jpg", "קטי שגב, מנטורית לריפוי רגשי NLP ומפתחת שיטת CureMindset"),
    ("02-אודות.md", "/about", "about.html", "/images/kety-about.jpg", "קטי שגב, מנטורית לריפוי רגשי NLP"),
    ("03-שיטת-CureMindset.md", "/method", "method.html", "/images/brand-mind.jpg", "פנים רגועות מול איור של מוח זוהר"),
    ("04-תוכניות.md", "/programs", "programs.html", "/images/kety-about.jpg", "קטי שגב ליד לוח, בונה תהליך"),
    ("05-מבוגרים.md", "/adults", "adults.html", "/images/kety-personal-candid.jpg", "קטי שגב בשיחת ליווי אישית"),
    ("06-נוער-והורים.md", "/teens", "cure-teens.html", "/images/kety-personal-candid.jpg", "קטי שגב בשיחה עם נער או נערה"),
    ("07-חרדה.md", "/programs/anxiety", "programs/anxiety.html", None, ""),
    ("08-ביטחון-עצמי-ודימוי-עצמי.md", "/programs/self-confidence", "programs/self-confidence.html", None, ""),
    ("09-פחדים.md", "/programs/fears", "programs/fears.html", None, ""),
    ("10-דחיינות.md", "/procrastination", "procrastination.html", None, ""),
    ("11-ליווי-דיגיטלי-וכלי-קול.md", "/today", "app-today.html", None, ""),
    ("12-עזרה-ראשונה-לחרדה.md", "/first-aid", "first-aid.html", None, ""),
    ("13-מאמרים.md", "/articles", "articles.html", None, ""),
    ("15-שאלות-נפוצות.md", "/faq", "faq.html", None, ""),
    ("16-יצירת-קשר-ושיחת-היכרות.md", "/contact", "contact.html", "/images/kety-digital.jpg", "קטי שגב מקליטה תרגול קולי"),
]


def import_package():
    """מחליף את תוכן העמודים בתוכן חבילת קטי (content/package). מחזיר רשימת נתיבים חדשים לניתוב."""
    new_paths = []
    def put(path, file, seo, md, photo=None, alt="", extra_after_hero="", extra_end=""):
        h1, body, faq = PI.build_body(md, _cta_btn, photo, alt)
        if extra_after_hero:
            i = body.index("</section>") + len("</section>")
            body = body[:i] + extra_after_hero + body[i:]
        body += extra_end + note()
        title = SEO_TITLES.get(path) or PI.deage(PI.clean_words(seo["title"])) or h1
        desc = PI.clean_words(seo["meta"])
        desc = re.sub(r"מחיר\s*350\s*ש[\"״']ח\s*מ[־-]?1\.1\.2027", "מחיר", desc)
        title = re.sub(r"350\s*ש[\"״']ח", "", title)
        ex = ""
        if faq:
            ex = ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
        if path in ("/", "/about"):
            pass
        page(path, file, title, desc, body, ex)
    for fname, path, out, photo, alt in PKG_PAGES:
        text = PI.read(fname)
        seo = PI.seo_from(text)
        marker = None
        for mk in ("## תוכן מלא להדבקה באתר", "## תוכן הדף"):
            if mk in text:
                marker = mk; break
        md = PI.body_of(text, marker)
        after = end = ""
        if path == "/contact":
            after = _old_section("contact.html", 'id="leadForm"')
        if path == "/first-aid":
            after = _old_section("first-aid.html", "<audio")
        if path == "/articles":
            after = _old_section("articles.html", "filter") or _old_section("articles.html", "articles-list")
        listen = '<section class="sec"><div class="wrap"><h2>להאזין לקטי</h2><div class="txt"><p>ההקלטות והתכנים בקולי נמצאים בערוצים שלי. אפשר להאזין ולצפות בכל רגע.</p></div>' + listen_row() + '</div></section>'
        if path == "/":
            end = listen
        if path == "/today":
            end = ('<section class="sec"><div class="wrap"><h2>דוגמה להשמעה</h2><div class="txt"><p>תרגול בוקר בקולי. אפשר ללחוץ ולהאזין עכשיו.</p></div>'
                   '<audio controls preload="none" style="width:100%;max-width:520px;margin-top:8px"><source src="/audio/morning-meditation.m4a" type="audio/mp4"></audio></div></section>' + listen
                   + '<section class="sec"><div class="wrap"><h2>לתרגל עכשיו</h2><div class="txt"><p><a href="/practice">תרגול מודרך</a> · <a href="/first-aid">עזרה ראשונה לחרדה</a></p></div></div></section>')
        put(path, out, seo, md, photo, alt, after, end + SEO_EXTRA_END.get(path, ""))
    # קבצי 17: אונליין וקריות
    t17 = PI.read("17-אונליין-קריות-וחיפה-מפת-מיזוג.md")
    parts = re.split(r"^## תוכן מלא להדבקה — ", t17, flags=re.M)
    seo_on = PI.seo_from(t17[t17.index("### טבלת SEO — עמוד אונליין"):t17.index("### טבלת SEO — עמוד קריות")])
    seo_kr = PI.seo_from(t17[t17.index("### טבלת SEO — עמוד קריות"):])
    for chunk, seo, path, out in ((parts[1], seo_on, "/online", "online.html"), (parts[2], seo_kr, "/emotional-therapist-krayot", "emotional-therapist-krayot.html")):
        md = chunk[chunk.index("\n# "):]
        put(path, out, seo, md)
    # מאמר הדגל (14)
    t14 = PI.read("14-מאמר-לדוגמה-מצליח-מבחוץ-רועש-מבפנים.md")
    seo14 = PI.seo_from(t14)
    slug = (seo14["slug"] or "/articles/successful-outside-noisy-inside").strip("/ ").split("/")[-1]
    os.makedirs(os.path.join(ROOT, "articles"), exist_ok=True)
    put("/articles/" + slug, "articles/" + slug + ".html", seo14, PI.body_of(t14, "## תוכן מלא להדבקה באתר"))
    new_paths += ["/online", "/procrastination", "/articles/" + slug]
    return new_paths


def build():
    import compass
    compass.restore(ROOT)
    # ---------- בית ----------
    inside = [("הרגע שלי", "כפתור לרגעי מתח וכאב: נשימה והתבוננות בתחושה, צעד אחרי צעד."), ("תהליך להרגעת כאב", "תהליך מודרך שמלווה אותך בשיחה, בקצב שלך."),
              ("Somatic Tracking", "תרגול קצר של התבוננות בתחושה בגוף, בלי להילחם בה."), ("בדיקה מהירה", "חמש מדידות קצרות שמראות איך זה משתנה."),
              ("מדד חוסן והתקדמות", "מסך אישי שמשקף את ההצלחות והצעד הבא."), ("קיורטי", "העוזרת הדיגיטלית של CureMindset, זמינה בכל שעה.")]
    items = "".join(f"<li><h3>{t}</h3><p>{d}</p></li>" for t, d in inside)
    tools_html = f'''<section class="sec"><div class="wrap wide inside"><div><h2>הכלים בליווי הדיגיטלי</h2><p class="lead">ליווי דיגיטלי שמלווה את הליווי האישי, ולא מחליף אותו.</p><ul class="six">{items}</ul>
<p><a href="/practice">לנסות עכשיו ←</a> &nbsp; <a href="/today">עוד על הליווי הדיגיטלי ←</a></p></div>
<div class="phone" aria-label="הדגמה חיה של כלי התרגול"><iframe src="/practice?embed=1" title="הדגמה חיה של כלי התרגול המודרך" loading="lazy"></iframe></div></div></section>'''
    wa_btn = f'<a class="btn ghost" href="{WA}" target="_blank" rel="noopener">כתיבה בוואטסאפ</a>'
    body = f'''<section class="cine"><div class="cine-in"><div>
<h1>יש דרך להתחיל מחדש. <em>צעד אחד, בקצב שלך.</em></h1>
<p><b>ליווי אישי למתבגרים ולצעירים שרוצים לחזק את הביטחון, לפתח חוסן רגשי ולמצוא דרכי התמודדות שמתאימות להם.</b></p>
<p>פחד, עומס, חרדה או ביקורת עצמית יכולים לפעמים לתפוס הרבה מקום, ולהקשות לראות את הכוחות והאפשרויות שכבר קיימים. ב־CureMindset יוצרים מרחב אישי ומכבד לעצור, להבין מה עובר עליך, ולתרגל צעדים חדשים להתמודדות.</p>
<p>אני קטי שגב, מאמנת מנטלית־רגשית ומפתחת שיטת CureMindset. בעבודה משולבים מפגשים אישיים וכלים לתרגול, עם אפשרות להשתמש בכלים דיגיטליים בין המפגשים.</p>
<div class="btns"><a class="btn" href="{CAL}" target="_blank" rel="noopener">לתיאום שיחת היכרות</a><a class="btn ghost" href="/method">לקריאה על התהליך</a></div>
<small>שיחת ההיכרות נועדה להכיר, לשמוע מה מביא אותך ולבדוק התאמה, בלי התחייבות להמשיך.</small></div>
<figure><img src="/images/kety-920.jpg" alt="קטי שגב, מאמנת מנטלית־רגשית" width="640" height="800" fetchpriority="high"></figure></div></section>'''
    body += f'''<section class="cb cream"><div class="in two">
<div><h2>לא צריך לדעת בדיוק מה לומר כדי להתחיל</h2><p>אולי יש משהו שמעסיק אותך כבר זמן מה. אולי יש רגעים שבהם הפחד, העומס או המחשבות על עצמך מקשים לעשות את מה שחשוב לך. ואולי פשוט מרגיש שמשהו לא מסתדר, אבל עוד אין לך מילים להסביר מה.</p>
<p>אפשר להתחיל בדיוק משם. במפגש נברר יחד מה קורה, מה היית רוצה שיהיה אחרת, ואילו צעדים יכולים להתאים לך. לא צריך להגיע עם תשובות מוכנות, ולא צריך להחליט מראש על תהליך ארוך.</p>
<p><a class="btn" href="{CAL}" target="_blank" rel="noopener">אני רוצה לשמוע עוד</a></p></div>
<div><h2>אם הגעתם לכאן כהורים</h2><h3>כשאתם דואגים, טבעי לחפש דרך לעזור</h3><p>אולי שמתם לב שהמתבגר או המתבגרת שלכם נסגרים, נמנעים, מתוחים יותר או פחות בטוחים בעצמם. אולי ניסיתם לדבר, לעודד או למצוא פתרונות, ועדיין לא ברור מה יעזור.</p>
<p>הדאגה שלכם חשובה. אפשר להתחיל בשיחת היכרות, לספר מה אתם רואים ולשמוע איך הליווי עובד. התהליך עצמו מתמקד במתבגר או במתבגרת, בצרכים שלהם ובמטרות שהם רוצים לקדם. שיחת הפנייה אינה הדרכת הורים ואינה מחייבת להמשיך.</p>
<p><a class="btn ghost" href="/parents">לברר אם הליווי מתאים</a></p></div></div></section>'''
    body += '''<section class="cb"><div class="in"><h2>על מה אפשר לעבוד?</h2><p class="sub">לכל אחד ואחת נקודת התחלה אחרת. הליווי מותאם לאדם ולמטרות שלו.</p>
<ul class="topics"><li>חיזוק הביטחון ותחושת הערך</li><li>התמודדות עם פחדים, עומס וחרדה</li><li>פיתוח חוסן רגשי</li><li>זיהוי ביקורת עצמית ודפוסים שחוזרים על עצמם</li><li>התמודדות עם עומס רגשי או תחושת עצירה</li><li>מציאת דרכי התמודדות חדשות במצבים מאתגרים</li></ul>
<p>לא כל קושי מתאים לכל סוג של ליווי. בשיחת ההיכרות נברר מה הצורך, ואם נכון לפנות לתמיכה אחרת, נבהיר זאת.</p>
</div></section>'''
    body += '''<section class="cb dark"><div class="in"><h2>מהי CureMindset?</h2><p class="sub">דרך אישית להבין את הדפוס ולתרגל אפשרויות חדשות.</p>
<p style="max-width:60ch;font-size:1.12rem;line-height:1.85">CureMindset היא הגישה שפיתחתי מתוך הניסיון וההכשרות שלי בתחומי האימון, ה־NLP והעבודה עם תת־המודע. התהליך מתמקד בהבנת החוויה האישית, בזיהוי תגובות והרגלים, ובתרגול כלים שעשויים לסייע בהתמודדות. העבודה אינה מתבססת על פתרון אחד שמתאים לכולם. היא מתחילה בהקשבה, ומתפתחת לפי האדם, הקצב והצורך.</p>
<h3 style="margin:1.6em 0 .8em;font-size:1.5rem">ארבע תחנות בתהליך</h3>
<ul class="cure4"><li><b>1</b><h3>בהירות</h3><p>להבין מה קורה: מה מעסיק אותך, מתי זה מופיע, מה עשוי לעורר את זה ואיך זה משפיע על היום־יום.</p></li>
<li><b>2</b><h3>שחרור</h3><p>לפגוש את החוויה: נותנים מקום למה שעולה, בלי שיפוט ובלי לדרוש מעצמך להרגיש אחרת מיד.</p></li>
<li><b>3</b><h3>תרגול</h3><p>לבנות תגובות נוספות: נשימה, תשומת לב לתחושות הגוף, דמיון מודרך או תרגול אישי, לפי מה שמתאים לך.</p></li>
<li><b>4</b><h3>העצמה</h3><p>לקחת את הכלים לחיים: מתרגלים בין המפגשים ומתקדמים בצעדים שמתאימים לך. גם הצלחות קטנות הן חלק מהדרך.</p></li></ul>
<p style="margin-top:28px"><a href="/method">להכיר את השיטה ←</a></p></div></section>'''
    body += '''<section class="cb gold"><div class="tbig"><blockquote>ברגע שאתה מכיר בערך העצמי שלך, אתה מפסיק לפחד כל כך.</blockquote>
<p>אתה מבין שלא צריך להתפשר על מי שאתה, ושאף אדם אחר לא צריך לקבוע את הערך שלך. קטי שגב, את אדם מדהים. תודה שהאמנת בי ועזרת לי למצוא מחדש את עצמי. החזרת לי את האוויר.</p>
<cite>"חזרתי לחיות", לקוח אחרי כמעט שנה של ליווי</cite></div></section>'''
    body += f'''<section class="cb cream"><div class="in"><div class="inside" style="display:grid;grid-template-columns:1.2fr .8fr;gap:clamp(24px,5vw,56px);align-items:center"><div><h2>לא רק במפגש: כלים לתרגול אישי</h2><p class="sub">מרחב דיגיטלי שמלווה את הדרך.</p>
<p style="max-width:56ch;font-size:1.1rem;line-height:1.85">החזון של CureMindset הוא לשלב מפגש אנושי עם כלים דיגיטליים שיכולים לסייע בתרגול ובהמשכיות בין המפגשים: תרגולי נשימה והתבוננות בתחושות, תהליך אישי להרגעת כאב, מדדי התקדמות, קובצי שמע והעוזרת הדיגיטלית קיורטי.</p>
<p style="max-width:56ch;font-size:1.1rem;line-height:1.85">כל כלי נועד למטרה מסוימת, וההתאמה שלו תלויה באדם ובצרכים שלו. הכלים הדיגיטליים נועדו לתמוך בתהליך ואינם תחליף לאבחון, לטיפול נפשי או לייעוץ רפואי.</p>
<p><a class="btn" href="/today">לגלות את הכלים הדיגיטליים</a></p></div>
<div class="phone" aria-label="הדגמה חיה של כלי התרגול"><iframe src="/practice?embed=1" title="הדגמה חיה של כלי התרגול המודרך" loading="lazy"></iframe></div></div></div></section>'''
    body += '''<section class="cb"><div class="in about2"><img src="/images/kety-digital.jpg" alt="קטי שגב" loading="lazy" width="480" height="600"><div><h2>נעים להכיר, אני קטי שגב</h2><p style="font-size:1.12rem;line-height:1.85">אני מאמנת מנטלית־רגשית, מאסטר NLP ומפתחת שיטת CureMindset. לאורך השנים עברתי תהליכים אישיים ומקצועיים שעזרו לי להבין עד כמה אפשר לדעת בשכל מה היינו רוצים לשנות, ובכל זאת להמשיך להיתקל בתגובה מוכרת.</p>
<p style="font-size:1.12rem;line-height:1.85">מתוך הדרך שלי התפתח הרצון ללוות אנשים, ובמיוחד בני נוער וצעירים, במציאת כוחות ודרכי התמודדות נוספות. אני משלבת בעבודתי כלים מתחומי האימון, ה־NLP וההכשרות הנוספות שלי, ומתאימה את התהליך לאדם שמולי.</p>
<p style="font-size:1.12rem;line-height:1.85">אני מאמינה שכדי להתקדם, חשוב לא להתמקד רק במה שחסר או במה שלא מצליח, אלא גם לזהות את הכוחות, ההצלחות והאפשרויות שכבר קיימים.</p>
<p><a class="btn ghost" href="/about">להכיר את קטי ואת הדרך שלה</a></p></div></div></section>'''
    body += f'''<section class="cb cream"><div class="in"><h2>מה קורה כשפונים?</h2><p class="sub">מתחילים בשיחה, לא בהתחייבות.</p>
<ol class="path"><li><h3>משאירים פרטים או יוצרים קשר</h3><p>כותבים בקצרה למי נועדה הפנייה ומה תרצו לברר. אין צורך לפרט מידע רגיש בטופס.</p></li>
<li><h3>מתאמים שיחת היכרות</h3><p>בשיחה אפשר לשתף במה שמעסיק, לשמוע איך התהליך עובד ולשאול שאלות.</p></li>
<li><h3>בודקים התאמה</h3><p>בודקים יחד אם הליווי מתאים לצורך ומה עשוי להיות הצעד הנכון. אם נדרש סוג אחר של תמיכה, מדברים על כך בפתיחות.</p></li>
<li><h3>מחליטים יחד איך להמשיך</h3><p>רק אחרי שמבינים את האפשרויות, אפשר להחליט אם ומתי להתחיל.</p></li></ol>
<p style="margin-top:26px"><a class="btn" href="{CAL}" target="_blank" rel="noopener">לתיאום שיחת היכרות</a></p></div></section>'''
    hq = [("האם חייבים לדעת מה בדיוק קורה לפני שפונים?", "לא. אפשר להגיע עם תחושה כללית, שאלה או דאגה. בשיחת ההיכרות ננסה להבין יחד מה קורה ומה הייתם רוצים לברר."),
          ("האם ההורה יכול לפנות קודם?", "כן. הורה יכול ליצור קשר כדי לשתף במה שמדאיג ולשמוע על אופן העבודה. הליווי עצמו מתמקד במתבגר או במתבגרת. אופן המעורבות של ההורים נקבע בהתאם לגיל, לצורך ולהסכמות הרלוונטיות."),
          ("האם זה טיפול פסיכולוגי?", "לא. מדובר בליווי ובאימון שמשלבים כלים מתחומי האימון וה־NLP. התהליך אינו מחליף אבחון, טיפול נפשי או טיפול תרופתי ואינו ייעוץ רפואי."),
          ("האם המפגשים מתקיימים גם בזום?", "כן. אפשר להיפגש בקריות או באופן מקוון בזום, ובשיחת ההיכרות בודקים איזו אפשרות מתאימה."),
          ("כמה מפגשים צריך?", "משך התהליך תלוי בצורך, במטרות ובהתאמה האישית. בשיחת ההיכרות אפשר לקבל מידע על האפשרויות הקיימות, בלי להתחייב מראש למסלול.")]
    body += '<section class="cb"><div class="in"><h2>שאלות נפוצות</h2><div class="faq">' + "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in hq) + '</div><p><a href="/faq">לכל השאלות ←</a></p></div></section>'
    body += f'''<section class="band"><div class="wrap"><h2>לא חייבים לפתור הכול היום. אפשר להתחיל בשיחה.</h2><p>אם אתם מתבגרים או צעירים שרוצים לברר מה יכול לעזור, או הורים שמחפשים דרך לתמוך, אפשר ליצור קשר ולבדוק יחד אם הליווי מתאים.</p>
<div class="btns"><a class="btn" href="{CAL}" target="_blank" rel="noopener">לתיאום שיחת היכרות</a>{wa_btn}</div>
<p style="font-size:.95rem;margin-top:18px">התהליך אינו מחליף אבחון, טיפול נפשי או טיפול רפואי. במקרה של קושי משמעותי או סכנה מיידית, יש לפנות לגורם מקצועי מוסמך או לשירותי החירום המתאימים.</p></div></section>'''
    body += note() + related([("/programs", "תוכניות"), ("/articles", "מאמרים"), ("/contact", "צור קשר")])
    sc = ld({"@context": "https://schema.org", "@type": "ProfessionalService", "name": "קטי שגב · CureMindset", "url": SITE + "/",
             "telephone": "+972543032349", "areaServed": ["קריית מוצקין", "קריית חיים", "קריית ביאליק", "קריית ים", "קריית אתא", "חיפה"],
             "provider": {"@type": "Person", "name": "קטי שגב", "jobTitle": "מטפלת רגשית ומאמנת מנטלית (NLP)"}})
    page("/", "index.html", "קטי שגב | חוסן רגשי וביטחון עצמי לבני נוער וצעירים",
         "ליווי אישי לבני נוער, צעירים ומבוגרים לחיזוק הביטחון והחוסן הרגשי. הכירו את קטי שגב, את שיטת CureMindset ואת הכלים הדיגיטליים.", body, sc)


    # ---------- למי המרכז מתאים ----------
    body = hero("למי המרכז מתאים", "בני נוער, צעירים ומבוגרים. כל אחד מגיע עם משהו אחר, ומתחילים תמיד ממה שחשוב לכם.")
    body += sec("בני נוער", ul(["ביטחון עצמי ותחושת ערך", "ניהול עומס ודאגות", "ויסות רגשי ותקשורת בריאה", "מיקוד והכנה מנטלית למבחנים ולאתגרים", "מיומנויות חברתיות וביטחון בקשרים", "התארגנות ומיקוד סביב קשב וריכוז"]) + '<p>הליווי מתמקד בבן הנוער או בבת הנוער עצמם, ובכוחות שכבר קיימים בהם.</p><p><a href="/teens">עוד על ליווי לבני נוער ←</a></p>')
    body += sec("צעירים", ul(["בהירות וכיוון בשלבי מעבר, אחרי צבא ובתחילת הדרך", "ביטחון עצמי וקבלת החלטות", "התארגנות ומיקוד", "קשרים ומערכות יחסים", "התמודדות עם עומס ומתח"]) + '<p><a href="/adults">עוד על ליווי לצעירים ומבוגרים ←</a></p>')
    body += sec("מבוגרים", ul(["ניהול מתחים ואיזון רגשי", "יצירת בהירות וקבלת החלטות", "חיזוק הביטחון העצמי ותחושת המסוגלות", "בניית הרגלי חשיבה ותגובה מקדמים", "שיפור תקשורת ומערכות יחסים"]) + '<p><a href="/adults">עוד על ליווי למבוגרים ←</a></p>')
    body += sec("נושאים שאפשר לעבוד עליהם", '<p>אפשר להתחיל גם לפי נושא:</p><div class="chips"><a href="/programs/self-confidence">ביטחון עצמי ודימוי עצמי</a><a href="/emotional-resilience">חוסן רגשי</a><a href="/programs/fears">פחדים</a><a href="/programs/anxiety">חרדה</a><a href="/anxiety">עומס ומתח</a><a href="/programs">כל התוכניות</a></div><p>לא מבטיחים תוצאה מסוימת. בשיחת ההיכרות בודקים יחד מה מתאים.</p>')
    body += cta("לא בטוחים אם זה מתאים?", "שיחת היכרות ללא התחייבות. מספרים מה קורה, ושומעים מה אפשר לעשות.")
    body += note() + related([("/parents", "מידע להורים"), ("/method", "CureMindset"), ("/contact", "יצירת קשר")])
    page("/who", "who.html", "למי המרכז מתאים: נוער, צעירים ומבוגרים | קטי שגב · CureMindset",
         "ליווי רגשי ואימון מנטלי לבני נוער, לצעירים ולמבוגרים: איזה קשיים ומטרות אפשר להביא לשיחה, ואיך מתחילים.", body)

    # ---------- מידע להורים ----------
    body = hero("מידע להורים", "כשדואגים למתבגר או למתבגרת, מגיע רצון לעזור. כאן תמצאו מענה לשאלות שמעסיקות הורים לפני שפונים.")
    body += sec("מה חשוב לדעת מההתחלה", "<p>הליווי מתמקד במתבגר או במתבגרת עצמם, ובכוחות שכבר קיימים בהם. זה אינו שירות של הדרכת הורים.</p><p>מה שכן אפשר: להבין איך נראה התהליך, מה קורה בשיחת ההיכרות, ואיך מציעים תמיכה בלי לדחוף.</p>")
    body += sec("איך פונים", "<p>אפשר לפנות בטלפון, בוואטסאפ או בקביעת שיחת היכרות ביומן. ליווי של קטינים נעשה בהסכמת הורה או אפוטרופוס, ולכן ההורה הוא חלק מהפנייה הראשונית.</p>")
    body += sec("איך מציעים תמיכה למתבגר/ת", ul(["להציע, לא להכריח: לספר שיש מרחב כזה, ולתת לבחור.", "לדבר על מה שהוא או היא יכולים לקבל, ולא על מה ש\"לא בסדר\".", "להשאיר את ההחלטה אצלם, ולתת זמן."]) + '<p><a href="/articles/teen-closed-door">לקרוא: כשהנער סגור ושותק ←</a></p><p><a href="/articles/teen-social-anxiety-parent-guide">לקרוא: חרדה חברתית אצל בני נוער ←</a></p>')
    body += sec("מה קורה בשיחת ההיכרות", "<p>מכירים, שומעים מה חשוב, ומסבירים איך עובדים. אין התחייבות להמשך, ואפשר לשאול כל שאלה.</p>")
    body += sec("איך נראה תהליך הליווי", "<p>מפגשים שבועיים, עם תרגול קצר בין המפגשים ומעטפת דיגיטלית מלווה. קצב ומשך נקבעים יחד, לפי הצורך.</p><p><a href=\"/method\">עוד על השיטה ←</a></p>")
    body += cta("רוצים לשאול משהו לפני?", "שיחת היכרות ללא התחייבות, גם להורים.")
    body += note() + related([("/who", "למי המרכז מתאים"), ("/teens", "ליווי לבני נוער"), ("/faq", "שאלות נפוצות")])
    page("/parents", "parents.html", "מידע להורים לבני נוער | קטי שגב · CureMindset",
         "מידע להורים: איך פונים, איך מציעים תמיכה למתבגר/ת, מה קורה בשיחת ההיכרות ואיך נראה תהליך הליווי. הליווי מתמקד במתבגר/ת.", body)

    # ---------- השיטה ----------
    body = hero("השיטה: CureMindset",
                "רוב האנשים שמגיעים אליי כבר יודעים מה קורה להם. הם יודעים שהם מתוחים, שהם דוחים, שהם לא מצליחים להגיד לא. הידע לא חסר. חסרה היכולת לשנות את התגובה האוטומטית.",
                photo="/images/brand-mind.jpg", alt="פנים רגועות מול איור של מוח זוהר",
                paras=("זה לא קסם וזה לא כוח רצון. זה תהליך מובנה בארבעה שלבים, עם תרגול בין המפגשים.",))
    body += sec("למה התת-מודע", '''<p>המוח חוסך אנרגיה והופך התנהגויות חוזרות לאוטומטיות. רוב התגובות הרגשיות שלנו, הכיווץ בבטן לפני שיחה, הדחיינות מול משימה, השתיקה בחדר מלא אנשים, נלמדו פעם, כשהיו הגנה.</p>
<p>התת-מודע הוא לא "מקום אפל". הוא המחסן של מה שנלמד. וכמו שזה נלמד, אפשר ללמד אותו מחדש, בזכות גמישות המוח ועם כלים מדויקים.</p>''')
    body += sec("ארבעת שלבי CURE", '''<h3>Clarity, בהירות</h3>
<p>ממפים את הדפוס בדיוק: מתי הוא מופיע, מה מפעיל אותו, ומה קורה רגע לפני. כאן מפסיקים להרגיש שמשהו "לא בסדר איתי" ומתחילים להבין את המערכת.</p>
<h3>Unblock, שחרור</h3>
<p>נוגעים במה שמחזיק את הדפוס במקום: הפחד, האשמה, הצורך באישור. עובדים גם עם הגוף: איפה המתח יושב, ואיך נותנים לו מקום במקום להילחם בו.</p>
<h3>Rewire, חיווט מחדש</h3>
<p>בונים תגובה חדשה בגוף ובנשימה, עד שהמערכת מבצעת אחרת ולא רק מבינה.</p>
<h3>Empower, העצמה</h3>
<p>הופכים את הכלים לחלק מהחיים: גבולות, ערך, שגרה. כדי שהשינוי יישאר גם אחרי שהתהליך מסתיים.</p>''')
    body += sec("מה קורה במפגש", "<p>פתיחה קצרה, עבודה ממוקדת, עיבוד גופני וכלי אחד לתרגול בשבוע.</p>")
    body += '''<section class="sec"><div class="wrap"><figure class="rec">
<p class="rec-tag">המלצה</p>
<h2 class="rec-h">חזרתי לחיות</h2>
<blockquote class="rec-q"><p>ברגע שאתה מכיר בערך העצמי שלך, אתה מפסיק לפחד כל כך. אתה מבין שלא צריך להתפשר על מי שאתה, ושאף אדם אחר לא צריך לקבוע את הערך שלך.</p></blockquote>
<p class="rec-end">קטי שגב, את אדם מדהים. אני מעריך אותך מאוד על כל מה שעשית עבורי. תודה שהאמנת בי ועזרת לי למצוא מחדש את עצמי. החזרת לי את האוויר.</p>
<figcaption class="rec-by">מלקוח, אחרי כמעט שנה של ליווי · התהליך שונה מאדם לאדם</figcaption>
</figure></div></section>
'''
    body += sec("חשוב לדעת", "<p>השיטה היא כלי אימון והעשרה. היא אינה מחליפה אבחון או טיפול פסיכולוגי או פסיכיאטרי. היא משלימה אותו.</p>")
    body += cta("רוצים להבין איך זה נראה אצלכם?")
    body += note() + related([("/about", "על קטי"), ("/anxiety", "חרדה"), ("/emotional-resilience", "חוסן רגשי"), ("/faq", "שאלות נפוצות")])
    page("/method", "method.html", "השיטה: CureMindset | קטי שגב",
         "CureMindset היא שיטה בארבעה שלבים, בהירות, שחרור, חיווט מחדש והעצמה, לשינוי התגובה האוטומטית של הגוף והמחשבה. קטי שגב, מטפלת רגשית ומאמנת NLP.", body)

    # ---------- נוער ----------
    body = hero('לא כל נער ש"בסדר" הוא באמת בסדר',
                "הציונים בסדר. החברים בסדר. הוא אומר \"הכול טוב\". ואתם מרגישים שמשהו שם. אתם לא מגזימים.",
                photo="/images/kety-personal-candid.jpg", alt="קטי שגב בשיחה",
                extra_btns=btns())
    body += sec("מה באמת קורה אצל מתבגרים", '''<p>לפעמים זה כיווץ לפני מבחן, לפעמים שתיקה בבית, לפעמים בריחה למסכים. ולפעמים זה נער שאיבד את החיוך ואי אפשר להצביע על הרגע שבו זה קרה.</p>
<p>בגיל הזה פועלים יחד מתח הישגי (מבחנים, בגרויות, "מה יהיה איתך"), מתח חברתי (לקבל, לא להתבלט, לא להישאר בחוץ) ומתח זהות (מי אני ומה אני שווה). התוצאה: נער שנראה מתפקד, ובפנים עובד קשה מאוד.</p>''')
    body += sec("מה זה אימון מנטלי, ולמה זה לא טיפול", '''<p>בטיפול עובדים על מה שכבר קרה. באימון בונים את היכולת שתהיה שם בפעם הבאה: כלי, תגובה, תרגול.</p>
<p>אימון מנטלי לא מאבחן ולא מטפל במצבים שדורשים טיפול נפשי. כשצריך, אני מפנה לגורם מתאים או עובדת בשיתוף איתו. במקרים רבים דווקא השילוב הוא הפתרון הנכון.</p>''')
    body += sec("למה דווקא גיל ההתבגרות", "<p>המוח בגיל הזה עוד גמיש, ולכן מה שנבנה עכשיו מחזיק שנים. לא צריך לחכות שהנער יגדל ו\"יסתדר\": אפשר לעבוד עכשיו, כשהדפוס עוד לא התקשה.</p>")
    body += sec("איך זה נראה", '''<p>קבוצה קטנה, עד 6 משתתפים. בקבוצה קטנה אפשר להיות נוכחים באמת: לדבר, לשתוק, להתרגש, בלי להרגיש חשופים. אין במה, אין קהל ואין תחרות. שלושה מפגשים של שעתיים, ובין המפגשים תרגול ותמיכה.</p>
<p>ההורים מקבלים שיחת פתיחה, עדכון אחרי כל מפגש (בקצרה ובכבוד לפרטיות של הנער או הנערה) ושיחת סיכום.</p>''')
    body += sec("מה נותן התהליך לנער או לנערה", ul([
        "לדעת להירגע לפני מבחן, ולא רק לנסות לא להתרגש",
        "לדבר מול כיתה בלי שהקול ירעד",
        "להבין מה אני רוצה, ולא רק מה מצפים ממני",
        "להגיד \"לא\" בלי להרגיש אשמה",
        "להבין שהפחד לא אומר שהוא צודק"]))
    body += sec("שלושה כללים להורים", '''<p><b>אל תמזערו.</b> "איך כבר תתגבר על זה" מלמד שרגשות הם דבר להתבייש בו. קודם לגיטימציה, אחר כך כלים.</p>
<p><b>אל תצילו מהר מדי.</b> חוסן נבנה מהתמודדות מכוונת, לא מהיעדר התמודדות. היו שם, לא במקומו.</p>
<p><b>דגמו את מה שאתם מבקשים.</b> הילד לומד ויסות רגשי מהאופן שבו אתם מתמודדים עם מתח.</p>''')
    faq = [("הוא לא רוצה לבוא. מה עושים?", "זה נפוץ ולא סימן רע. בשיחת ההיכרות אני מסבירה להורים מה קורה, ואם צריך, מדברת גם עם הנער או הנערה בלי מתח. רוב הנערים מגלים מהר שזה מרגיש אחרת ממה שחשבו."),
           ("זה מתאים גם לנער או לנערה ביישנים מאוד?", "דווקא כן. קבוצה של 6 מאפשרת להשתתף בקצב שלך, ואין חובה לדבר בהתחלה."),
           ("זה מחליף טיפול פסיכולוגי?", "לא. זה תהליך אימון רגשי. במקרים שדורשים טיפול נפשי אפנה לגורם מתאים או אעבוד בשיתוף איתו.")]
    body += sec("שאלות שהורים שואלים", '<div class="faq">' + "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in faq) + "</div>")
    body += cta("רוצים לבדוק אם זה מתאים לנער או לנערה?", "שיחת היכרות להורים, ובה מבינים יחד מה קורה ומה נכון לעשות. 20 דקות, בלי התחייבות.")
    body += note() + related([("/anxiety", "חרדה"), ("/emotional-resilience", "חוסן רגשי"), ("/faq", "שאלות נפוצות")])
    page("/teens", "cure-teens.html", 'ליווי רגשי לנוער 12 עד 17: לא כל נער ש"בסדר" באמת בסדר | קטי שגב',
         "אימון מנטלי וליווי רגשי לבני נוער בקבוצה קטנה של עד 6, עם שיחת פתיחה ועדכונים להורים. קריית מוצקין, קריית חיים וזום. קטי שגב, CureMindset.", body)

    # ---------- צעירים ----------
    body = hero('בגיל 22 החיים אמורים "לקרות". אז למה זה מרגיש כל כך כבד?',
                "לפני הצבא חיכית לסיים. בצבא חיכית להשתחרר. אחרי השחרור חיכית שמשהו ירגיש כמו התחלה. ואז הגיעו השאלות: מה עכשיו? מה ללמוד? מי אני בכלל? כולם מסביב נראים כאילו יש להם תשובה, ורק את/ה בחדר עם ערפל.")
    body += sec("זה לא עצלות. זה עומס.", '''<p>השנים האלה הן מהעמוסות בחיים, ומהפחות מדוברות. יש מעברי זהות (מצה"ל לאזרחות, מהבית לעצמאות), מתח לבחור (כיוון, מקצוע, זוגיות, מקום), השוואה (הרשתות מראות את מי שהגיע, אף אחד לא מראה את הדרך) ועומס רגשי שלא תמיד מוצא מקום.</p>
<p>בשלב מסוים הגוף מתחיל לדבר: עייפות שלא עוברת, חרדה לפני שיחות, דחיינות, קושי להתרכז, תחושה של "אני לא מספיק/ה". זה לא אומר שמשהו לא בסדר איתך. זה אומר שהמערכת עובדת בעומס וצריכה כלים.</p>''')
    body += sec("שתי דרכים לעבוד", '''<p><b>קבוצה קטנה, עד 6 משתתפים.</b> אנשים בגילכם עם אתגרים דומים, בחדר מוגן. שלושה מפגשים של שעתיים.</p>
<p><b>ליווי אישי.</b> למי שמעדיף/ה פרטיות או צריך/ה תהליך ממוקד יותר. מפגשים אישיים בקצב שלך, עם כלים לתרגול בין המפגשים. אפשר גם בזום.</p>''')
    body += sec("מה יוצא מהתהליך", ul([
        "פחות הצפה: לזהות שהגוף מתחיל, ולדעת מה לעשות",
        "יותר החלטיות: לצאת מהלופ של \"מה אם אטעה\"",
        "יחסים בריאים יותר: גבולות ופחות תלות באישור",
        "עבודה, לימודים וחיים: לפעול, ולא לחכות שיהיה כוח"]))
    faq = [("אני אחרי צבא, זה מתאים?", "זה אחד הקהלים המרכזיים כאן. המעבר מצבא לחיים עצמאיים מייצר עומס רגשי שלרוב אין לו מענה."),
           ("אני לא יודע/ת מה אני רוצה לעשות. זה חייב להיות ברור מראש?", "לא. בדיוק על זה עובדים קודם. בהירות באה לפני החלטה."),
           ("אפשר בזום?", "כן, גם ליווי אישי וגם קבוצות."),
           ("זה טיפול נפשי?", "לא. זה תהליך אימון רגשי מבוסס NLP ועבודה עם התת-מודע, והוא אינו מחליף טיפול או אבחון רפואי.")]
    body += sec("שאלות", '<div class="faq">' + "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in faq) + "</div>")
    body += cta("רוצה לבדוק אם זה מתאים לך?", "שיחה של 20 דקות: מספרים מה קורה, ושומעים מה אפשר לעשות. בלי התחייבות.")
    body += note() + related([("/anxiety", "חרדה"), ("/adults", "למבוגרים"), ("/method", "השיטה"), ("/faq", "שאלות נפוצות")])
    page("/young-adults", "young-adults.html", "ליווי לצעירים 18 עד 25: אחרי צבא, בתקופה של ערפל | קטי שגב",
         "ליווי רגשי לצעירים אחרי צבא ובתחילת הדרך: ערפל, מתח לבחור, השוואה ועומס רגשי. קבוצה קטנה או ליווי אישי, בזום או בקריות.", body)

    # ---------- מבוגרים ----------
    body = hero('"הכל מסודר" — חוץ מהראש',
                "אנשים מסתכלים על החיים שלך מבחוץ ורואים הצלחה: עבודה, משפחה, חברים, שגרה. ואת/ה מסתכל/ת מבפנים ורואה משהו אחר: עומס שלא יורד, ביקורת פנימית שלא מפסיקה, תחושה שמשהו לא מספיק.",
                paras=("זה לא כפוי טובה, וזה לא \"פינוק\". זה עומס רגשי שנשאר לא מעובד, והולך איתך שנים.",))
    body += sec("מה בדרך כלל מביא אנשים בגיל הזה", ul([
        "דפוסים חוזרים במערכות יחסים: אותו סוג של קשר, אותה אכזבה, אותו סוף",
        "חרדה ועומס: ימים עמוסים, שינה לא טובה, גוף שמתכווץ",
        "דימוי עצמי: \"אני לא מספיק\", \"אני לא ראוי\", גם כשיש הוכחות אחרות",
        "חסמים בקריירה: לפעמים זה לא הידע שחסר, זה הפחד",
        "שחיקה: \"אני מתפקד/ת, אבל כבר לא נהנה/ית\""]))
    body += sec("למה זה לא זז לבד", '''<p>מבוגרים בדרך כלל כבר ניסו: ספרים, פודקאסטים, שיחות עם חברים, אולי גם טיפול. חלק מזה עזר, אבל הדפוס חזר.</p>
<p>הסיבה פשוטה: הבנה לא משנה את האוטומט. המוח ממשיך להפעיל את התגובה שנלמדה פעם, גם כשהשכל כבר יודע שהיא לא נכונה. העבודה כאן היא לא "עוד תובנה". היא שינוי בשכבה שבה הדפוס נשמר, עם כלים מעשיים, תרגול ובניית "בית פנימי" שמחזיק.</p>''')
    body += sec("איך מתחילים", '''<p>בשיחת היכרות של 20 דקות: מבינים מה קורה, מה כבר ניסית, ומה סביר שיעזור. אחר כך ממפים את הדפוס המרכזי, ועובדים עליו במפגשים של 50 עד 60 דקות, עם כלים לוויסות בין המפגשים. לא מסיימים כש"מרגישים טוב". מסיימים כשיש שגרה, כלים ותוצאות שמחזיקות.</p>
<p>אפשר להיפגש בקריית מוצקין (מרכז דיאלוג), בקריית חיים (מרכז תכלת) או בזום, לכל הארץ.</p>''')
    body += sec("מה אנשים מרוויחים", ul([
        "להבין את עצמם בלי ביקורת, ולעבוד עם מה שיש",
        "לדעת להירגע כשצריך, בלי לחכות שהסערה תעבור",
        "להציב גבולות בלי להרגיש אשמה",
        "לחיות מתוך בחירה, לא מתוך פחד"]))
    faq = [("זה טיפול פסיכולוגי?", "לא. זה תהליך אימון רגשי מבוסס NLP ועבודה עם התת-מודע. הוא אינו מחליף אבחון, טיפול נפשי או טיפול תרופתי, ולעיתים מתקיים לצדם."),
           ("כמה זמן?", "תהליך ממוקד: 6 עד 10 מפגשים. תהליך מעמיק יותר לפי הצורך, ונחליט יחד."),
           ("אני לא יודע/ת מה בדיוק קורה לי. זה חייב להיות ברור מראש?", "ממש לא. זה המצב השכיח. מגיעים עם \"משהו לא מסתדר\", ומשם מתחילים.")]
    body += sec("שאלות", '<div class="faq">' + "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in faq) + "</div>")
    body += cta()
    body += note() + related([("/anxiety", "חרדה"), ("/emotional-resilience", "חוסן רגשי"), ("/method", "השיטה"), ("/faq", "שאלות נפוצות")])
    page("/adults", "adults.html", 'ליווי אישי למבוגרים: "הכל מסודר" חוץ מהראש | קטי שגב',
         "ליווי אישי למבוגרים: עומס רגשי, ביקורת פנימית, דפוסים חוזרים וחרדה. אימון רגשי מבוסס NLP בקריית מוצקין, בקריית חיים ובזום.", body)

    # ---------- חרדה ----------
    body = hero("חרדה היא לא חולשה. היא מערכת הגנה שנשארה דרוכה.",
                "הלב מתחיל לדפוק לפני שנכנסים לחדר. הראש מתמלא בתרחישים שנהיים אמיתיים יותר מהמציאות. לפעמים אין שום דבר מאיים בסביבה. זו לא הגזמה: זו מערכת ההגנה של המוח, שנדלקה בזמן הלא נכון ומאז לא יודעת להירגע.")
    body += sec("איך חרדה נבנית, בגוף ובמוח", '''<p>המוח תוכנן להגן. כשהוא מזהה סכנה הוא מפעיל את המערכת הסימפתטית: הדופק עולה, הנשימה מתקצרת, הדם עובר לשרירים. זה מנגנון מצוין כשצריך לברוח.</p>
<p>הקושי מתחיל כשה"סכנה" היא לא אריה ברחוב אלא מבחן, שיחה, דעה של אחרים או תחושה פנימית של "משהו לא בסדר". המוח לא תמיד מבחין בין איום פיזי לאיום חברתי, ומפעיל את אותה תגובת הגנה. אם זה חוזר שוב ושוב, המוח לומד: "המצב הזה מסוכן". מאותו רגע התגובה מופעלת אוטומטית, לפני שהספקנו לחשוב.</p>''')
    body += sec("למה הרגעה רגעית לבדה חוזרת", '''<p>יש דרכים להרגיע את הרגע: נשימות, הסחות, הימנעות ממה שמפחיד. הן עובדות לטווח קצר, ולכן אנשים משתמשים בהן שנים. אבל אם תגובת ההגנה עצמה לא השתנתה, היא תחזור, לפעמים במועד אחר ולפעמים בצורה אחרת.</p>
<p>עבודה על השורש נוגעת בשכבה הזו: מזהים מה בדיוק נלמד, משחררים את העומס הרגשי שמחזיק את הלמידה, ומלמדים את המערכת תגובת ברירת מחדל חדשה.</p>''')
    body += sec("איך חרדה נראית בפועל", '''<p><b>בגוף:</b> דופק מהיר, כיווץ בחזה או בבטן, מתח בשרירים, נשימה רדודה, עייפות, כאבי ראש, קשיי שינה.</p>
<p><b>במחשבה:</b> מחשבות חוזרות, תרחישי אסון, "מה אם...", קושי להתרכז.</p>
<p><b>בהתנהגות:</b> הימנעות ממצבים, דחיינות, בדיקות חוזרות, צורך בהרגעה מאחרים, הסתגרות.</p>
<p><b>ביחסים:</b> קושי להגיד לא, פחד מאכזבה, תלות באישור.</p>
<p>אתם לא מגזימים, ומה שאתם מרגישים הוא בדרך כלל נכון.</p>''')
    body += sec("חרדה אצל בני נוער", '''<p>אצל מתבגרים חרדה לובשת צורות אחרות: התנתקות למסכים, עצבנות, ירידה בלימודים, סירוב לצאת, כאבי בטן לפני בית הספר, שתיקה ארוכה בבית. הורים מתארים את זה כ"הוא פשוט סגור" או "היא כל הזמן בטלפון". לפעמים זה נכון, ולפעמים מתחת לזה יש עומס שאין לו מילים.</p>
<p>בגיל הזה הדפוס עוד לא התקבע, ולכן העבודה קצרה יותר ומחזיקה יותר. <a href="/teens">לעמוד הנוער ←</a></p>''')
    body += sec("כלי אחד שאפשר לנסות היום", '''<p><b>הגוף קודם לראש.</b> כשהמתח עולה, מתחילים מהגוף. נושמים לאט ונוח, ונשיפה קצת ארוכה מהשאיפה. בלי לעצור את הנשימה בכוח. אם יש סחרחורת או אי-נוחות, חוזרים לנשימה טבעית.</p>
<p>הכלי הזה הוא התחלה, ולא תחליף לליווי אישי. אם משהו מציף או מעורר אי נוחות, עוצרים וחוזרים לנשימה טבעית.</p>''')
    body += cta("הכרתם את עצמכם בדברים האלה?", "אפשר להתחיל בשיחה של 20 דקות, בלי התחייבות, ולהבין מה הצעד הקטן הבא.")
    body += note() + related([("/method", "השיטה"), ("/teens", "לנוער"), ("/adults", "למבוגרים"), ("/emotional-resilience", "חוסן רגשי")])
    page("/anxiety", "anxiety-and-stress.html", "חרדה: לא חולשה אלא מערכת הגנה שנשארה דרוכה | קטי שגב",
         "מה קורה בגוף ובמוח בחרדה, למה הרגעה רגעית לבדה חוזרת, ואיך עובדים על הדפוס עצמו. ליווי רגשי בשיטת CureMindset, קטי שגב.", body)

    # ---------- חוסן רגשי ----------
    body = hero('חוסן רגשי הוא לא "להיות חזק"',
                "רוב האנשים חושבים שחוסן זה להחזיק: לא לבכות, לא להישבר, להמשיך לעבוד גם כשקשה. זו החזקה, והיא מתישה. חוסן אמיתי הוא היכולת לחזור לעצמך אחרי מתח, בלי לאבד את עצמך בדרך.")
    body += sec("ממה בנוי חוסן רגשי", '''<p><b>ויסות.</b> היכולת להרגיע את המערכת. כשהמתח עולה, הגוף צריך דרך חזרה. בלעדיה כל אירוע קטן הופך להצפה. ויסות לא נולד איתנו, הוא נלמד.</p>
<p><b>ערך עצמי, ה"בית הפנימי".</b> תחושה שאני שווה גם כשאני טועה, גם כשמישהו כועס וגם כשלא הצלחתי. כשיש בית פנימי, ביקורת לא מפילה: היא נכנסת, נבדקת ויוצאת.</p>
<p><b>בהירות.</b> כשהערכים ברורים, ההחלטות קלות יותר.</p>
<p><b>גמישות.</b> לפעמים נופלים. החוסן הוא לא ליפול פחות אלא לחזור מהר, בלי מסע אשמה ארוך.</p>''')
    body += sec("למה נוער צריך את זה במיוחד", '''<p>גיל ההתבגרות הוא תקופה של עומס מתמשך: לימודים, מבחנים, חברה, משפחה, רשתות ושאלות זהות. המוח עוד בבנייה, והמערכת הרגשית לומדת איך להגיב למתח, ולמידה כזו נשארת לשנים. בגיל הזה השינוי קל יותר ומחזיק יותר.</p>
<p><a href="/teens">לעמוד הנוער ←</a></p>''')
    body += sec("סימנים שהחוסן נשחק", ul([
        "מתפרקים מכל דבר קטן, או להפך, לא מגיבים לכלום",
        "ישנים, אבל מתעוררים עייפים",
        "מתרגזים מהר ומרגישים אשמה אחר כך",
        "נמנעים ממצבים שפעם היו נוחים",
        "אומרים \"כן\" כשרוצים \"לא\", ואז כועסים על עצמם"]) +
        "<p>אם כמה מהסימנים מוכרים, ייתכן שהמערכת עובדת במאמץ גבוה מדי, לאורך זמן.</p>")
    body += sec("איך בונים חוסן, בפועל", "<p>ממפים מה מעלה את המתח ומה מוריד אותו. לומדים עוגנים גופניים-מנטליים שמחזירים את הגוף לרגיעה בתוך דקות. עובדים על מה שמחזיק את המתח: פחדים, אמונות מגבילות וציפיות שמקורן בחוץ. ובונים שגרה חדשה: הרגלי שינה, גבולות, שיחה פנימית אחרת ובחירות שמשקפות ערך עצמי.</p>")
    body += cta("רוצים להתחיל לחזק את החוסן?", "שיחה של 20 דקות, בלי התחייבות, כדי להבין מאיפה כדאי להתחיל.")
    body += note() + related([("/anxiety", "חרדה"), ("/method", "השיטה"), ("/adults", "לצעירים ולמבוגרים")])
    page("/emotional-resilience", "emotional-resilience.html", 'חוסן רגשי: לא "להיות חזק" אלא לחזור לעצמך | קטי שגב',
         "מה זה חוסן רגשי, ממה הוא בנוי, איך נראה כשהוא נשחק ואיך בונים אותו, לנוער ולמבוגרים. קטי שגב, CureMindset.", body)

    # ---------- על קטי ----------
    body = hero("חיפשתי פתרון שנים. הוא היה במקום שלא חיפשתי.",
                "שמי קטי שגב. אני מטפלת רגשית, מאמנת מנטלית (NLP Master) ומפתחת שיטת CureMindset. לפני שהגעתי לכאן הייתי בצד השני: זו שמחפשת.",
                photo="/images/kety-about.jpg", alt="קטי שגב מול לוח")
    body += sec("מה שלא עבד", '''<p>במשך שנים חיפשתי. ניסיתי מה שאנשים מנסים כשמשהו לא מסתדר: עצות, שיטות, כלים, אנשים חכמים. חלק מזה שיפר את המצב. שום דבר מזה לא הגיע לשורש.</p>
<p>במשך שנים חייתי עם כאב וחרדה שקבעו לי את הקצב. ניסיתי הכול, ומה שעזר, עזר לרגע. הבנתי שאני מטפלת בתוצאה ולא בשורש. כשהתחלתי לעבוד על השורש הרגשי, משהו בי השתנה, ומשם התחיל המסע שהפך לשיטה.</p>''')
    body += sec("מה גיליתי", '''<p>הדפוסים שלנו לא נמצאים בשכבת ההסברים. הם נמצאים עמוק יותר, במקום שבו המוח לומד בשנים הראשונות מה בטוח ומה מסוכן. שם נכתבות האמונות: "אסור לטעות", "אסור להפריע", "אם אגיד את דעתי אאבד את הקשר". משם הן מפעילות אותנו, בלי לשאול.</p>
<p>כשעובדים שם, המערכת עצמה לומדת תגובה חדשה. הגוף נרגע לפני שהמחשבה מגיעה, והבחירה חוזרת לידיים. את התהליך הזה הפכתי לשיטה: CureMindset.</p>''')
    body += sec("למה אני עובדת דווקא עם נוער", '''<p>גיל ההתבגרות הוא החלון שבו הדפוסים עוד נרשמים. אפשר לעבוד עכשיו, כשהחומר עוד רך והאמונה המגבילה עוד לא התקשתה.</p>
<p>רוב הנערים והנערות שמגיעים אליי נראים מבחוץ "בסדר גמור", ובפנים יש מתח שאין לו מקום. אני מכירה את זה מבפנים, ולכן מדברת איתם בגובה העיניים: בלי מונחים ובלי טון של מבוגר שמסביר.</p>''')
    body += sec("איך אני עובדת", ul([
        "על השורש, לא רק על מה שנראה מבחוץ",
        "בשפה של החיים, בלי מונחים",
        "בקצב שלך, בלי חובת שיתוף",
        "עם כלים שנשארים: כל מפגש מסתיים במשהו לתרגול, לא רק בתובנה יפה"]))
    body += sec("הכשרות עיקריות", "<p>NLP Master, בוגרת בית הספר לאימון של טוני רובינס, UPW, והתמחויות בחרדה, חוסן וילדים.</p><p>קריית מוצקין (מרכז דיאלוג), קריית חיים (מרכז תכלת), ובזום לכל הארץ.</p>")
    body += cta("שיחה אחת ישרה", "אני לא מאמינה בשיחות מכירה. מה קורה, מה כבר ניסיתם ומה נכון לעשות עכשיו, גם אם התשובה היא \"זה לא בשבילכם\".")
    body += note() + related([("/method", "השיטה"), ("/teens", "לנוער"), ("/adults", "למבוגרים"), ("/faq", "שאלות נפוצות")])
    page("/about", "about.html", "קטי שגב: איך נולדה שיטת CureMindset | מטפלת רגשית ומאמנת NLP",
         "הסיפור שמאחורי שיטת CureMindset: שנים של חיפוש אחרי פתרון שלא הגיע מהמקום הצפוי. קטי שגב, מטפלת רגשית ומאמנת NLP.", body)

    # ---------- ליווי דיגיטלי ----------
    body = hero("המאמן המנטלי שלך, זמין 24/7",
                "בין המפגשים, ולמי שעדיין לא התחיל תהליך אישי, יש לך מקום דיגיטלי פרטי. מבוסס על שיטת CureMindset. תמיד זמין, תמיד ממוקד, תמיד בקצב שלך.",
                photo="/images/kety-digital.jpg", alt="קטי שגב, ליווי דיגיטלי",
                extra_btns='<div class="btns"><a class="btn" href="/practice">להתחיל תרגול עכשיו</a></div><p class="pg-small">רוצה ליווי אישי? <a href="' + CAL + '" target="_blank" rel="noopener">קביעת שיחת היכרות</a>.</p>')
    body += sec("למה זה בנוי כך", '''<p>רוב האנשים יודעים מה צריך לעשות. הקושי הוא שבשעה שבה המתח עולה, הידע לא מספיק. הגוף כבר מגיב, המחשבות רצות, והכלים נשארים רחוק.</p>
<p>הליווי הדיגיטלי נבנה בדיוק בשביל הרגעים האלה. לא במקום מפגש אישי, אלא כחיזוק אמיתי שלו. וכמקום בטוח לתרגל, גם כשאין לך כוח "לעבוד על עצמך".</p>''')
    body += sec("מה יש בפנים", '''<p><b>מאמן מנטלי חכם.</b> מבוסס על עקרונות CureMindset. אתה בוחר מה מטריד אותך עכשיו, והוא נותן לך תרגיל מדויק והדרכה קולית.</p>
<p><b>כלים מעשיים לשימוש מיידי:</b></p>''' + ul(["נשימה שמורידה מתח תוך דקות", "עוגן הבית: נקודת יציבות פנימית", "עובדה מול פרשנות: כשהקול הפנימי תוקף", "מיקרו-צעד: כשקשה להתחיל"]) +
        '''<p><b>קבצי שמע מודרכים.</b> כולל מדריכים להפחתת חרדה ופחדים, ולחיזוק חוסן פנימי.</p>
<p><b>מעקב התקדמות.</b> אתה רואה מה עבדת עליו, מה חזר, ומה השתנה.</p>''')
    body += tools_html
    body += sec("איך זה עובד בפועל", "<p>פותחים את כלי התרגול, בוחרים מה קורה עכשיו (חרדה, דחיינות, ביטחון עצמי, מתח לפני מבחן או שיחה ועוד), מקבלים תרגיל קצר והדרכה קולית, מתרגלים, וחוזרים כשצריך, גם בשעה 23:00 בלילה.</p><p>אין צורך \"להיות מוכנים\". אין צורך בכתיבה ארוכה. רק להיכנס ולעשות את הצעד הקטן הבא.</p>")
    body += sec("למי זה מתאים במיוחד", ul([
        "למי שכבר בתהליך אישי ורוצה חיזוק בין המפגשים",
        "למי שרוצה להתחיל בכלים מעשיים לפני שקובעים שיחה",
        "לנוער ולמבוגרים שצריכים תמיכה זמינה ברגע האמת",
        "למי שמרגיש שהידע בראש קיים, אבל הגוף עדיין מגיב אחרת"]))
    body += sec("חשוב לדעת", "<p>הליווי הדיגיטלי הוא כלי תמיכה ותרגול. הוא אינו מחליף טיפול פסיכולוגי, אבחון או ייעוץ רפואי.</p>")
    body += quote("הגוף שלך כבר יודע להירגע.<br>צריך רק ללמד אותו מחדש, צעד אחד בכל פעם.")
    body += note() + related([("/method", "השיטה"), ("/faq", "שאלות נפוצות"), ("/contact", "צור קשר")])
    page("/today", "app-today.html", "המאמן המנטלי שלך, זמין 24/7 | קטי שגב · CureMindset",
         "אזור אישי דיגיטלי ומאמן מנטלי חכם מבוסס שיטת CureMindset: תרגילים קצרים, הדרכה קולית וקבצי שמע לחיזוק חוסן פנימי, בין המפגשים ובכל שעה.", body)

    # ---------- תרגול מודרך ----------
    body = hero("תרגול מודרך", "כלי קצר, בקצב שלך: כפתור חירום לרגעי מתח וכאב, התבוננות בתחושה, תהליך להרגעת כאב ובדיקה מהירה שמראה איך זה משתנה. בכל רגע אפשר לעצור.", extra_btns=" ")
    body += '<section class="sec"><div class="wrap"><noscript><p>הכלי דורש JavaScript. אפשר לקבוע שיחת היכרות ולתרגל יחד: <a href="' + CAL + '">לקביעת שיחה</a>.</p></noscript><div id="practice"></div></div></section>'
    body = '<script>if(/embed/.test(location.search))document.documentElement.className+=" embed"</script>' + body
    body += '<script src="/practice.js" defer></script>'
    body += note(" אם הכאב חדש, חריף או לא מוסבר, יש לפנות לרופא.") + related([("/progress", "מדד חוסן והתקדמות"), ("/today", "הליווי הדיגיטלי"), ("/contact", "צור קשר")])
    page("/practice", "practice.html", "תרגול מודרך להרגעת חרדה וכאב: נשימה וכפתור חירום | CureMindset",
         "כלי תרגול מודרך בעברית להרגעת חרדה וכאב: כפתור חירום, נשימה והתבוננות בתחושה. התשובות נשארות במכשיר שלך.", body)

    # ---------- מדד חוסן והתקדמות ----------
    body = hero("מדד חוסן והתקדמות אישי", "השיקוף של התהליך שלך: מה הצלחת, איפה עדיין יש עומס, ומה הצעד הבא. מחושב מהתרגולים והמדידות שלך בלבד.", extra_btns='<div class="btns"><a class="btn" href="/practice#check">לבדיקה מהירה</a></div>')
    body += '<div id="progress"></div><noscript><div class="wrap"><p>המדד דורש JavaScript.</p></div></noscript>'
    body += '<script src="/vendor/react.min.js"></script><script src="/vendor/react-dom.min.js"></script><script src="/progress.js" defer></script>'
    body += note(" המדד אינו אבחון ואינו מחליף טיפול. הנתונים נשמרים במכשיר שלך בלבד.") + related([("/practice", "תרגול מודרך"), ("/today", "הליווי הדיגיטלי"), ("/contact", "צור קשר")])
    page("/progress", "progress.html", "מדד חוסן והתקדמות אישי | CureMindset",
         "מסך אישי שמשקף את ההצלחות, האתגרים והדפוסים שלך, עם כפתור פעולה לתרגול המתאים. הנתונים נשארים במכשיר שלך.", body)

    # ---------- שאלות נפוצות ----------
    body = hero("שאלות נפוצות", "כל מה שחשוב לדעת לפני שמתחילים.", extra_btns="")
    body += '<section class="sec"><div class="wrap faq">' + "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in FAQ) + "</div></section>"
    body += cta("לא מצאתם תשובה?", "שיחת היכרות קצרה, או הודעה בוואטסאפ.")
    body += note()
    fq = ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]})
    page("/faq", "faq.html", "שאלות נפוצות | קטי שגב · CureMindset",
         "תשובות לשאלות על שיטת CureMindset: למי זה מתאים, כמה מפגשים, מה ההבדל מטיפול, זום, והורים. קטי שגב, מטפלת רגשית ומאמנת NLP.", body, fq)

    # ---------- צור קשר ----------
    body = hero("בואו נדבר",
                "הדרך הטובה ביותר להתחיל היא שיחה קצרה, 20 דקות בטלפון או בזום. אני שומעת מה קורה, אתם שואלים כל מה שצריך, ויחד מבינים אם ואיך מתקדמים. אין מכירה בשיחה. יש תשובה ישרה, גם אם היא \"זה לא בשבילכם\".", extra_btns=" ")
    body += sec("אפשרויות פנייה", f'<p><b>שיחת היכרות ללא התחייבות.</b> שיחה קצרה שבה מספרים מה קורה ומבינים אם ואיך ממשיכים. <a href="{CAL}" target="_blank" rel="noopener">לבחירת מועד ביומן</a></p><p><b>הודעה בוואטסאפ.</b> לשאלה קצרה או לתיאום. <a href="{WA}" target="_blank" rel="noopener">שליחת הודעה</a></p><p><b>שיחת טלפון.</b> <a href="tel:0543032349">054-3032349</a></p>')
    body += sec("איפה פוגשים", "<p>מקבלת בקריות ובזום, לכל הארץ. אפשר לקבוע פגישת זום חינם ישירות ביומן.</p>")
    body += sec("השאירו פרטים ואחזור אליכם", '''<form class="lead-form" id="leadForm" novalidate>
<label for="f-name">שם מלא</label><input id="f-name" name="name" type="text" autocomplete="name" required>
<label for="f-phone">טלפון</label><input id="f-phone" name="phone" type="tel" autocomplete="tel" required>
<label for="f-email">אימייל (לא חובה)</label><input id="f-email" name="email" type="email" autocomplete="email">
<label for="f-note">מה את/ה רוצה להשיג? במילים שלך (לא חובה)</label><textarea id="f-note" name="note"></textarea>
<label class="c"><input type="checkbox" id="consent" required><span>קראתי ואני מאשר/ת את <a href="/terms" target="_blank" rel="noopener">תנאי השימוש</a> ואת <a href="/privacy" target="_blank" rel="noopener">מדיניות הפרטיות</a>, ומסכים/ה שאחזור אליי. אני מבין/ה שמדובר בליווי רגשי ואימון שמשלימים טיפול מקצועי ואינם מחליפים אותו.</span></label>
<label class="c"><input type="checkbox" id="minor"><span>הפנייה היא עבור קטין/ה (מתחת ל-18). אני ההורה או האפוטרופוס, ואני מסכים/ה לליווי.</span></label>
<p id="leadMsg" role="status"></p>
<button class="btn" type="submit">שליחה</button>
</form>
<p class="note" style="border:0;padding-top:12px">הפרטים נשלחים אליי בוואטסאפ לצורך יצירת קשר בלבד ואינם נשמרים באתר.</p>
<script>
(function(){var f=document.getElementById('leadForm');
f.addEventListener('submit',function(e){e.preventDefault();var m=document.getElementById('leadMsg'),n=f.name.value.trim(),p=f.phone.value.trim();
if(!n||!p){m.textContent='נא למלא שם וטלפון.';return}
if(!document.getElementById('consent').checked){m.textContent='כדי לשלוח צריך לאשר את תנאי השימוש ומדיניות הפרטיות.';return}
var mi=document.getElementById('minor').checked?'\\nהפנייה עבור קטין/ה, ההורה מסכים/ה.':'';
var t='שלום קטי, אשמח שתחזרי אליי.\\nשם: '+n+'\\nטלפון: '+p+(f.email.value.trim()?'\\nאימייל: '+f.email.value.trim():'')+(f.note.value.trim()?'\\nמה חשוב לי: '+f.note.value.trim():'')+mi;
m.textContent='פותח את וואטסאפ עם ההודעה. אפשר לערוך לפני שליחה.';
window.open('https://wa.me/972543032349?text='+encodeURIComponent(t),'_blank','noopener');});})();
</script>''')
    body += note()
    page("/contact", "contact.html", "יצירת קשר וקביעת שיחת היכרות | קטי שגב · CureMindset",
         "שיחת היכרות קצרה. טלפון 054-3032349, וואטסאפ או קביעת מועד ישירות ביומן. קריית מוצקין, קריית חיים וזום.", body)

    # ---------- מטפלת רגשית בקריות (SEO מקומי) ----------
    body = hero("מטפלת רגשית בקריות",
                "שמי קטי שגב. אני מטפלת רגשית ומאמנת NLP, ומלווה נוער, צעירים ומבוגרים בקריית מוצקין, בקריית חיים ובזום לכל הארץ.",
                paras=("מי שמגיעים אליי בדרך כלל כבר מבינים מה קורה להם. מה שחסר הוא דרך לשנות את התגובה האוטומטית.",))
    body += sec("איפה פוגשים", "<p>פגישות פנים אל פנים בקריית מוצקין (מרכז דיאלוג) ובקריית חיים (מרכז תכלת), ובזום למי שנוח לו יותר מהבית. מי שגרים בקריית ביאליק, קריית ים, קריית אתא או חיפה מגיעים בקלות לאחד המרכזים.</p>")
    body += sec("עם מי אני עובדת", ul(['<a href="/teens">נוער 12 עד 17</a>', '<a href="/young-adults">צעירים 18 עד 25</a>', '<a href="/adults">מבוגרים</a>']) +
                "<p>שיטת CureMindset בנויה בארבעה שלבים: בהירות, שחרור, חיווט מחדש והעצמה. <a href=\"/method\">להכיר את השיטה ←</a></p>")
    body += sec("הכשרות", "<p>NLP Master, בוגרת בית הספר לאימון של טוני רובינס, UPW, והתמחויות בחרדה, חוסן וילדים.</p>")
    body += cta("שיחה אחת ישרה")
    body += note() + related([("/anxiety", "חרדה"), ("/about", "על קטי"), ("/faq", "שאלות נפוצות")])
    page("/emotional-therapist-krayot", "emotional-therapist-krayot.html", "מטפלת רגשית בקריות | קטי שגב · CureMindset",
         "קטי שגב, מטפלת רגשית ומאמנת NLP בקריות: ליווי לנוער, צעירים ומבוגרים. פרונטלית בקריית מוצקין ובקריית חיים, או בזום לכל הארץ.", body)

    # ---------- עמודים משפטיים ----------
    for f, path in (("privacy", "/privacy"), ("terms", "/terms"), ("accessibility", "/accessibility"), ("responsibility", "/responsibility")):
        raw = open(os.path.join(ROOT, "content", f"legal-{f}.html"), encoding="utf-8").read()
        m = re.match(r"<!--(.*?)\|(.*?)-->", raw, re.S)
        title, desc = m.group(1), m.group(2)
        inner = raw[m.end():]
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", inner, re.S).group(1)
        lead = re.search(r'<p class="lead">(.*?)</p>', inner, re.S)
        lead = lead.group(1) if lead else ""
        inner = re.sub(r'<div class="hero">.*?</div>', "", inner, count=1, flags=re.S)
        inner = re.sub(r"<h1[^>]*>.*?</h1>", "", inner, count=1, flags=re.S)
        inner = re.sub(r'<p class="lead">.*?</p>', "", inner, count=1, flags=re.S)
        inner = inner.replace('class="blk"', 'class="sec"')
        inner = re.sub(r'<section class="sec">(.*?)</section>', lambda mm: '<section class="sec"><div class="wrap"><div class="txt">' + mm.group(1) + '</div></div></section>', inner, flags=re.S)
        body = f'<section class="hero"><div class="wrap"><h1>{h1}</h1><p class="lead">{lead}</p></div></section>' + inner
        page(path, f"{f}.html", title, desc, body)


    # ---------- תוכניות (תוכן מקובץ התוכן של קטי: scripts/programs_data.py) ----------
    IX = PD.INDEX
    cards = [c for c in PD.CARDS if c["slug"] != "habits" or PD.HABITS_APPROVED]
    crow = "".join(f'<li>{('<p class="tagpill">'+c["tag"]+'</p>') if c["tag"] else ""}<h3><a href="{c["href"]}">{c["title"]}</a></h3><p><b>{c["sub"]}</b></p><p>{c["text"]}</p><p><a class="more" href="{c["href"]}">לתוכנית ←</a></p></li>' for c in cards)
    age = " · ".join(f'<a href="{h}">{t}</a>' for t, h in IX["by_age"])
    body = hero(IX["h1"], IX["intro"], extra_btns=btns())
    body += f'<section class="sec"><div class="wrap wide"><ul class="reads big programs">{crow}</ul></div></section>'
    body += sec("לפי גיל", f"<p>{age}</p>")
    body += sec("מה כלול בכל תוכנית", ul(IX["included"]))
    body += f'<section class="band"><div class="wrap"><h2>{IX["unsure_title"]}</h2><p>{IX["unsure_text"]}</p>{btns()}</div></section>'
    body += note()
    page("/programs", "programs.html", IX["title"], IX["desc"], body)

    # ---------- ארבעת דפי התוכנית ----------
    os.makedirs(os.path.join(ROOT, "programs"), exist_ok=True)
    for key in PD.PAGES_ORDER:
        P = PD.PROGRAMS[key]
        if P.get("draft") and not PD.HABITS_APPROVED:
            NOINDEX.add(P["path"])
        CRUMB_NAME[P["path"]] = P["crumb"]
        body = f'<section class="hero"><div class="wrap hero-in"><div><p class="crumbs"><a href="/programs">התוכניות</a> ←</p>{('<p class="tagpill">'+P["tag"]+'</p>') if P["tag"] else ""}<h1>{P["h1"]}</h1><p class="lead">{P["lead"]}</p>{btns()}</div></div></section>'
        for t, html_ in P["blocks"]:
            if t == "TRY":
                body += f'<section class="sec try"><div class="wrap">{html_}</div></section>'
                continue
            if "{{STORY}}" in html_:
                story = ""
                if PD.STORY_APPROVED and P.get("story"):
                    story = f'<blockquote class="story"><b>{P["story"][0]}</b><br>{P["story"][1]}</blockquote>'
                html_ = html_.replace("{{STORY}}", story)
            body += f'<section class="sec"><div class="wrap"><h2>{t}</h2><div class="txt">{html_}</div></div></section>'
        faqh = "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in P["faq"])
        body += f'<section class="sec"><div class="wrap"><h2>שאלות נפוצות</h2><div class="faq">{faqh}</div></div></section>'
        links = "".join(f'<li><a href="{h}">{t}</a></li>' for h, t in P["articles"])
        body += f'<section class="sec"><div class="wrap"><h2>לקרוא עוד</h2><ul class="list">{links}<li><a href="/programs">חזרה לכל התוכניות</a></li></ul></div></section>'
        body += f'<section class="band"><div class="wrap"><h2>{PD.CTA_TITLE}</h2><p>{PD.CTA_TEXT}</p>{btns()}</div></section>' + note()
        fq = ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in P["faq"]]})
        page(P["path"], "programs/" + key + ".html", P["title"], P["desc"], body, fq)

    # ---------- מאמרים ----------
    rows = "".join(f'<li data-topic="{esc(a["topic"])}"><h3><a href="/articles/{a["slug"]}">{esc(a["h1"])}</a></h3><p>{esc(a["short"])}</p><p><a class="more" href="/articles/{a["slug"]}">לקרוא עוד</a> <span class="tag">{esc(a["topic"])}</span></p></li>' for a in AD.A)
    topics = [] 
    for a in AD.A:
        if a["topic"] not in topics:
            topics.append(a["topic"])
    chips = '<button type="button" class="chip" aria-pressed="true" data-f="">הכל</button>' + "".join(f'<button type="button" class="chip" aria-pressed="false" data-f="{esc(t)}">{esc(t)}</button>' for t in topics)
    filt = f'<div class="filterbar" role="group" aria-label="סינון מאמרים לפי נושא">{chips}</div><p class="pg-small" id="fcount" aria-live="polite"></p>'
    fjs = """<script>(function(){var bar=document.querySelector('.filterbar');if(!bar)return;var items=document.querySelectorAll('ul.reads li[data-topic]'),cnt=document.getElementById('fcount');
bar.addEventListener('click',function(e){var b=e.target.closest('.chip');if(!b)return;var f=b.getAttribute('data-f'),n=0;
bar.querySelectorAll('.chip').forEach(function(c){c.setAttribute('aria-pressed',c===b?'true':'false')});
items.forEach(function(li){var ok=!f||li.getAttribute('data-topic')===f;li.hidden=!ok;if(ok)n++});
cnt.textContent=f?('מוצגים '+n+' מאמרים בנושא '+f):'';});})();</script>"""
    body = hero("מאמרים", "מקום לקרוא, להבין ולבחור את הצעד הבא. כל מאמר מחובר לתוכנית ולכלי תרגול באתר.", extra_btns=" ")
    body += f'<section class="sec"><div class="wrap">{filt}<ul class="reads big">{rows}</ul></div></section>' + fjs
    body += cta() + note() + related([("/programs", "תוכניות"), ("/method", "השיטה"), ("/faq", "שאלות נפוצות")])
    page("/articles", "articles.html", "מאמרים על חרדה, חוסן רגשי וביטחון עצמי | קטי שגב · CureMindset",
         "מאמרים בעברית על חרדה, חוסן רגשי, ביטחון עצמי, נוער וצעירים, ועל שיטת CureMindset. מאת קטי שגב.", body)
    os.makedirs(os.path.join(ROOT, "articles"), exist_ok=True)
    for a in AD.A:
        path = "/articles/" + a["slug"]
        toc = "".join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in a["toc"])
        body = hero(esc(a["h1"]), esc(a["answer"]), extra_btns=" ")
        body += f'<section class="sec art"><div class="wrap"><p class="byline">מאת קטי שגב · עודכן ב-23.11.2026</p><nav class="toc" aria-label="תוכן העניינים"><h2>במאמר</h2><ol>{toc}</ol></nav><div class="txt">{a["body"]}</div></div></section>'
        faqh = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(an)}</p></details>" for q, an in a["faq"])
        body += f'<section class="sec"><div class="wrap"><h2>שאלות נפוצות</h2><div class="faq">{faqh}</div></div></section>'
        body += f'<section class="sec"><div class="wrap"><h2>לצעד הבא</h2><p>רוצים להבין אם זה מתאים לכם? <a href="{a["program"][0]}">{esc(a["program"][1])}</a>, או שיחת היכרות קצרה.</p></div></section>'
        body += cta() + note() + related([(a["program"][0], a["program"][1]), ("/articles", "כל המאמרים"), ("/programs", "תוכניות")])
        extra = ld({"@context": "https://schema.org", "@type": "Article", "headline": a["h1"], "description": a["desc"], "inLanguage": "he",
                    "datePublished": AD.PUB, "dateModified": TODAY, "mainEntityOfPage": SITE + path,
                    "author": {"@type": "Person", "name": "קטי שגב", "url": SITE + "/about"},
                    "publisher": {"@type": "Organization", "name": "CureMindset · קטי שגב", "url": SITE, "logo": {"@type": "ImageObject", "url": SITE + "/images/logo.png"}},
                    "image": SITE + "/images/kety-920.jpg"})
        if a["faq"]:
            extra += ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": an}} for q, an in a["faq"]]})
        body += SEO_EXTRA_ARTICLES.get(path, "")
        page(path, "articles/" + a["slug"] + ".html", a["title"], a["desc"], body, extra)

    # ---------- עזרה ראשונה לחרדה (תוכן מהעמוד שהועלה, בעיצוב האתר) ----------
    body = hero("עזרה ראשונה לחרדה", "תרגול מודרך קצר שמחזיר את הגוף לרגיעה. שבע דקות, באוזניות, בכל מקום.",
                paras=["זו לא הרצאה ולא היפנוזה. הקלטה בעברית, בקול שלי, שמובילה אתכם צעד אחר צעד: נשימה, עיגון בגוף ומשפטים שמרגיעים את המערכת. אתם נשארים עם העיניים פקוחות, בשליטה, ויכולים לעצור בכל רגע."],
                extra_btns='<div class="btns"><a class="btn" href="#listen">להאזין עכשיו</a></div>')
    body += '<section class="sec" id="listen"><div class="wrap"><h2>התרגול</h2><p>אם אתם באמצע הצפה, הקשיבו עכשיו. אם אתם רוצים להבין קודם מה זה, קראו את השורות שאחרי.</p><iframe title="עזרה ראשונה לחרדה, פרק בספוטיפיי" class="spot" src="https://open.spotify.com/embed/episode/3XMpL3GBhi9YQ2FVIZNXd3?theme=0" loading="lazy" allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture"></iframe><p class="pg-small">לא נפתח? <a href="https://open.spotify.com/episode/3XMpL3GBhi9YQ2FVIZNXd3" target="_blank" rel="noopener">להאזנה ישירות בספוטיפיי</a></p></div></section>'
    body += sec("איך להשתמש בזה נכון", "<p>פעם או פעמיים ביום, ועוד פעם אחת ברגע שמרגישים שהמתח עולה. לא בנהיגה ולא בזמן הליכה ברחוב, כדי שהקשב יהיה פנימי ובטוח.</p><p>שלושה שבועות של תרגול יומי עושים את ההבדל. לא בגלל שההקלטה משתנה, אלא בגלל שהגוף לומד להכיר את הדרך חזרה לעצמו ומתחיל לעשות אותה לבד.</p><p>התרגול הזה הוא כלי, לא טיפול. הוא מוריד עומס ברגע נתון, אבל הוא לא מפרק את הדפוס שמפעיל את החרדה. את זה עושים בתהליך אישי.</p>")
    body += sec("למי זה מתאים, ולמי לא", "<p><b>מתאים:</b> לפני שיחה חשובה, לפני מבחן, ברגע של הצפה, לפני שינה, ולמי שנמצא בתהליך ורוצה כלי לתרגול בין המפגשים.</p><p><b>לא מתאים:</b> לחרדה מתמשכת שמנהלת את היום בלי ליווי מקצועי, למי שנמצא במצב פסיכוטי או אחרי טראומה פעילה בלי מטפל שמלווה אותו, ולבני נוער מתחת לגיל שמונה עשרה בלי הסכמת הורה.</p><p><b>ואם זה לא מספיק:</b> אם אחרי כמה ימים של תרגול העומס לא יורד, או שהחרדה מתחילה לצמצם לכם את החיים, זה הסימן לעבור לליווי אישי. שם עובדים על השורש, בקצב שלכם.</p>")
    body += sec("הצעד הבא", '<p>אם התרגול עזר ורוצים ללכת עמוק יותר: <a href="' + CAL + '" target="_blank" rel="noopener">קביעת שיחת היכרות</a>.</p>') + note() + related([("/anxiety", "חרדה"), ("/practice", "תרגול מודרך"), ("/programs", "תוכניות"), ("/articles/anxiety-body-and-mind", "מאמר: מה קורה בגוף בחרדה")])
    page("/first-aid", "first-aid.html", "עזרה ראשונה לחרדה: תרגול מוקלט של שבע דקות | קטי שגב · CureMindset",
         "תרגול מודרך בעברית שמחזיר את הגוף לרגיעה: נשימה, עיגון בגוף ומשפטים מרגיעים. שבע דקות, באוזניות, בכל מקום.", body)

    new_paths = import_package()
    PAGES[:] = [x for x in PAGES if x[0] != "/young-adults"]
    if os.path.exists(os.path.join(ROOT, "young-adults.html")):
        os.remove(os.path.join(ROOT, "young-adults.html"))
    # ---------- ניתוב המאמרים ב-vercel.json (כללים מפורשים לכל מאמר) ----------
    vp = os.path.join(ROOT, "vercel.json")
    vj = json.load(open(vp, encoding="utf-8"))
    vj["rewrites"] = [r for r in vj["rewrites"] if not r["source"].startswith("/articles/")]
    for a in AD.A:
        vj["rewrites"].append({"source": "/articles/" + a["slug"], "destination": "/articles/" + a["slug"] + ".html"})
    vj["rewrites"] = [r for r in vj["rewrites"] if not r["source"].startswith("/programs/")]
    for key in PD.PAGES_ORDER:
        vj["rewrites"].append({"source": "/programs/" + key, "destination": "/programs/" + key + ".html"})
    vj["redirects"] = [r for r in vj["redirects"] if r["source"] not in ("/online", "/online.html", "/procrastination", "/procrastination.html")]
    for src, dst in (("/young-adults", "/adults"), ("/young-adults.html", "/adults"), ("/v3", "/"), ("/v3/index.html", "/"), ("/articles/healing-anxiety-journey.html", "/programs/anxiety"), ("/articles/healing-anxiety-journey", "/programs/anxiety")):
        if not any(r["source"] == src for r in vj["redirects"]):
            vj["redirects"].append({"source": src, "destination": dst, "permanent": True})
    vj["rewrites"] = [r for r in vj["rewrites"] if r["source"] != "/young-adults"]
    for pth in new_paths:
        if not any(r["source"] == pth for r in vj["rewrites"]):
            vj["rewrites"].append({"source": pth, "destination": pth + ".html"})
    json.dump(vj, open(vp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    # ---------- דפי ביטויי חיפוש ----------
    import landing
    PAGES[:] = [x for x in PAGES if x[0] != "/emotional-therapist-krayot"]
    PAGES.extend(landing.build(ROOT, head, header, footer))
    old = landing.path_of("טיפול-רגשי-בקריות")
    for r in vj["redirects"]:
        if r["destination"] == "/emotional-therapist-krayot":
            r["destination"] = old
    for src in ("/emotional-therapist-krayot", "/emotional-therapist-krayot.html"):
        if not any(r["source"] == src for r in vj["redirects"]):
            vj["redirects"].append({"source": src, "destination": old, "permanent": True})
    vj["rewrites"] = [r for r in vj["rewrites"] if r["source"] != "/emotional-therapist-krayot"]
    json.dump(vj, open(vp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    stale = os.path.join(ROOT, "emotional-therapist-krayot.html")
    if os.path.exists(stale):
        os.remove(stale)
    # ---------- מפת אתר ----------
    pr = {"/": "1.0", "/programs": "0.9", "/articles": "0.8"}
    urls = [(p, pr.get(p, "0.6" if p.startswith("/articles/") else "0.8")) for p, _ in PAGES]
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
            f'  <url><loc>{SITE}{u if u != "/" else "/"}</loc><lastmod>{TODAY}</lastmod><priority>{q}</priority></url>\n' for u, q in urls) + "</urlset>\n")
    # ---------- llms.txt ----------
    lt = open(os.path.join(ROOT, "llms.txt"), encoding="utf-8").read()
    pages_txt = "## עמודים מרכזיים\n" + "".join(f"- [{t}]({SITE}{h}): {d}\n" for h, t, d in [
        ("/", "בית", "מה זו השיטה ולמי היא מתאימה"), ("/method", "השיטה", "ארבעת שלבי CURE: בהירות, שחרור, חיווט מחדש והעצמה"),
        ("/programs", "תוכניות", "נוער 12-17, צעירים 18-25, מבוגרים, ליווי דיגיטלי"), ("/teens", "נוער", "ליווי רגשי לנוער"), ("/adults", "מבוגרים", "ליווי אישי למבוגרים"),
        ("/anxiety", "חרדה ועומס", "מה קורה בגוף ובמוח ואיך עובדים על השורש"), ("/emotional-resilience", "חוסן רגשי", "בניית חוסן לאורך זמן"),
        ("/first-aid", "עזרה ראשונה לחרדה", "תרגול מוקלט של שבע דקות"), ("/practice", "תרגול מודרך", "כפתור חירום, Somatic Tracking ותהליך להרגעת כאב"),
        ("/articles", "מאמרים", "מאמרים בעברית על חרדה, חוסן, ביטחון עצמי ונוער"), ("/about", "על קטי", "הסיפור והדרך"),
        ("/faq", "שאלות נפוצות", "תשובות קצרות וישירות"), ("/contact", "צור קשר", "טלפון, וואטסאפ ויומן")]) + "\n" + "".join(
        f"- [{a['h1']}]({SITE}/articles/{a['slug']})\n" for a in AD.A) + "\n"
    lt = re.sub(r"## עמודים מרכזיים.*?(?=## הבהרה)", lambda m: pages_txt, lt, flags=re.S)
    open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8").write(lt)
    import lifecoach
    lifecoach.run(ROOT)
    for pat in ("*.html", "programs/*.html", "articles/*.html", "*/index.html"):
        for f in glob.glob(os.path.join(ROOT, pat)):
            h = open(f, encoding="utf-8").read()
            h2 = re.sub(r"/site\.css(\?v=[0-9a-z]+)?", "/site.css?v=" + CSSV, h)
            if h2 != h:
                open(f, "w", encoding="utf-8").write(h2)
    import template
    template.run(ROOT)
    import pages2912
    pages2912.run(ROOT)
    import compass
    compass.run(ROOT)
    import seo
    seo.run(ROOT)
    print("נבנו דפים")


if __name__ == "__main__":
    build()
