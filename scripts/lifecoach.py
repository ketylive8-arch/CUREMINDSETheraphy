# -*- coding: utf-8 -*-
"""מבנה תבנית LifeCoach לכל הדפים. רץ בסוף build-site.py. לא משנה טקסט, רק מסדר אותו."""
import glob, os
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
ALT = {"kety-920": "קטי שגב בשיחה", "kety-about": "קטי שגב כותבת על לוח", "kety-digital": "קטי שגב",
       "brand-mind": "", "brand-transformation": ""}
ROTATE = ["kety-920", "brand-mind", "kety-about", "kety-digital"]


def photo_for(rel):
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


def arrange(html, rel):
    s = BeautifulSoup(html, "html.parser")
    body, main = s.body, s.find("main")
    if not body or not main or not s.select_one("header.hdr") or "lc" in body.get("class", []):
        return None
    add(body, "lc")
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
            links = [f.select(".fold-in > p > a:only-child") for f in folds]
            if len(folds) == 3 and all(links):
                grid = tag(s, "div", "cards")
                imgs = ["kety-920", "kety-about", "brand-mind"]
                for f, ln, im in zip(folds, links, imgs):
                    art = tag(s, "article")
                    art.append(tag(s, "img", src=f"/images/{im}.jpg", alt="", loading="lazy"))
                    box = tag(s, "div")
                    title = tag(s, "h3")
                    title.string = f.summary.get_text()
                    box.append(title)
                    a = ln[-1]
                    a.parent.extract()
                    add(a, "go")
                    f.summary.string = "לקרוא עוד"
                    box.append(f.extract())
                    box.append(a)
                    art.append(box)
                    grid.append(art)
                txt.append(grid)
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


def run(root):
    n = 0
    for pat in ("*.html", "programs/*.html", "articles/*.html"):
        for path in sorted(glob.glob(os.path.join(root, pat))):
            rel = os.path.relpath(path, root)
            out = arrange(open(path, encoding="utf-8").read(), rel)
            if out:
                open(path, "w", encoding="utf-8").write(out)
                n += 1
    return n
