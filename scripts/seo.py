# -*- coding: utf-8 -*-
"""SEO ומנועי AI (הנחיית קטי 25.12: בודקים בכל שינוי). רץ בסוף build-site.py ונכשל אם יש תקלה."""
import glob, html, json, os, re

SITE = "https://www.ketysegev.com"
AI_BOTS = ["GPTBot", "ClaudeBot", "PerplexityBot", "Google-Extended"]
MAX_DESC = 200  # התיאורים במדריך 29.12 מועתקים כלשונם
MAX_LOCAL_TITLE = 60


def pages(root):
    for pat in ("*.html", "programs/*.html", "articles/*.html", "*/index.html"):
        for path in sorted(glob.glob(os.path.join(root, pat))):
            h = open(path, encoding="utf-8").read()
            if re.search(r'class="(tplhdr|hdr)"|class="cmphdr ', h) and not re.search(r'name="robots"[^>]*noindex|content="noindex[^>]*name="robots"', h):
                yield path, os.path.relpath(path, root), h


def attr(h, key):
    for tag in re.findall(r"<meta\b[^>]*>", h):
        if re.search(rf'(?:name|property)="{key}"', tag):
            m = re.search(r'content="([^"]*)"', tag)
            return html.unescape(m.group(1)) if m else ""
    return ""


def shorten(text):
    if len(text) <= MAX_DESC:
        return text
    out = ""
    for part in re.split(r"(?<=[.!?])\s+", text):
        if len(out) + len(part) + 1 > MAX_DESC:
            break
        out = (out + " " + part).strip()
    if len(out) < 70:
        out = text[:MAX_DESC].rsplit(",", 1)[0].rstrip(" ,:;·-") + "."
    return out


def trim_descriptions(root):
    for path, _, h in list(pages(root)):
        def fix(m):
            tag = m.group(0)
            if not re.search(r'(?:name|property)="(?:og:)?description"', tag):
                return tag
            return re.sub(r'content="([^"]*)"', lambda c: 'content="%s"' % html.escape(shorten(html.unescape(c.group(1)))), tag)
        new = re.sub(r"<meta\b[^>]*>", fix, h)
        if new != h:
            open(path, "w", encoding="utf-8").write(new)


def url_of(rel, h):
    m = re.search(r'<link[^>]*href="' + re.escape(SITE) + r'([^"]*)"[^>]*rel="canonical"|<link[^>]*rel="canonical"[^>]*href="' + re.escape(SITE) + r'([^"]*)"', h)
    if m:
        return (m.group(1) if m.group(1) is not None else m.group(2)) or "/"
    return "/" if rel == "index.html" else "/" + rel[:-5]


def llms(root):
    path = os.path.join(root, "llms.txt")
    t = open(path, encoding="utf-8").read()
    for a, b in (("(מטפלת רגשית, Master NLP, חיפה)", "(מנטורית לריפוי רגשי NLP)"), ("לנוער (13+)", "לנוער מגיל 11")):
        t = t.replace(a, b)
    sm = open(os.path.join(root, "sitemap.xml"), encoding="utf-8").read()
    listed = []
    for _, rel, h in pages(root):
        u = url_of(rel, h)
        if f"<loc>{SITE}{u}</loc>" not in sm:
            continue
        title = html.unescape(re.search(r"<title>(.*?)</title>", h, re.S).group(1)).split(" | ")[0].strip()
        listed.append((u.startswith("/articles/"), u != "/", u, f"- [{title}]({SITE}{u}): {attr(h, 'description')}"))
    body = "## עמודים מרכזיים\n" + "\n".join(x[3] for x in sorted(listed) if not x[0]) + "\n\n## מאמרים\n" + "\n".join(x[3] for x in sorted(listed) if x[0]) + "\n\n"
    t = re.sub(r"## עמודים מרכזיים.*?(?=## הבהרה)", lambda m: body, t, flags=re.S)
    open(path, "w", encoding="utf-8").write(t)


def check(root):
    bad, titles, descs = [], {}, {}
    sm = open(os.path.join(root, "sitemap.xml"), encoding="utf-8").read()
    robots = open(os.path.join(root, "robots.txt"), encoding="utf-8").read()
    for _, rel, h in pages(root):
        title = re.search(r"<title>(.*?)</title>", h, re.S)
        d = attr(h, "description")
        if not title or not title.group(1).strip():
            bad.append(f"{rel}: חסרה כותרת טאב")
        else:
            titles.setdefault(title.group(1), []).append(rel)
        if not d:
            bad.append(f"{rel}: חסר תיאור")
        elif len(d) > MAX_DESC + 1:
            bad.append(f"{rel}: תיאור ארוך ({len(d)})")
        descs.setdefault(d, []).append(rel)
        if rel.endswith("-בקריות/index.html") and (len(title.group(1)) > MAX_LOCAL_TITLE or len(d) > 155):
            bad.append(f"{rel}: כותרת או תיאור ארוכים")
        if len(re.findall(r"<h1\b", h)) != 1:
            bad.append(f"{rel}: צריך H1 אחד")
        if not re.search(r'rel="canonical"', h):
            bad.append(f"{rel}: חסר canonical")
        if f"<loc>{SITE}{url_of(rel, h)}</loc>" not in sm:
            bad.append(f"{rel}: חסר במפת האתר")
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
            try:
                json.loads(block)
            except ValueError:
                bad.append(f"{rel}: נתונים מובנים שבורים")
    bad += [f"כותרת כפולה: {v}" for v in titles.values() if len(v) > 1]
    bad += [f"תיאור כפול: {v}" for v in descs.values() if len(v) > 1]
    bad += [f"robots.txt: {b} לא מופיע" for b in AI_BOTS if b not in robots]
    return bad


def run(root):
    trim_descriptions(root)
    llms(root)
    bad = check(root)
    print("בדיקת SEO: תקין" if not bad else "בדיקת SEO נכשלה:\n" + "\n".join(bad))
    if bad:
        raise SystemExit(1)
