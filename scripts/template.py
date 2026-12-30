# -*- coding: utf-8 -*-
"""כל האתר על טמפלייט הקואוצ'ינג Life Coach של Colorlib (CC BY 3.0, שורת הקרדיט חובה).
רץ אחרי lifecoach.py. לא כותב טקסט לדפים: מעביר אותו למבנה הטמפלייט ומסיר חזרות."""
import glob, os, re
from bs4 import BeautifulSoup

import landing

V = "20261229b"
CAL = "https://calendly.com/ketysegev/meet-with-me"
WA = "https://wa.me/972543032349"
LINKS = [("https://www.youtube.com/@ketynlplive", "יוטיוב"), ("https://open.spotify.com/episode/3XMpL3GBhi9YQ2FVIZNXd3", "ספוטיפיי"),
         ("https://instagram.com/kety_nlp", "אינסטגרם"), ("https://www.facebook.com/Ketyse", "פייסבוק"), (WA, "וואטסאפ")]
# 29.12.2026 (קטי): אודות ראשון; "למי מתאים" נכנס לאודות ו"מידע להורים" לתוכניות, לכן יצאו מהתפריט (הדפים עצמם נשארים)
NAV = [("/about", "אודות"), ("/programs", "תוכניות"), ("/method", "CureMindset"), ("/today", "הכלים הדיגיטליים"),
       ("/contact", "יצירת קשר")]  # מאמרים: מחוברים לכלים הדיגיטליים ולפוטר (קטי, 29.12)
# כל תמונה פעם אחת בלבד בכל האתר (בית: kety-folder, brand-mind, kety-920)
BANNER = {"about.html": ("kety-about", "קטי שגב כותבת על לוח"), "cure-teens.html": ("curemindset-teens", "איור של בני נוער בלמידה"),
          "app-today.html": ("kety-digital", "קטי שגב"), "who.html": ("brand-transformation", ""),
          "contact.html": ("kety-personal-candid", "קטי שגב")}
PAGES = ("*.html", "programs/*.html", "articles/*.html", "*/index.html")
SKIP_DIRS = ("tpl/", "dental/", "team/")


def files(root):
    for pat in PAGES:
        for path in sorted(glob.glob(os.path.join(root, pat))):
            rel = os.path.relpath(path, root)
            if not rel.startswith(SKIP_DIRS):
                yield path, rel


def head_links():
    return "".join(f'<link rel="stylesheet" href="/tpl/css/{n}.css?v={V}">' for n in ("bootstrap.min", "flaticon", "style", "parts", "rtl"))


def header(current):
    nav = "".join(f'<li class="nav-item"><a class="nav-link" href="{h}"{" aria-current=\"page\"" if h == current else ""}>{t}</a></li>' for h, t in NAV)
    return f'''<header class="tplhdr">
<nav class="navbar navbar-expand-xl navbar-light ftco_navbar bg-light ftco-navbar-light" aria-label="ניווט ראשי"><div class="container"><a class="navbar-brand" href="/" aria-label="CureMindset, לדף הבית"><img class="brand-logo" src="/images/logo.png" alt="CureMindset By Kety Segev" width="64" height="64"></a>
<a class="btn btn-primary book order-xl-last" href="{CAL}" target="_blank" rel="noopener">פגישת זום חינם</a>
<button class="navbar-toggler" type="button" aria-label="תפריט" aria-expanded="false" aria-controls="ftco-nav" onclick="this.setAttribute('aria-expanded',document.getElementById('ftco-nav').classList.toggle('show'))">☰</button>
<div class="collapse navbar-collapse" id="ftco-nav"><ul class="navbar-nav m-auto">{nav}</ul></div></div></nav></header>'''


def footer(home):
    local = " · ".join(f'<a href="{landing.path_of(p["slug"])}">{p["label"]}</a>' for p in landing.P)
    social = "" if home else '<p>' + " · ".join(f'<a href="{u}" target="_blank" rel="noopener">{t}</a>' for u, t in LINKS) + "</p>"
    return f'''<footer class="footer"><div class="container"><div class="row">
<div class="col-md-4"><h2 class="footer-heading">CureMindset · קטי שגב</h2><p>מרכז דיאלוג, קק״ל 5, קריית מוצקין, ובזום.</p>{social}</div>
<div class="col-md-4"><h2 class="footer-heading">בקריות ובחיפה</h2><p class="local-links">{local}</p><p><a href="/articles">מאמרים</a> · <a href="/faq">שאלות נפוצות</a> · <a href="/privacy">פרטיות</a> · <a href="/terms">תנאי שימוש</a> · <a href="/accessibility">נגישות</a> · <a href="/responsibility">הבהרת אחריות</a></p></div>
<div class="col-md-4"><h2 class="footer-heading">חשוב לדעת</h2><p>אימון ותמיכה רגשית. לא טיפול פסיכולוגי, לא אבחון ולא תחליף לייעוץ רפואי. ליווי קטינים בהסכמת הורה או אפוטרופוס.</p></div></div>
<p class="copyright mt-3">© 2026 CureMindset. Template by <a href="https://colorlib.com" target="_blank" rel="noopener">Colorlib</a> (CC BY 3.0).</p></div></footer>'''


def sec_head(h, sub):
    return f'<div class="row justify-content-center pb-4 mb-3"><div class="col-md-8 heading-section text-center"><h2>{h}</h2><span class="subheading">{sub}</span></div></div>'


def home_main(main):
    serv = [("flaticon-goal", "מבוגרים וצעירים", "חרדה, השוואה, מחשבות בלופ וקושי להחליט.", "/adults"),
            ("flaticon-crm", "נוער והורים", "ליווי מגיל 11, עם ההורים כשותפים.", "/teens"),
            ("flaticon-stress", "חרדה ופחדים", "לזהות מה מפעיל את הגוף, להרגיע ולהתקדם בצעדים קטנים.", "/programs/anxiety"),
            ("flaticon-marriage", "ביטחון עצמי", "לעבוד על ביקורת עצמית והשוואה, ולבנות ביטחון שמחזיק.", "/programs/self-confidence")]
    S = "".join(f'<div class="col-md-6 col-lg-3 d-flex services px-4"><div class="d-block text-center w-100"><div class="icon d-flex justify-content-center align-items-center mx-auto"><span class="{i}"></span></div><div class="media-body p-2 mt-3"><h3 class="heading"><a href="{u}">{t}</a></h3><p>{p}</p></div></div></div>' for i, t, p, u in serv)
    L = "".join(f'<a class="media-link" href="{u}" target="_blank" rel="noopener">{t}</a>' for u, t in LINKS)
    top = f'''<div class="hero-wrap home"><div class="slider-item" style="background-image:url(/images/kety-folder.jpg)"><div class="overlay"></div><div class="container"><div class="row no-gutters slider-text align-items-center justify-content-start"><div class="col-md-6"><div class="text w-100"><h2>קטי שגב · CureMindset</h2><h1 class="mb-3">יש דרך להתחיל מחדש. צעד אחד, בקצב שלך.</h1><p class="lead2">אימון רגשי בשיטת NLP ותהליכים שמחזירים ביטחון ותנועה.</p></div></div></div></div></div></div>
<section class="ftco-section"><div class="container">{sec_head("עם מה אפשר להגיע", "השירותים")}<div class="row">{S}</div></div></section>'''
    about = f'''<section class="ftco-section"><div class="container"><div class="row align-items-center"><div class="col-md-5"><img class="img-fluid w-100 portrait" src="/images/kety-920.jpg" alt="קטי שגב בשיחה" loading="lazy"></div><div class="col-md-7 px-md-5 heading-section"><h2>אודותיי</h2><span class="subheading">קטי שגב</span><p class="mt-3">מתוך הדרך האישית שלי נולדה שיטת CureMindset.</p><p><a href="/about">לסיפור המלא</a></p></div></div></div></section>'''
    voice = listen_card("/audio/morning-meditation.m4a", L, "הקלטות ותרגולים בקולי, לשימוש בין המפגשים. ההקלטות הן כלי תרגול עצמי, לא טיפול ולא שירות חירום.")
    out, i = [], 0
    for c in main.find_all(recursive=False):
        cls = c.get("class", [])
        h2 = c.find("h2")
        title = h2.get_text(strip=True) if h2 else ""
        if "hero" in cls:
            continue
        if title == "להאזין לקטי":
            out.append(voice)
            continue
        if title.startswith("שיטת CureMindset"):
            for f in c.find_all("figure"):
                f.decompose()
            h2.extract()
            body = (c.find("div", class_="wrap") or c).decode_contents()
            out.append(f'<section class="ftco-section bg-light"><div class="container">{sec_head(title, "ארבעה שלבים")}<div class="row"><div class="col-md-5"><img class="img-fluid w-100 portrait" src="/images/brand-mind.jpg" alt="" loading="lazy"></div><div class="col-md-7">{body}<p><a href="/method">איך השיטה עובדת</a></p></div></div></div></section>')
            i += 1
            continue
        if title.startswith("להתחיל לקרוא"):
            out.append(about)
        if c.name == "section":
            html_ = section(c, i, "index.html")
            if html_:
                out.append(html_)
                i += 1
        else:
            out.append(str(c))
    return top + "".join(out)


def banner(hero, rel):
    """כותרת הדף במבנה הטמפלייט. תמונה רק לדפים שברשימה."""
    for f in hero.find_all("figure"):
        f.decompose()
    h1 = hero.find("h1")
    col = h1.parent
    inner = col.decode_contents()
    if rel in BANNER:
        src, alt = BANNER[rel]
        art = " art" if src == "curemindset-teens" else ""
        return f'<div class="page-banner"><div class="container"><div class="row align-items-center"><div class="col-md-7">{inner}</div><div class="col-md-5"><img class="img-fluid banner-img{art}" src="/images/{src}.jpg" alt="{alt}" fetchpriority="high"></div></div></div></div>'
    return f'<div class="page-banner"><div class="container"><div class="row justify-content-center"><div class="col-lg-9">{inner}</div></div></div></div>'


def section(sec, i, rel):
    wrap = sec.find("div", class_="wrap") or sec
    for f in wrap.find_all("figure"):
        f.decompose()
    h2 = wrap.find("h2")
    if rel != "articles.html":
        for ul in wrap.select("ul.reads"):
            ul["class"] = "links-line"
            for li in ul.find_all("li"):
                a = li.find("a")
                li.clear()
                li.append(a)
    head = ""
    if h2:
        head = f'<div class="heading-section text-center mb-4">{h2.extract()}</div>'
    body = wrap.decode_contents().strip()
    if not body and not head:
        return ""
    wide = "col-lg-11" if wrap.select_one(".reads, .cols-grid") else "col-lg-9"
    bg = " bg-light" if i % 2 else ""
    return f'<section class="ftco-section{bg}"><div class="container"><div class="row justify-content-center"><div class="{wide}">{head}{body}</div></div></div></section>'


def convert(html, rel):
    s = BeautifulSoup(html, "html.parser")
    body, main, hdr = s.body, s.find("main"), s.select_one("header.hdr")
    if not body or not main or not hdr or "tpl" in body.get("class", []):
        return None
    for l in s.find_all("link", rel="stylesheet"):
        if "site.css" in l.get("href", ""):
            l.decompose()
    s.head.append(BeautifulSoup(head_links(), "html.parser"))
    body["class"] = body.get("class", []) + ["tpl"]
    current = next((a["href"] for a in hdr.select("#nav a[aria-current]")), "")
    hdr.replace_with(BeautifulSoup(header(current), "html.parser"))
    foot = s.select_one("footer.ftr")
    if foot:
        foot.replace_with(BeautifulSoup(footer(rel == "index.html"), "html.parser"))
    for x in main.select(".note"):  # האזהרה הכללית כבר בתחתית כל דף; משפטים מיוחדים לדף נשארים
        extra = x.get_text(" ", strip=True).split("בהסכמת הורה או אפוטרופוס.")[-1].strip()
        if "התכנים באתר הם אימון" not in x.get_text():
            continue
        if extra:
            x.string = extra
        else:
            x.decompose()
    if rel != "index.html":  # ציטוט הלקוח מופיע פעם אחת, בדף הבית
        for q in main.find_all(["p", "blockquote"]):
            if not q.decomposed and "החזרת לי את האוויר" in q.get_text() and len(q.get_text(strip=True)) < 60:
                sib = q.find_next_sibling("p")
                if sib and re.search(r"לקוח", sib.get_text()) and len(sib.get_text()) < 160:
                    sib.decompose()
                q.decompose()
    if rel == "index.html":
        new = home_main(main)
    else:
        for x in main.select(".band .btns"):
            x.decompose()
        out, i = [], 0
        for child in list(main.children):
            if getattr(child, "name", None) is None:
                continue
            cls = child.get("class", [])
            if child.name == "section" and "hero" in cls and child.find("h1"):
                out.append(banner(child, rel))
            elif child.name == "section":
                html_ = section(child, i, rel)
                if html_:
                    out.append(html_)
                    i += 1
            elif child.get_text(strip=True) or child.name in ("script", "noscript", "div"):
                out.append(str(child))
        new = "".join(out)
    main.clear()
    main.append(BeautifulSoup(new, "html.parser"))
    return str(s)


# ---------- חזרות טקסט: אותה פסקה נשארת בדף אחד ----------
ORDER = ["index.html", "about.html", "method.html", "cure-teens.html", "adults.html", "programs.html", "faq.html", "contact.html", "app-today.html"]
KEEP = re.compile(r"לער״ן|למד״א|חירום|אינו פסיכותרפיה|לא פסיכותרפיה|תחליף לטיפול|אין הבטחה|עוצרים|קריי|מרכז")  # אזהרות, בטיחות ומיקום נשארים בכל דף


def norm(t):
    return re.sub(r"\W+", "", t)


def dedupe(root):
    pages = sorted(files(root), key=lambda x: (ORDER.index(x[1]) if x[1] in ORDER else len(ORDER), x[1]))
    seen = {}
    removed = 0
    for path, rel in pages:
        old = open(path, encoding="utf-8").read()
        s = BeautifulSoup(old, "html.parser")
        main = s.find("main")
        if not main or "tpl" not in s.body.get("class", []) or rel in ("privacy.html", "terms.html", "responsibility.html", "accessibility.html"):
            continue
        changed = False
        for el in main.find_all(["p", "li", "blockquote"]):
            if el.decomposed or el.find(["p", "li", "a", "input", "audio", "iframe"]) or el.find_parent(class_="faq") or el.find_parent(class_="fold"):
                continue
            t = el.get_text(" ", strip=True)
            k = norm(t)
            if len(k) < 45 or KEEP.search(t):
                continue
            if k in seen and seen[k] != rel:
                if os.environ.get("SHOWDUP"):
                    print(rel, "<-", seen[k], "|", t[:90])
                el.decompose()
                changed = True
                removed += 1
            else:
                seen[k] = rel
        if changed:
            for sec in main.find_all("section", class_="ftco-section"):
                h = sec.find("h2")
                if h and len(sec.get_text(strip=True)) == len(h.get_text(strip=True)) and not sec.select_one("img, form, audio, iframe, a"):
                    sec.decompose()
            open(path, "w", encoding="utf-8").write(str(s))
    return removed


def run(root):
    for path, rel in files(root):
        out = convert(open(path, encoding="utf-8").read(), rel)
        if out:
            open(path, "w", encoding="utf-8").write(out)
    print("חזרות שהוסרו:", dedupe(root))
    kety_layout(root)


# ---------- 29.12.2026: הערות קטי — תוכניות כקוביות, נושאים כמלבנים, שאלות ותשובות, להורים, אודות, כלים קוליים ----------
# תמונות אווירה (Unsplash, רישיון חופשי), מותאמות לנושא של כל תוכנית (קטי, 29.12)
U = "https://images.unsplash.com/photo-{}?w=800&h=500&fit=crop&auto=format&q=72"
CARD_IMG = {"/adults": U.format("1505762924203-b085ebd0c5ee"),            # אישה נשענת על דלת ומביטה החוצה
            "/teens": U.format("1774840966345-3d61b22c0cd0"),             # אמא ובת הולכות בחוף בשקיעה
            "/programs/anxiety": U.format("1439405326854-014607f694d7"),  # מים שקטים בשעת זהב
            "/programs/self-confidence": U.format("1613492636024-9430710a84d4"),  # צללית על סלע בשקיעה
            "/programs/fears": U.format("1530224264768-7ff8c1789d79"),    # קרני אור בין העצים
            "/procrastination": U.format("1688743477182-d8f5fdb98b76")}   # קפה ומחברת על שולחן
CARDS = [("/adults", "צעירים ומבוגרים", "חרדה, השוואה, מחשבות בלופ וקושי להחליט."),
         ("/teens", "נוער, עם ההורים כשותפים", "ליווי מגיל 11, בשפה ובקצב שמתאימים לגיל."),
         ("/programs/anxiety", "חרדה ורוגע", "לזהות מה מפעיל את הגוף, להרגיע ולהתקדם בצעדים קטנים."),
         ("/programs/self-confidence", "ביטחון עצמי ודימוי עצמי", "לעבוד על ביקורת עצמית והשוואה, ולבנות ביטחון שמחזיק."),
         ("/programs/fears", "פחדים", "לפרק פחד מסוים בצעדים מדורגים ולחזור לעשות את מה שנמנעתם ממנו."),
         ("/procrastination", "דחיינות", "להבין למה דוחים, ולבנות התחלה, התמדה וסיום של משימות.")]
FAQ_Q = {"איך בוחרים את הדרך המתאימה": "איך בוחרים את הדרך המתאימה?", "מה מקבלים בכל תוכנית": "מה מקבלים בכל תוכנית?",
         "מה משותף לכל התוכניות: שיטת CureMindset": "מה משותף לכל התוכניות?", "מה קורה בין המפגשים": "מה קורה בין המפגשים?",
         "למי התוכניות מתאימות, ולמי פחות": "למי התוכניות מתאימות, ולמי פחות?", "מודל המסלולים: אישי, דיגיטלי, ומה שביניהם": "מה ההבדל בין ליווי אישי, דיגיטלי ומשולב?",
         "מסגרת, מקומות ומחיר": "איפה נפגשים וכמה זה עולה?", "גבולות ברורים": "מה הליווי כולל, ומה לא?", "נושא נוסף: דחיינות": "אפשר לעבוד גם על דחיינות?"}
PARENTS = ('<section class="ftco-section"><div class="container"><div class="row justify-content-center"><div class="col-lg-9">'
           '<div class="heading-section text-center mb-4"><h2>מידע להורים</h2></div><div class="txt parents-note">'
           '<p>הליווי לנוער מתמקד במתבגר או במתבגרת עצמם ובכוחות שכבר קיימים בהם. ליווי קטינים נעשה בהסכמת הורה או אפוטרופוס, ולכן שיחת ההיכרות הראשונה היא עם ההורים: מכירים, שומעים מה רואים בבית ובבית הספר ומסבירים איך עובדים, בלי התחייבות להמשך. '
           'איך מציעים תמיכה למתבגר: להציע ולא להכריח, לדבר על מה שאפשר לקבל ולא על מה ש״לא בסדר״, ולהשאיר את ההחלטה אצלם. '
           'התהליך עצמו הוא מפגשים שבועיים עם תרגול קצר ביניהם, בקצב ובמשך שנקבעים יחד.</p></div></div></div></div></section>')
WHO = ('<p class="who-note"><b>למי הליווי מיועד:</b> בני נוער (ביטחון עצמי ותחושת ערך, עומס ודאגות, ויסות רגשי, הכנה למבחנים וביטחון בקשרים), '
       'צעירים (בהירות וכיוון בשלבי מעבר, קבלת החלטות, התארגנות, קשרים והתמודדות עם מתח) ומבוגרים (איזון רגשי, בהירות, ביטחון ומסוגלות, הרגלי חשיבה מקדמים ותקשורת). '
       'מתחילים תמיד ממה שחשוב לכם, ובשיחת ההיכרות בודקים יחד מה מתאים.</p>')


PRACTICES = [("תרגול בוקר בקולי", "פתיחת יום עם פחות מתח ויותר בהירות.", "#listen", "להאזנה", "anxiety-body-and-mind", "חרדה: מה קורה בגוף ובמוח"),
             ("תרגול מודרך", "כפתור חירום ותרגול להרגעת הגוף ברגע של עומס.", "/practice", "לתרגול", "emotional-anchor", "מה זה עוגן רגשי, ואיך בונים אחד"),
             ("עזרה ראשונה לחרדה", "תרגול מוקלט של שבע דקות לרגע שבו החרדה עולה.", "/first-aid", "לתרגול", "anxiety-at-night", "למה החרדה מתעוררת דווקא בלילה")]


def listen_card(src, links, text):
    return (f'<section class="ftco-section listen-sec" id="listen"><div class="container"><div class="listen-card"><div class="lc-text"><span class="lc-kicker">תרגולים בקולי</span>'
            f'<h2>להאזין לקטי</h2><p>{text}</p><div class="lc-links">{links}</div></div><div class="lc-player"><div class="lc-disc" aria-hidden="true"><span></span></div>'
            f'<audio controls preload="none" src="{src}" aria-label="תרגול בוקר בקולה של קטי"></audio></div></div></div></section>')


def _sec(s, h2t):
    for sec in s.find("main").find_all("section", recursive=False):
        h = sec.find("h2")
        if h and h.get_text(strip=True) == h2t:
            return sec
    return None


def _restripe(main):
    i = 0
    for sec in main.find_all("section", class_="ftco-section", recursive=False):
        if "listen-sec" in sec.get("class", []):
            continue
        cls = [c for c in sec["class"] if c != "bg-light"]
        sec["class"] = cls + (["bg-light"] if i % 2 else [])
        i += 1


def programs_layout(html):
    s = BeautifulSoup(html, "html.parser")
    main = s.find("main")
    if main.select_one(".prog-cards"):
        return None
    cards = "".join(f'<a class="prog-card" href="{u}"><img src="{CARD_IMG[u]}" alt="" loading="lazy" width="800" height="500"><span class="pc-body"><b>{t}</b><span>{d}</span><span class="pc-more">רוצה לקרוא עוד ←</span></span></a>' for u, t, d in CARDS)
    cards_sec = BeautifulSoup(f'<section class="ftco-section"><div class="container"><div class="heading-section text-center mb-4"><h2>התוכניות</h2></div><div class="prog-cards">{cards}</div></div></section>', "html.parser")
    topics = _sec(s, "נושאי תהליך מפורטים בתוך חמש התוכניות")
    if topics:
        folds = topics.select("details.fold")
        grid = s.new_tag("div", attrs={"class": "topic-tiles"})
        for d in folds:
            grid.append(d.extract())
        txt = topics.select_one(".txt")
        txt.clear()
        txt.append(BeautifulSoup('<p class="text-center">בתוך התהליך האישי העבודה מתמקדת באחד מהנושאים האלה, לפי מה שעולה בשיחת ההיכרות. לחיצה על נושא פותחת הסבר.</p>', "html.parser"))
        txt.append(grid)
        topics.find("h2").string = "הנושאים שעובדים עליהם"
        for col in topics.select(".col-lg-9"):
            col["class"] = ["col-lg-11"]
    faq_items = []
    for h2t, q in FAQ_Q.items():
        sec = _sec(s, h2t)
        if not sec:
            continue
        hs = sec.find(class_="heading-section")
        if hs:
            hs.decompose()
        col = sec.select_one(".col-lg-9, .col-lg-11") or sec
        faq_items.append(f'<details><summary>{q}</summary><div class="faq-a">{col.decode_contents()}</div></details>')
        sec.decompose()
    old_faq = _sec(s, "שאלות נפוצות על התוכניות")
    if old_faq:
        box = old_faq.select_one(".faq")
        box.insert(0, BeautifulSoup("".join(faq_items), "html.parser"))
    five = _sec(s, "חמש התוכניות")
    five.replace_with(cards_sec)
    for sec in main.find_all("section", recursive=False):
        h = sec.find("h2")
        if h and h.get_text(strip=True) == "הצעד הבא":
            sec.insert_before(BeautifulSoup(PARENTS, "html.parser"))
            break
    _restripe(main)
    return str(s)


def about_layout(html):
    s = BeautifulSoup(html, "html.parser")
    if s.select_one(".who-note"):
        return None
    h1 = s.select_one(".page-banner h1")
    h1.insert_before(BeautifulSoup('<p class="name-kicker">קטי שגב</p>', "html.parser"))
    sec = _sec(s, "למי הליווי שלי מתאים, ולמי לא")
    if sec:
        sec.find(class_="heading-section").insert_after(BeautifulSoup(WHO, "html.parser"))
    return str(s)


def tools_layout(html):
    s = BeautifulSoup(html, "html.parser")
    main = s.find("main")
    if main.select_one(".listen-card"):
        return None
    rec = _sec(s, "ההקלטות הקיימות בקולי")  # רשימת הקלטות בלי קישורים: לא מציגים מה שאי אפשר להאזין לו (קטי, 29.12)
    if rec:
        rec.decompose()
    demo, lis = _sec(s, "דוגמה להשמעה"), _sec(s, "להאזין לקטי")
    links = "".join(str(a) for a in lis.select(".listen a")) if lis else ""
    card = BeautifulSoup(listen_card("/audio/morning-meditation.m4a", links, "תרגול בוקר בקולי, אפשר ללחוץ ולהאזין עכשיו. עוד הקלטות ותכנים בערוצים שלי."), "html.parser")
    if lis:
        lis.replace_with(card)
    if demo:
        demo.decompose()
    for t in ("לתרגל עכשיו", "לקרוא עוד על הנושא"):
        x = _sec(s, t)
        if x:
            x.decompose()
    tiles = "".join(f'<div class="pr-tile"><b>{n}</b><span>{d}</span><a class="pr-go" href="{u}">{cta}</a><a class="pr-read" href="/articles/{a}">רוצה לקרוא עוד: {at}</a></div>' for n, d, u, cta, a, at in PRACTICES)
    end = BeautifulSoup(f'<section class="ftco-section"><div class="container"><div class="heading-section text-center mb-4"><h2>לתרגל, ולקרוא עוד</h2></div><div class="pr-tiles">{tiles}</div><p class="text-center mt-4"><a href="/articles">לכל המאמרים</a></p></div></section>', "html.parser")
    ls = s.select_one("section.listen-sec")
    if ls:
        ls.insert_after(end)
    else:
        main.append(end)
    _restripe(main)
    return str(s)


def kety_layout(root):
    for rel, fn in (("programs.html", programs_layout), ("about.html", about_layout), ("app-today.html", tools_layout)):
        path = os.path.join(root, rel)
        out = fn(open(path, encoding="utf-8").read())
        if out:
            open(path, "w", encoding="utf-8").write(out)
