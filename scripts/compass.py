# -*- coding: utf-8 -*-
"""האתר על טמפלייט Compass (MIT, Freeframe): בחירת קטי 1.1.2027. רץ אחרי pages2912.
לא כותב תוכן: לוקח את התוכן של כל דף ושם אותו במרכיבים של הטמפלייט."""
import glob, html, os, re, shutil
from bs4 import BeautifulSoup

V = "20270101c"
CAL = "https://calendly.com/ketysegev/meet-with-me"
CTA = "לקבוע שיחת היכרות של 20 דקות"
NAV = [("/about", "אודות"), ("/programs", "תוכניות"), ("/method", "CureMindset"), ("/today", "הכלים הדיגיטליים"), ("/articles", "מאמרים"), ("/contact", "יצירת קשר")]
PAGES = ("*.html", "programs/*.html", "articles/*.html", "*/index.html")
SKIP = ("tpl/", "dental/", "team/", "content/", "compass/", ".claude/")
PRE = "content/pre-compass"


def restore(root):
    """לפני בנייה: מחזירים את הדפים לגרסה שלפני הטמפלייט, כדי ששלבי הבנייה ירוצו עליהם שוב."""
    base = os.path.join(root, PRE)
    for path in glob.glob(os.path.join(base, "**/*.html"), recursive=True):
        shutil.copyfile(path, os.path.join(root, os.path.relpath(path, base)))


def svg(d):
    return f'<svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{d}</svg>'


ICONS = [(svg('<circle cx="12" cy="12" r="9"/><path d="m15 9-2 5-4 1 2-5z"/>'), "bg-dusk-50 text-dusk-700"),
         (svg('<path d="M12 21V10"/><path d="M12 10C12 6 9 4 5 4c0 4 3 6 7 6Zm0 2c0-3 2-5 7-5 0 3-3 5-7 5Z"/>'), "bg-marigold-100 text-marigold-700"),
         (svg('<path d="M3 17c3 0 3-10 7-10s3 10 7 10c2 0 3-2 4-4"/>'), "bg-clay-100 text-clay-700"),
         (svg('<path d="M12 3v3M12 18v3M3 12h3M18 12h3"/><circle cx="12" cy="12" r="4"/>'), "bg-linen-100 text-stone-700")]
DOTS = ["bg-dusk-800 text-white", "bg-marigold-300 text-dusk-950", "bg-clay-200 text-clay-700", "border border-dusk-800 text-dusk-800"]


def inner(el):
    return el.decode_contents().strip() if el else ""


def btn(href, cls="btn btn-primary btn-lg"):
    ext = ' target="_blank" rel="noopener"' if href.startswith("http") else ""
    return f'<a class="{cls} cta" href="{href}"{ext}>{CTA}</a>'


def header(cur):
    items = "".join(f'<li><a class="nav-link" href="{h}"{" aria-current=\"page\"" if h == cur else ""}>{t}</a></li>' for h, t in NAV)
    mob = "".join(f'<li><a class="mobile-link" href="{h}"{" aria-current=\"page\"" if h == cur else ""}>{t}</a></li>' for h, t in [("/", "בית")] + NAV)
    return f'''<header class="cmphdr sticky top-0 z-50 border-b border-transparent bg-ivory/90 backdrop-blur-md transition duration-300 [&.is-scrolled]:border-linen-200" id="site-header">
<div class="container-x flex h-[4.75rem] items-center gap-4"><a class="flex items-center gap-3 rounded-full" href="/" aria-label="CureMindset, לדף הבית"><img class="cmp-logo" src="/images/logo.png" alt="CureMindset By Kety Segev" width="58" height="58"><span class="leading-none"><span class="block font-serif text-[1.6rem] text-dusk-950">קטי שגב</span></span></a>
<nav aria-label="ניווט ראשי" class="ml-auto hidden lg:block"><ul class="flex items-center gap-0.5 xl:gap-1">{items}</ul></nav>
<div class="ml-auto flex items-center gap-2 lg:ml-3"><button aria-controls="mobile-menu" aria-expanded="false" aria-label="תפריט" class="grid size-11 place-items-center rounded-full border border-linen-300 text-dusk-900 transition hover:bg-white lg:hidden" id="menu-button" type="button"><span data-icon-open="">{svg('<path d="M4 7h16M4 12h16M4 17h16"/>')}</span><span class="hidden" data-icon-close="">{svg('<path d="M6 6l12 12M18 6 6 18"/>')}</span></button></div></div>
<nav aria-label="ניווט בנייד" class="hidden max-h-[calc(100dvh-4.75rem)] overflow-y-auto border-t border-linen-200 bg-ivory lg:hidden" id="mobile-menu"><ul class="container-x pt-2 pb-8">{mob}</ul></nav></header>'''


SOCIAL = [("https://www.youtube.com/@ketynlplive", "יוטיוב"), ("https://open.spotify.com/episode/3XMpL3GBhi9YQ2FVIZNXd3", "ספוטיפיי"),
          ("https://instagram.com/kety_nlp", "אינסטגרם"), ("https://www.facebook.com/Ketyse", "פייסבוק"), ("https://wa.me/972543032349", "וואטסאפ")]


def footer(old):
    """התחתית של הטמפלייט, עם אותם קישורים שהיו בתחתית הקודמת."""
    social, local, legal, bound = [], [], [], ""
    if old:
        ps = old.find_all("p")
        for p in ps:
            links = p.find_all("a")
            if p.get("class") == ["local-links"]:
                local = links
            elif links and any("youtube" in a.get("href", "") for a in links):
                social = links
            elif any(a.get("href") in ("/faq", "/privacy") for a in links):
                legal = links
            elif "לא טיפול" in p.get_text():
                bound = p.get_text(" ", strip=True)
    social = social or [BeautifulSoup(f'<a href="{u}">{t}</a>', "html.parser").a for u, t in SOCIAL]
    legal = [a for a in legal if a["href"] not in [h for h, _ in NAV]]
    li = lambda xs: "".join(f'<li><a class="text-dusk-100 underline-offset-4 transition hover:text-white hover:underline" href="{a["href"]}"{" target=\"_blank\" rel=\"noopener\"" if a["href"].startswith("http") else ""}>{a.get_text(strip=True)}</a></li>' for a in xs)
    col = lambda t, body: f'<div><h2 class="text-xs font-semibold text-marigold-300">{t}</h2><ul class="mt-5 space-y-3">{body}</ul></div>'
    note = f'<p class="mt-4 max-w-sm text-sm leading-relaxed">{bound}</p>' if bound else ""
    return f'''<footer class="on-dark relative overflow-hidden bg-dusk-950 text-dusk-200"><div class="container-x grid grid-cols-2 gap-x-6 gap-y-12 pt-20 pb-14 lg:grid-cols-[1.6fr_1fr_1fr_1.3fr]">
<div class="col-span-2 lg:col-span-1"><a class="inline-flex items-center gap-3 rounded-full" href="/"><span class="font-serif text-3xl text-white">קטי שגב · CureMindset</span></a><p class="mt-5 max-w-sm leading-relaxed">מרכז דיאלוג, קק״ל 5, קריית מוצקין, ובזום.</p><p class="mt-2"><a class="text-white" href="tel:0543032349">054-3032349</a></p>{note}</div>
{col("בקריות ובחיפה", li(local))}{col("באתר", "".join(f'<li><a class="text-dusk-100 underline-offset-4 hover:underline" href="{h}">{t}</a></li>' for h, t in NAV) + li(legal))}{col("ברשתות", li(social))}</div>
<div class="container-x pb-8 text-sm">© 2027 CureMindset</div></footer>'''


def eyebrow_head(h2, center=False):
    c = " text-center mx-auto" if center else ""
    return f'<h2 class="display reveal{c} text-4xl leading-[1.08] text-dusk-950 sm:text-5xl">{h2}</h2>' if h2 else ""


def band(body, i, extra=""):
    bg = " bg-linen-50" if i % 2 else ""
    return f'<section class="py-24 sm:py-32{bg}{extra}"><div class="container-x">{body}</div></section>'


def cards(cols):
    n = len(cols.find_all("div", recursive=False))
    grid = {2: "sm:grid-cols-2", 3: "lg:grid-cols-3"}.get(n, "sm:grid-cols-2 lg:grid-cols-4")
    out = ""
    for k, d in enumerate(cols.find_all("div", recursive=False)):
        icon, tone = ICONS[k % len(ICONS)]
        out += (f'<li class="card reveal group relative flex flex-col p-7 transition duration-300 hover:-translate-y-1"><span class="grid size-14 place-items-center rounded-2xl {tone}">{icon}</span>'
                f'<h3 class="mt-7 font-serif text-2xl text-dusk-950">{inner(d.find("h3"))}</h3><p class="mt-3 flex-1 leading-relaxed text-stone-700">{inner(d.find("p"))}</p></li>')
    return f'<ul class="mt-16 grid gap-5 {grid}">{out}</ul>'


def method_list(ol, h2, extra):
    out = ""
    for k, li in enumerate(ol.find_all("li", recursive=False)):
        h3 = li.find("h3").extract()
        out += (f'<li class="card reveal flex gap-5 p-6 sm:gap-6 sm:p-8"><span aria-hidden="true" class="grid size-12 shrink-0 place-items-center rounded-full sm:size-14 {DOTS[k % 4]} font-serif text-2xl">{k + 1}</span>'
                f'<div><h3 class="font-serif text-2xl text-dusk-950">{inner(h3)}</h3><div class="mt-2 leading-relaxed text-stone-700">{inner(li)}</div></div></li>')
    return f'<div class="grid gap-14 lg:grid-cols-[0.9fr_1.1fr] lg:gap-20"><div class="lg:sticky lg:top-32 lg:self-start">{eyebrow_head(h2)}<div class="lede mt-6">{extra}</div></div><ol class="relative space-y-4">{out}</ol></div>'


def faq_list(items):
    return '<div class="cmp-faq mx-auto mt-12 max-w-3xl space-y-4">' + "".join(
        f'<details class="card reveal p-6"><summary class="font-serif text-xl text-dusk-950">{inner(d.find("summary"))}</summary><div class="cmp-prose text-stone-700">{"".join(str(x) for x in d.children if getattr(x, "name", None) != "summary")}</div></details>'
        for d in items) + "</div>"


def programs_grid(box):
    out = ""
    for a in box.select("a.prog-card"):
        img = a.find("img")
        out += (f'<article class="card reveal flex flex-col items-center p-8 text-center sm:p-9"><img class="cmp-circle" src="{img["src"]}" alt="" loading="lazy" width="400" height="400">'
                f'<h3 class="mt-8 font-serif text-3xl text-dusk-950">{a.find("b").get_text()}</h3><p class="mt-3 flex-1 leading-relaxed text-stone-700">{a.select_one(".pc-body > span").get_text()}</p>'
                f'<a class="btn btn-outline mt-6" href="{a["href"]}">{a.find("b").get_text()}</a></article>')
    return f'<div class="mt-14 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">{out}</div>'


def block(sec, i):
    """מקטע אחד של התוכן אל מרכיב מתאים בטמפלייט."""
    for x in sec.select("figure:empty"):
        x.decompose()
    if "quote-sec" in sec.get("class", []):
        q, p = sec.find("blockquote"), sec.find_all("p")
        note = p[-1].get_text(strip=True) if p else ""
        return band(f'<figure class="card reveal mx-auto flex max-w-2xl flex-col p-8 text-center"><blockquote class="font-serif text-3xl leading-snug text-dusk-950"><p>{q.get_text(strip=True)}</p></blockquote><figcaption class="mt-6 border-t border-linen-200 pt-5 text-stone-600">{note}</figcaption></figure>', i)
    head = sec.select_one(".heading-section h2") or sec.find("h2")
    h2 = inner(head)
    if head:
        (head.find_parent(class_="heading-section") or head).extract()
    root = sec.select_one(".col-lg-8, .col-lg-9, .col-lg-11, .col-md-9, .col-md-8") or sec.select_one(".container") or sec
    cure = root.select_one("ol.cure")
    if cure:
        cure.extract()
        return band(method_list(cure, h2, inner(root)), i)
    cols = root.select_one("div.cols")
    if cols:
        cols.extract()
        rest = inner(root)
        tail = f'<div class="cmp-prose mx-auto mt-10 max-w-2xl text-center text-stone-700">{rest}</div>' if rest else ""
        return band(eyebrow_head(h2, True) + cards(cols) + tail, i)
    prog = root.select_one(".prog-cards")
    if prog:
        prog.extract()
        rest = inner(root)
        tail = f'<div class="cmp-prose mt-10 text-center">{rest}</div>' if rest else ""
        return band(eyebrow_head(h2, True) + programs_grid(prog) + tail, i)
    faq = root.select_one(".faq")
    if faq:
        items = faq.find_all("details")
        faq.extract()
        rest = inner(root)
        pre = f'<div class="cmp-prose mx-auto mt-8 max-w-2xl text-stone-700">{rest}</div>' if rest else ""
        return band(eyebrow_head(h2, True) + pre + faq_list(items), i)
    body = inner(root)
    wide = "max-w-5xl" if root.select_one("table, .pg, #practice, .topic-tiles, .pr-tiles, .listen-card") else "max-w-[44rem]"
    return band(f'<div class="mx-auto {wide}">{eyebrow_head(h2, True)}<div class="cmp-prose mt-8 text-lg leading-[1.8] text-stone-700">{body}</div></div>', i)


def hero(el, extra_cls=""):
    """כותרת הדף (או הפתיח של הבית) במבנה ה-hero של הטמפלייט."""
    h1 = el.find("h1")
    home = "hero-wrap" in el.get("class", [])
    img, alt, art = None, "קטי שגב, מייסדת CureMindset", ""
    if home:
        img = "/images/kety-folder.jpg"
    else:
        i = el.find("img")
        if i:
            img, alt = i["src"], i.get("alt") or alt
            art = " art" if "curemindset-teens" in img else ""
            (i.find_parent(class_=re.compile("col-md-5")) or i).extract()
    col = h1.find_parent(class_=re.compile(r"col-|^text$")) or h1.parent
    crumbs = col.select_one(".crumbs")
    crumbs = str(crumbs.extract()) if crumbs else ""
    cta_p = col.select_one(".cta-wrap")
    cta_html = ""
    if cta_p:
        cta_html = f'<div class="reveal reveal-delay-3 mt-9 flex flex-wrap items-center gap-3">{btn(cta_p.find("a")["href"])}</div>'
        cta_p.extract()
    under = col.select_one("p.under")
    under_html = f'<p class="reveal mt-5 max-w-xl text-sm text-stone-600">{under.get_text(strip=True)}</p>' if under else ""
    if under:
        under.extract()
    title = inner(h1)
    h1.extract()
    for x in col.find_all("h2"):
        x.extract()
    lede = "".join(f'<p class="lede reveal reveal-delay-2 mt-7 max-w-xl">{inner(p)}</p>' for p in col.find_all("p", recursive=False))
    for p in col.find_all("p", recursive=False):
        p.extract()
    rest = inner(col)
    rest = f'<div class="cmp-prose mt-6 max-w-xl">{rest}</div>' if rest else ""
    size = "text-[2.85rem] leading-[1.04] sm:text-6xl lg:text-[4.35rem]" if home else "text-[2.6rem] leading-[1.06] sm:text-6xl"
    text = f'<div>{crumbs}<h1 class="display reveal mt-2 {size} text-dusk-950">{title}</h1>{lede}{cta_html}{under_html}{rest}</div>'
    paper = '<div aria-hidden="true" class="paper-grain pointer-events-none absolute inset-0"></div>'
    if img:
        return (f'<section class="relative overflow-hidden">{paper}<div class="container-x relative grid items-center gap-14 pt-10 pb-16 sm:pt-14 lg:grid-cols-[1.12fr_0.88fr] lg:gap-10 lg:pb-24">{text}'
                f'<div class="relative mx-auto w-full max-w-[25rem]"><img class="cmp-photo{art} reveal" src="{img}" alt="{alt}" fetchpriority="high"></div></div></section>')
    return f'<section class="relative overflow-hidden">{paper}<div class="container-x relative max-w-4xl pt-12 pb-12 text-center sm:pt-16 [&_.cta]:mx-auto">{text.replace("max-w-xl", "mx-auto max-w-2xl").replace("flex flex-wrap items-center gap-3", "flex flex-wrap items-center justify-center gap-3")}</div></section>'


def end_band(sec):
    cta_a = sec.select_one("a.cta")
    parts = ""
    aud = sec.select_one(".aud")
    if aud:
        parts += f'<p class="lede reveal mx-auto mt-2 max-w-xl">{inner(aud)}</p>'
    if cta_a:
        parts += f'<div class="reveal mt-10 flex flex-wrap justify-center gap-3">{btn(cta_a["href"], "btn btn-accent btn-lg")}</div>'
    bound = sec.select_one(".bound")
    if bound:
        parts += f'<p class="reveal mx-auto mt-8 max-w-2xl text-sm">{inner(bound)}</p>'
    rel = sec.select_one(".rel")
    if rel:
        parts += '<p class="mt-6 text-sm">' + " · ".join(f'<a class="underline underline-offset-4" href="{a["href"]}">{a.get_text()}</a>' for a in rel.find_all("a")) + "</p>"
    extra = [p for p in sec.select(".col-lg-8 > p") if not p.get("class")]
    parts = "".join(f'<p class="mt-2">{inner(p)}</p>' for p in extra) + parts
    return f'<section class="on-dark dusk-glow relative overflow-hidden py-24 text-center text-dusk-100 sm:py-32"><div class="container-x relative">{parts}</div></section>'


def convert(src):
    s = BeautifulSoup(src, "html.parser")
    body, main, hdr = s.body, s.find("main"), s.select_one("header.tplhdr")
    if not body or not main or not hdr:
        return None
    for l in s.find_all("link", rel="stylesheet"):
        if "/tpl/css/" in l.get("href", "") and "parts.css" not in l["href"]:
            l.decompose()
    head = f'<link rel="stylesheet" href="/compass/style.css?v={V}"><link rel="stylesheet" href="/compass/he.css?v={V}"><script>document.documentElement.classList.add("js")</script>'
    s.head.insert(len(s.head.contents), BeautifulSoup(head, "html.parser"))
    cur = next((a["href"] for a in hdr.select("a[aria-current]")), "")
    hdr.replace_with(BeautifulSoup(header(cur), "html.parser"))
    old_foot = s.select_one("footer.footer")
    if old_foot:
        old_foot.replace_with(BeautifulSoup(footer(old_foot), "html.parser"))
    out, i = [], 0
    for el in list(main.children):
        if getattr(el, "name", None) is None:
            continue
        cls = el.get("class", [])
        if el.find("h1") and ("page-banner" in cls or "hero-wrap" in cls or "hero" in cls):
            out.append(hero(el))
        elif "end-sec" in cls:
            out.append(end_band(el))
        elif el.name == "section":
            out.append(block(el, i))
            i += 1
        elif el.name in ("script", "noscript"):
            out.append(str(el))
        elif el.get_text(strip=True) or el.find(["input", "canvas", "audio", "iframe"]) or el.get("id"):
            out.append(f'<div class="container-x py-8"><div class="cmp-prose mx-auto max-w-3xl">{el}</div></div>')
    main.clear()
    main.append(BeautifulSoup("".join(out), "html.parser"))
    sticky = s.select_one(".sticky-cta")
    if sticky and s.select_one(".tabbar"):
        sticky.decompose()  # בכלים הדיגיטליים יש כבר סרגל תחתון
        sticky = None
        for x in s.body.find_all("script", recursive=False):
            if "sticky-cta" in x.get_text():
                x.decompose()
    if sticky:
        sticky["class"] = ["cmp-sticky", "btn", "btn-accent", "btn-lg"]
        for x in s.body.find_all("script", recursive=False):
            if "sticky-cta" in x.get_text():
                x.decompose()
    s.body["class"] = ["cmp", "bg-ivory", "font-sans", "text-stone-800", "antialiased"]
    s.body.append(BeautifulSoup(f'<script src="/compass/main.js?v={V}" defer></script>', "html.parser"))
    return str(s)


def run(root):
    n = 0
    for pat in PAGES:
        for path in sorted(glob.glob(os.path.join(root, pat))):
            rel = os.path.relpath(path, root)
            if rel.startswith(SKIP):
                continue
            out = convert(open(path, encoding="utf-8").read())
            if out:
                open(path, "w", encoding="utf-8").write(out)
                n += 1
    print("דפים על Compass:", n)
