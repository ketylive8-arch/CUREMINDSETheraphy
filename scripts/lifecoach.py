# -*- coding: utf-8 -*-
"""מבנה תבנית LifeCoach לכל הדפים. רץ בסוף build-site.py. לא משנה טקסט, רק מסדר אותו."""
import glob, json, os, re
import landing
from bs4 import BeautifulSoup

LEGAL = {"privacy.html", "terms.html", "accessibility.html", "responsibility.html"}
TOOLS = {"practice.html", "progress.html"}
PHOTOS = {  # דף: (תמונת פתיחה, תמונה לצד הטקסט הראשון)
    "index.html": ("kety-920", "brand-transformation"), "about.html": ("kety-920", "kety-about"),
    "method.html": ("brand-mind", "kety-about"), "adults.html": ("brand-mind", "kety-920"),
    "cure-teens.html": ("kety-about", "kety-920"), "contact.html": ("kety-920", "kety-digital"),
    "programs.html": ("kety-about", "brand-mind"), "parents.html": ("kety-920", None),
    "online.html": ("kety-digital", None), "app-today.html": ("kety-digital", None),
}
ALT = {"kety-folder": "קטי שגב עם מחברת עבודה", "kety-920": "קטי שגב בשיחה", "kety-about": "קטי שגב כותבת על לוח", "kety-digital": "קטי שגב",
       "brand-mind": "פנים רגועות מול איור של מוח זוהר", "brand-transformation": ""}
# הכותרות שקטי רוצה (25.12): אלה שהיו לפני חבילת התוכן. אין להחליף בלי בקשה שלה.
H1 = {
    "index.html": "יש דרך להתחיל מחדש. צעד אחד, בקצב שלך.",
    "about.html": "חיפשתי פתרון שנים. הוא היה במקום שלא חיפשתי.",
    "adults.html": '"הכל מסודר" — חוץ מהראש',
    "articles.html": "מאמרים",
    "contact.html": "בואו נדבר",
    "cure-teens.html": 'לא כל נער ש"בסדר" הוא באמת בסדר',
    "emotional-therapist-krayot.html": "מטפלת רגשית בקריות",
    "faq.html": "שאלות נפוצות",
    "first-aid.html": "עזרה ראשונה לחרדה",
    "method.html": "השיטה: CureMindset",
    "programs.html": "התוכניות",
    "programs/anxiety.html": "חרדה: ללמוד להרגיע את המערכת, ולהבין מה היא מנסה להגיד",
    "programs/fears.html": "פחדים: עולים בסולם צעד אחרי צעד, עד שהפחד לא מחליט במקומכם",
    "programs/self-confidence.html": "ביטחון עצמי: לזהות את המשפט שמנהל אותך, ולבחור אחר",
}
HOME_TITLE = "קטי שגב | חוסן רגשי וביטחון עצמי לבני נוער וצעירים"
BOOK = "https://calendly.com/ketysegev/meet-with-me"
ZOOM = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7a2 2 0 012-2h9a2 2 0 012 2v10a2 2 0 01-2 2H5a2 2 0 01-2-2zm14 3l4-2.5v9L17 14z"/></svg>'

ROTATE = ["kety-920", "brand-mind", "kety-about", "kety-digital"]


def photo_for(rel):
    slug = rel.split("/")[0]
    if slug in landing.BY:
        return (landing.BY[slug]["photo"], None)
    if rel in PHOTOS:
        return PHOTOS[rel]
    if "anxiety" in rel or "fear" in rel or "resilience" in rel:
        return ("brand-mind", None)
    return (ROTATE[sum(map(ord, rel)) % len(ROTATE)], None)


def tag(soup, name, cls=None, **attrs):
    t = soup.new_tag(name, attrs=attrs)
    if cls:
        t["class"] = cls.split()
    return t


def figure(soup, name):
    f = tag(soup, "figure")
    f.append(tag(soup, "img", src=f"/images/{name}.jpg", alt=ALT[name]))
    return f


def add(el, *cls):
    el["class"] = el.get("class", []) + [c for c in cls if c not in el.get("class", [])]


def one_button(s, main):
    """כפתור קביעה אחד באתר: פגישת זום בראש הדף. כל השאר יורד."""
    for a in main.find_all("a", class_="btn"):
        if "calendly.com" in a.get("href", "") or a.get("href") == "/contact":
            box = a.parent
            a.decompose()
            if "btns" in box.get("class", []) and not box.find(True):
                box.decompose()
    for x in s.select(".ftr .zoomBtn, .ftr .zoomNote"):
        x.decompose()
    for x in s.find_all("script", src="/booking-float.js"):
        x.decompose()
    top = s.select_one("header.hdr a.btn")
    if top:
        top.clear()
        top.append(BeautifulSoup(ZOOM, "html.parser"))
        top.append("פגישת זום חינם")
        top["href"] = BOOK
        add(top, "book")


def headlines(s, main, rel):
    h1 = main.find("h1")
    if rel in H1 and h1:
        h1.string = H1[rel]
    if rel == "index.html":
        s.title.string = HOME_TITLE
        for m in s.find_all("meta"):
            key = m.get("property") or m.get("name") or ""
            if key == "og:title":
                m["content"] = HOME_TITLE
            elif key.endswith("description"):
                m["content"] = m["content"].replace("ביטחון פנימי שמחזיר אותך לתנועה. ", "")


# תמונות לפי התוכן (קטי שלחה, 25.12). המפתח: מספר התמונה בדף.
TEENS = "curemindset-teens"
FOLDER = "kety-folder"
SWAP = {
    "about.html": {0: FOLDER}, "contact.html": {0: FOLDER}, "adults.html": {0: FOLDER},
    "emotional-therapist-krayot.html": {0: FOLDER}, "faq.html": {0: FOLDER}, "programs.html": {0: FOLDER},
    "programs/self-confidence.html": {0: FOLDER}, "articles/intro-call.html": {0: FOLDER},
    "articles/successful-outside-noisy-inside.html": {0: FOLDER},
    "cure-teens.html": {0: TEENS},
    **{f"articles/{n}.html": {0: TEENS} for n in (
        "teen-anger-outbursts", "teen-closed-door", "teen-emotional-resilience", "teen-exam-anxiety",
        "teen-social-anxiety-parent-guide", "emotional-therapist-teens-krayot")},
}
NEW_ALT = {"kety-folder": "קטי שגב עם מחברת עבודה", FOLDER: "קטי שגב עם מחברת עבודה", TEENS: "איור של בני נוער בלמידה, עם הלוגו Curemindset By Kety Segev"}


def swap_photos(path, rel):
    if rel not in SWAP:
        return
    old = open(path, encoding="utf-8").read()
    s = BeautifulSoup(old, "html.parser")
    imgs = s.find("main").find_all("img")
    for i, name in SWAP[rel].items():
        img = imgs[i]
        img["src"], img["alt"] = f"/images/{name}.jpg", NEW_ALT[name]
        fig = img.find_parent("figure")
        if name == TEENS and fig:  # איור: מוצג שלם, בלי חיתוך
            add(fig, "art")
    if str(s) != old:
        open(path, "w", encoding="utf-8").write(str(s))


# הנחיית קטי 25.12: הרקע והביוגרפיה שלה בדף "אודות" בלבד.
BIO = re.compile(r"^אני קטי שגב|NLP Master|Tony Robbins|^ההכשרות נתנו")
BIO_HEAD = re.compile(r"הסמכות שמאחורי|^מי את, קטי שגב|ההכשרות שלך")
BIO_TAILS = [", בהובלת קטי שגב, מנטורית לריפוי רגשי NLP ומפתחת CureMindset", "שפיתחה קטי שגב, מנטורית לריפוי רגשי NLP"]
NO_BIO_PAGES = {"about.html", "terms.html", "privacy.html"}


def about_only(path, rel):
    if rel in NO_BIO_PAGES:
        return
    old = open(path, encoding="utf-8").read()
    s = BeautifulSoup(old, "html.parser")
    main = s.find("main")
    for h in main.find_all(["summary", "h3"]):
        if BIO_HEAD.search(h.get_text(strip=True)):
            (h.parent if h.name == "summary" else h).decompose()
    for el in main.find_all(["p", "li"]):
        before = el.decode_contents()
        text = before
        for t in BIO_TAILS:
            text = text.replace(t, "שפיתחה קטי שגב" if t.startswith("שפיתחה") else "")
        parts = [x for x in re.split(r"(?<=[.!?])\s+", text.strip())
                 if not BIO.search(re.sub(r"<[^>]+>", "", x).strip())]
        new = " ".join(parts)
        if new != before.strip():
            el.clear()
            el.append(BeautifulSoup(new, "html.parser"))
            if not el.get_text(strip=True):
                el.decompose()
    for p in s.select("footer.ftr p"):
        for node in p.find_all(string=lambda t: "שיטה שנבנתה מניסיון אישי." in t):
            node.replace_with(node.replace(" שיטה שנבנתה מניסיון אישי.", ""))
    for sc in s.find_all("script", type="application/ld+json"):
        data = json.loads(sc.string)
        if data.get("@type") == "FAQPage":
            data["mainEntity"] = [q for q in data["mainEntity"] if not BIO_HEAD.search(q["name"])]
            sc.string = json.dumps(data, ensure_ascii=False)
    if str(s) != old:
        open(path, "w", encoding="utf-8").write(str(s))


def local_seo(path, rel):
    """קישורים לדפי הביטויים בתחתית כל דף, וכותרות טאב לדפים הקיימים."""
    old = open(path, encoding="utf-8").read()
    s = BeautifulSoup(old, "html.parser")
    for a in s.select('a[href="/emotional-therapist-krayot"]'):
        a["href"] = landing.path_of("טיפול-רגשי-בקריות")
    cols = s.select("footer.ftr .cols > div")
    if len(cols) >= 2 and not s.select_one(".local-links"):
        box = tag(s, "p", "local-links")
        for i, p in enumerate(landing.P):
            if i:
                box.append(" · ")
            a = tag(s, "a", href=landing.path_of(p["slug"]))
            a.string = p["label"]
            box.append(a)
        cols[1].append(box)
    if rel in landing.EXISTING:
        title, desc = landing.EXISTING[rel]
        s.title.string = title
        for m in s.find_all("meta"):
            key = m.get("property") or m.get("name") or ""
            if key in ("description", "og:description"):
                m["content"] = desc
            elif key == "og:title":
                m["content"] = title
        if rel == "index.html" and not s.find("script", id="ld-business"):
            sc = tag(s, "script", type="application/ld+json", id="ld-business")
            sc.string = json.dumps(landing.BUSINESS, ensure_ascii=False)
            s.head.append(sc)
    if str(s) != old:
        open(path, "w", encoding="utf-8").write(str(s))


def arrange(html, rel):
    s = BeautifulSoup(html, "html.parser")
    body, main = s.body, s.find("main")
    if not body or not main or not s.select_one("header.hdr") or "lc" in body.get("class", []):
        return None
    add(body, "lc")
    one_button(s, main)
    no_call_pitch(s, main)
    headlines(s, main, rel)
    for x in main.select(".crumbs"):
        for t in x.find_all(string=lambda t: "←" in t):
            t.replace_with(t.replace("←", "/"))
    for a in main.find_all("a"):  # בלי חצים בקישורים
        if a.string and a.string.strip().endswith("←"):
            a.string = a.string.strip().rstrip("← ")
    if rel in TOOLS:
        return str(s)
    hero = main.find("section", class_="hero", recursive=False)
    used = None
    if hero is not None:
        wrap = hero.find("div", class_="wrap")
        if rel in LEGAL:
            add(hero, "plain")
        else:
            first, used = photo_for(rel)
            if "photo" not in hero.get("class", []):
                if "hero-in" not in wrap.get("class", []):
                    col = tag(s, "div")
                    for c in list(wrap.contents):
                        col.append(c.extract())
                    wrap.append(col)
                    add(wrap, "hero-in")
                wrap.append(figure(s, first))
                add(hero, "photo")
            h1 = wrap.find("h1")
            col = h1.parent
            paras = [p for p in col.find_all("p", recursive=False)
                     if not set(p.get("class", [])) & {"byline", "crumbs"} and p.find_previous("h1") is not None]
            if len(paras) > 1:  # בפתיחה נשארים כותרת, משפט אחד וכפתור
                strip = tag(s, "section", "sec strip")
                sw = tag(s, "div", "wrap")
                for p in paras[1:]:
                    sw.append(p.extract())
                strip.append(sw)
                hero.insert_after(strip)
    secs = [x for x in main.find_all("section", class_="sec", recursive=False) if "strip" not in x.get("class", [])]
    media_done = used is None
    for i, sec in enumerate(secs):
        if i % 2:
            add(sec, "g")
        wrap = sec.find("div", class_="wrap", recursive=False)
        if wrap is None or "art" in sec.get("class", []):
            continue
        h2 = wrap.find("h2", recursive=False)
        txt = wrap.find("div", class_="txt", recursive=False) or wrap
        folds = txt.find_all("details", class_="fold", recursive=False)
        if wrap.select_one(".faq") or len(folds) > 4:
            add(sec, "narrow")
            continue
        if 2 <= len(folds) <= 4:
            if all(f.select(".fold-in > p > a:only-child") for f in folds):
                add(sec, "narrow")  # רשימה נקייה, בלי כרטיסים
            else:
                names = " ".join(f.summary.get_text() for f in folds)
                seq = any(w in names for w in ("שלב", "ראשון", "Clarity")) and not any(c.isdigit() for c in names.split("דקות")[0])
                grid = tag(s, "div", f"cols-grid n{len(folds)}" + (" num" if seq else ""))
                folds[0].insert_before(grid)
                for f in folds:
                    grid.append(f.extract())
            continue
        if wrap.select_one(".pq") and len(wrap.get_text()) < 700:
            add(sec, "narrow", "quote-sec")
            continue
        if wrap.select_one(".reads, form, .filterbar, table, .video-embed, .calendly-inline-widget, #practice, audio"):
            continue
        if i == len(secs) - 1 and wrap.select_one(".btn"):
            add(sec, "cta")
            continue
        if h2 is None:
            add(sec, "narrow")
            continue
        length = len(txt.get_text())
        if not media_done and length > 500:
            box = tag(s, "div")
            for c in list(wrap.contents):
                box.append(c.extract())
            wrap.append(figure(s, used))
            wrap.append(box)
            add(sec, "media")
            media_done = True
        elif length > 350:
            if txt is wrap:
                txt = tag(s, "div", "txt")
                for c in list(wrap.contents):
                    if c is not h2:
                        txt.append(c.extract())
                wrap.append(txt)
            add(sec, "split")
        else:
            add(sec, "narrow")
    return str(s)


# הנחיית קטי 25.12: להוריד את המשפטים על "שיחה של 20 דקות" ועל לחיצה על כפתור. רק אותם.
CALL = re.compile(r"20 דקות|אחרי הלחיצה|לוחץ על הכפתור|לחיצה על הכפתור|בלחיצה אחת")
KEEP = re.compile(r"מחיר|מספר המפגשים|המסלול נקבע|עם ההורים")  # משפטים עם מידע: מוריד רק את "20 דקות"
MINUTES = [(r"\s*וייעוץ ראשון של 20 דקות", " וייעוץ ראשון"), (r",? ואורכה 20 דקות", ""), (r"\s+(קצרה )?של 20 דקות", "")]


def clean(markup):
    """מסיר משפטים על השיחה מתוך טקסט או HTML של פסקה."""
    if not CALL.search(markup):
        return markup
    out = []
    for part in re.split(r"(?<=[.!?])\s+", markup.strip()):
        plain = re.sub(r"<[^>]+>", "", part)
        if CALL.search(plain):
            if not KEEP.search(plain):
                continue
            for x, y in MINUTES:
                part = re.sub(x, y, part)
        out.append(part)
    return " ".join(out)


def no_call_pitch(s, main):
    for d in main.find_all("details"):
        if d.summary and CALL.search(d.summary.get_text()):
            d.decompose()
    for h in main.find_all(["h2", "h3"]):
        if h.string and "20 דקות" in h.string:
            h.string = re.sub(r"\s+(קצרה )?של 20 דקות", "", h.string)
    for x in main.select("section.band"):
        if CALL.search(x.get_text()):
            x.decompose()
    for el in main.find_all(["p", "li", "span"]):
        if el.decomposed or el.find(["p", "li", "ul", "details", "input", "span"]):
            continue
        old = el.decode_contents()
        new = clean(old)
        if new != old:
            el.clear()
            el.append(BeautifulSoup(new, "html.parser"))
            if not el.get_text(strip=True):
                el.decompose()
    for sec in main.find_all("section", class_="sec"):  # כותרת שנשארה בלי תוכן
        h2 = sec.find("h2")
        if h2 and len(sec.get_text(strip=True)) == len(h2.get_text(strip=True)) and not sec.select_one("form, img, iframe, audio"):
            sec.decompose()
    for m in s.find_all("meta"):
        if m.get("content") and (m.get("property") or m.get("name") or "").endswith(("description", "title")):
            m["content"] = clean(m["content"])
    if s.title and s.title.string:
        for x, y in MINUTES:
            s.title.string = re.sub(x, y, s.title.string)
    for sc in s.find_all("script", type="application/ld+json"):
        data = json.loads(sc.string)
        if data.get("@type") == "FAQPage":
            data["mainEntity"] = [q for q in data["mainEntity"] if not CALL.search(q["name"])]
            for q in data["mainEntity"]:
                q["acceptedAnswer"]["text"] = clean(q["acceptedAnswer"]["text"])
        elif data.get("@type") == "BreadcrumbList":
            for it in data["itemListElement"]:
                for x, y in MINUTES:
                    it["name"] = re.sub(x, y, it["name"])
        elif "description" in data:
            data["description"] = clean(data["description"])
        sc.string = json.dumps(data, ensure_ascii=False)


def run(root):
    n = 0
    for pat in ("*.html", "programs/*.html", "articles/*.html", "*/index.html"):
        for path in sorted(glob.glob(os.path.join(root, pat))):
            rel = os.path.relpath(path, root)
            out = arrange(open(path, encoding="utf-8").read(), rel)
            if out:
                open(path, "w", encoding="utf-8").write(out)
                n += 1
            if "header class=\"hdr\"" in open(path, encoding="utf-8").read():
                swap_photos(path, rel)
                about_only(path, rel)
                local_seo(path, rel)
    return n
