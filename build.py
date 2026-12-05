#!/usr/bin/env python3
"""يبني موقع التراث الطبي إلى docs/، وتنشره GitHub Actions عند كل تعديل.

    python3 build.py          (يحتاج: pip install markdown pyyaml)

المحتوى يُحرَّر من Pages CMS (app.pagescms.org) أو يدوياً:
    content/settings.json       اسم الموقع ووصفه ووسائل التواصل
    content/categories/*.md     التصنيفات (name, slug, description, order)
    content/research/*.md       البحوث (title, slug, category, summary, date, cover,
                                html_file, access, pay_url, draft) والنص تحت الترويسة
    media/                      الصور والملفات المرفوعة
"""
import html, json, re, shutil
from datetime import date
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parent
CONTENT, SITE, OUT = ROOT / "content", ROOT / "site", ROOT / "docs"
CFG = json.loads((CONTENT / "settings.json").read_text(encoding="utf-8"))
DOMAIN = "https://altrathaltby.com"
TODAY = date.today().isoformat()
ESC = html.escape
AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
MORE = re.compile(r"<!--more-->|<p>\s*\[\[المزيد\]\]\s*</p>")

LOGO = ('<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="46" fill="none" stroke="currentColor" stroke-width="2.4"/>'
        '<circle cx="50" cy="50" r="41" fill="none" stroke="currentColor" stroke-width="1"/>'
        '<path d="M61 17 45 50" stroke="currentColor" stroke-width="7" stroke-linecap="round"/>'
        '<path d="M24 47h52c0 16-11 26-26 26S24 63 24 47z" fill="currentColor"/>'
        '<path d="M28 47h44" stroke="var(--paper,#faf8f3)" stroke-width="1.6"/><rect x="38" y="73" width="24" height="5.5" fill="currentColor"/></svg>')

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Noto+Naskh+Arabic:wght@400;600;700&display=swap" rel="stylesheet">')

THEME_JS = ("<script>(function(){try{var t=localStorage.getItem('theme');if(t)document.documentElement.dataset.theme=t}catch(e){}})();"
            "function toggleTheme(){var d=document.documentElement,c=d.dataset.theme||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'),n=c==='dark'?'light':'dark';"
            "d.dataset.theme=n;try{localStorage.setItem('theme',n)}catch(e){}}</script>")

NAV = [("/", "الرئيسية"), ("/#cats", "الأقسام"), ("/#latest", "أحدث البحوث"), ("/about/", "عن الموقع")]

def _i(d, sw="1.6"):
    return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{d}</svg>'

ICONS = {
    "akhlat": _i('<circle cx="12" cy="12" r="9"/><path d="M12 3v18M3 12h18"/><circle cx="7.5" cy="7.5" r="1.2" fill="currentColor"/><circle cx="16.5" cy="16.5" r="1.2" fill="currentColor"/>'),
    "mujaz": _i('<path d="M4 5.5C6.5 4 9.5 4 12 6c2.5-2 5.5-2 8-.5V19c-2.5-1.5-5.5-1.5-8 .5-2.5-2-5.5-2-8-.5z"/><path d="M12 6v13.5"/>'),
    "mufradat": _i('<path d="M5 19C5 10 10 5 20 4c-.5 9-5.5 15-15 15z"/><path d="M5 19 13 11"/>'),
    "qawaid": _i('<path d="M12 4v16M7 20h10M5 8h14"/><path d="M5 8l-2.5 6a2.5 2.5 0 0 0 5 0zM19 8l-2.5 6a2.5 2.5 0 0 0 5 0z"/>'),
    "ilaj": _i('<path d="M15 3 10.5 11"/><path d="M4 11h16c0 5-3.5 8-8 8s-8-3-8-8z"/><path d="M9 19v2h6v-2"/>'),
    "aalam": _i('<path d="M20 4c-6 1-11 6-13 13l-2 3"/><path d="M20 4c0 6-4 11-10 12"/><path d="M7 17c2-4 5-7 9-9"/>'),
}
CAT_COLORS = {"akhlat": "#9b2c2c", "mujaz": "#1f4e79", "mufradat": "#2f6b3a", "qawaid": "#a0700f", "ilaj": "#17706a", "aalam": "#5b3d78"}
DEFAULT_ICON = _i('<path d="M12 3l2.6 5.4L20 9l-4 4 1 6-5-2.8L7 19l1-6-4-4 5.4-.6z"/>')
I_SEARCH = _i('<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>', "2")
I_MENU = _i('<path d="M4 7h16M4 12h16M4 17h16"/>', "2")
I_MOON = _i('<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>', "2")
I_SRC = _i('<path d="M4 5.5C6.5 4 9.5 4 12 6c2.5-2 5.5-2 8-.5V19c-2.5-1.5-5.5-1.5-8 .5-2.5-2-5.5-2-8-.5z"/><path d="M12 6v13.5"/>')
I_CITE = _i('<path d="M7 7h4v4c0 3-1.5 5-4 6M15 7h4v4c0 3-1.5 5-4 6"/>')
I_TREE = _i('<rect x="9" y="3" width="6" height="4" rx="1"/><rect x="3" y="17" width="6" height="4" rx="1"/><rect x="15" y="17" width="6" height="4" rx="1"/><path d="M12 7v5M6 17v-3h12v3"/>')
STAR = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 1l3 6.5 6.5-1-1 6.5L23 12l-2.5-1 1 6.5-6.5-1L12 23l-3-6.5-6.5 1 1-6.5L1 12l2.5 1-1-6.5 6.5 1z"/></svg>'
SOCIAL = {
    "email": _i('<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>', "1.8"),
    "whatsapp": _i('<path d="M4 20l1.3-4A8 8 0 1 1 8 18.7z"/><path d="M9 9.5c0 3 2.5 5.5 5.5 5.5l1-1.5-2-1-1 1c-1-.5-1.5-1-2-2l1-1-1-2z"/>', "1.6"),
    "x": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M17.8 3h3.1l-6.8 7.7L22 21h-6.2l-4.9-6.4L5.3 21H2.2l7.2-8.3L2 3h6.4l4.4 5.8zm-1.1 16.2h1.7L7.4 4.7H5.6z"/></svg>',
    "tiktok": '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M16.5 3c.3 2.2 1.6 3.6 3.8 3.8v3.1c-1.4.1-2.6-.3-3.8-1v6.3c0 3.9-3.2 6.1-6.3 5.7-2.7-.4-4.7-2.6-4.7-5.4 0-3.4 3-6 6.5-5.4v3.2c-1.6-.5-3.2.5-3.3 2.1-.1 1.5 1.1 2.6 2.5 2.6 1.5 0 2.4-1 2.4-2.6V3z"/></svg>',
    "instagram": _i('<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r=".8" fill="currentColor"/>', "1.8"),
    "telegram": _i('<path d="M21 4 3 11l6 2 2 6 3-4 5 4z"/><path d="m9 13 9-7"/>', "1.6"),
    "youtube": _i('<rect x="2.5" y="5.5" width="19" height="13" rx="4"/><path d="m10 9 5 3-5 3z" fill="currentColor"/>', "1.6"),
    "snapchat": _i('<path d="M12 3c3 0 5 2.2 5 5v2l2 .5-1.5 1.5c.5 1.5 2 2.5 3.5 3-1 1-2.5 1-3 1.5l-.5 1.5c-1.5-.3-2.5 0-3.5.8a3 3 0 0 1-4 0c-1-.8-2-1.1-3.5-.8L6 16.5C5.5 16 4 16 3 15c1.5-.5 3-1.5 3.5-3L5 10.5 7 10V8c0-2.8 2-5 5-5z"/>', "1.5"),
}

def medal():
    pts = []
    import math
    for k in range(16):
        r = 92 if k % 2 == 0 else 70
        a = math.pi * k / 8 - math.pi / 2
        pts.append(f"{100 + r * math.cos(a):.1f},{100 + r * math.sin(a):.1f}")
    star = " ".join(pts)
    return (f'<svg viewBox="0 0 200 200" aria-hidden="true"><g fill="none" stroke="currentColor">'
            f'<polygon points="{star}" stroke-width="1.6"/>'
            f'<rect x="38" y="38" width="124" height="124" stroke-width="1" opacity=".6"/>'
            f'<rect x="38" y="38" width="124" height="124" stroke-width="1" opacity=".6" transform="rotate(45 100 100)"/>'
            f'<circle cx="100" cy="100" r="58" stroke-width="1.2"/><circle cx="100" cy="100" r="52" stroke-width=".7" opacity=".7"/>'
            f'<circle cx="100" cy="100" r="98" stroke-width=".6" opacity=".5" stroke-dasharray="2 5"/></g>'
            f'<g transform="translate(64 64) scale(.72)" color="currentColor">'
            f'<path d="M61 17 45 50" stroke="currentColor" stroke-width="7" stroke-linecap="round"/>'
            f'<path d="M24 47h52c0 16-11 26-26 26S24 63 24 47z" fill="currentColor"/>'
            f'<rect x="38" y="73" width="24" height="5.5" fill="currentColor"/></g></svg>')

CONTACTS = [("email", "البريد"), ("whatsapp", "واتساب"), ("x", "إكس"), ("instagram", "إنستغرام"), ("tiktok", "تيك توك"),
            ("telegram", "تيليجرام"), ("youtube", "يوتيوب"), ("snapchat", "سناب شات")]


def ar(s):
    return str(s).translate(AR)


def ar_date(iso):
    y, m, d = str(iso).split("-")
    months = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
    return f"{ar(int(d))} {months[int(m) - 1]} {ar(y)}م"


def front(path):
    """يقرأ ملف Markdown بترويسة YAML ويعيد (الحقول، النص)."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m:
        return {}, text
    return yaml.safe_load(m.group(1)) or {}, m.group(2)


def contact_links(with_key=False):
    out = []
    for key, label in CONTACTS:
        v = (CFG.get(key) or "").strip()
        if not v:
            continue
        if key == "email":
            out.append((label, f"mailto:{v}", v))
        elif key == "whatsapp":
            out.append((label, f"https://wa.me/{v}", "+" + v))
        else:
            out.append((label, v, re.sub(r"^https?://(www\.)?", "", v).rstrip("/")))
        if with_key:
            out[-1] = (key,) + out[-1]
    return out


# ---------- القالب ----------
def head(title, desc, path, og_type="website", jsonld=None, image=None):
    url = DOMAIN + path
    full = title if title == CFG["name"] else f"{title} | {CFG['name']}"
    img = DOMAIN + (image or "/og.png")
    ld = "".join(f'<script type="application/ld+json">{json.dumps(j, ensure_ascii=False)}</script>' for j in (jsonld or []))
    return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{ESC(full)}</title>
<meta name="description" content="{ESC(desc)}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#7b2d26">
<meta property="og:site_name" content="{ESC(CFG['name'])}">
<meta property="og:locale" content="ar_AR">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{ESC(title)}">
<meta property="og:description" content="{ESC(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="alternate" type="application/rss+xml" title="{ESC(CFG['name'])}" href="/feed.xml">
{FONTS}
<link rel="stylesheet" href="/static/style.css?v={TODAY}">
{THEME_JS}{ld}"""


def masthead(active):
    links = "".join(f'<a href="{h}"{" aria-current=page" if h == active else ""}>{t}</a>' for h, t in NAV)
    cta = f'<a class="cta" href="/mizaj/"{" aria-current=page" if active == "/mizaj/" else ""}>اختبار المزاج</a>'
    return (f'<a class="skip" href="#main">تخطَّ إلى المحتوى</a><header class="masthead"><div class="wrap">'
            f'<a class="brand" href="/">{LOGO}<span><b>{CFG["name"]}</b><small>{CFG["tagline"]}</small></span></a>'
            f'<button class="icon-btn menu-btn" aria-label="القائمة" aria-expanded="false" aria-controls="nav" onclick="var n=document.getElementById(\'nav\'),o=n.classList.toggle(\'open\');this.setAttribute(\'aria-expanded\',o)">{I_MENU}</button>'
            f'<nav class="nav" id="nav" aria-label="الرئيسية">{links}{cta}<button class="icon-btn" onclick="toggleTheme()" aria-label="الوضع الليلي">{I_MOON}</button></nav></div></header>')


def foot():
    soc = "".join(f'<a href="{u}" aria-label="{l}" title="{l}"{" target=_blank rel=noopener" if u.startswith("http") else ""}>{SOCIAL.get(k, "")}</a>' for k, l, u, _ in contact_links(True))
    cats = "".join(f'<li><a href="/category/{c["slug"]}/">{c["name"]}</a></li>' for c in load_categories())
    return (f'<footer class="foot"><div class="wrap"><div class="foot-top"><div>'
            f'<a class="brand" href="/">{LOGO}<span><b>{CFG["name"]}</b><small>{CFG["tagline"]}</small></span></a>'
            f'<p class="foot-about">{ESC(CFG["about"].split(chr(10))[0])}</p></div>'
            f'<div><h4>الأقسام</h4><ul>{cats}</ul></div>'
            f'<div><h4>الموقع</h4><ul><li><a href="/mizaj/">اختبار المزاج</a></li><li><a href="/about/">عن الموقع</a></li><li><a href="/feed.xml">آخر البحوث (RSS)</a></li></ul>'
            f'<h4 style="margin-top:22px">تابعنا</h4><div class="socials">{soc}</div></div></div>'
            f'<div class="foot-bottom"><span>© {ar(date.today().year)}م {CFG["name"]}. جميع الحقوق محفوظة.</span><a href="/sitemap.xml">خريطة الموقع</a></div></div></footer>'
            '<button class="to-top" id="to-top" aria-label="إلى أعلى الصفحة" onclick="scrollTo({top:0})">↑</button>'
            "<script>(function(){var b=document.getElementById('to-top');addEventListener('scroll',function(){b.classList.toggle('show',scrollY>600)},{passive:true});"
            "document.querySelectorAll('.nav a').forEach(function(a){a.addEventListener('click',function(){document.getElementById('nav').classList.remove('open')})})})();</script>")


def page(title, desc, path, body, active="", **kw):
    return (f'<!doctype html><html lang="ar" dir="rtl"><head>{head(title, desc, path, **kw)}</head>'
            f'<body>{masthead(active)}<main id="main">{body}</main>{foot()}</body></html>')


def write(rel, text):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def org():
    return {"@type": "Organization", "name": CFG["name"], "url": DOMAIN + "/", "logo": DOMAIN + "/icon-512.png"}


def crumbs_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": DOMAIN + u} for i, (n, u) in enumerate(items)]}


# ---------- المحتوى ----------
def load_categories():
    cats = []
    for f in sorted((CONTENT / "categories").glob("*.md")):
        fm, _ = front(f)
        if not fm.get("name"):
            continue
        cats.append({"slug": str(fm.get("slug") or f.stem).strip(), "name": fm["name"], "desc": fm.get("description") or "",
                     "order": float(fm.get("order") or 99), "file": f})
    cats.sort(key=lambda c: (c["order"], c["name"]))
    return cats


def resolve_cat(value, cats):
    v = str(value or "").strip()
    for c in cats:
        if v in (c["slug"], c["name"], str(c["file"].relative_to(ROOT)), c["file"].stem):
            return c
    return None


def load_research(cats):
    items = []
    for f in sorted((CONTENT / "research").glob("*.md")):
        fm, body = front(f)
        if not fm.get("title") or fm.get("draft"):
            continue
        cat = resolve_cat(fm.get("category"), cats)
        if not cat:
            raise SystemExit(f"{f.name}: التصنيف «{fm.get('category')}» غير موجود")
        items.append({"slug": str(fm.get("slug") or f.stem).strip(), "title": fm["title"], "cat": cat,
                      "summary": (fm.get("summary") or "").strip(), "date": str(fm.get("date") or TODAY)[:10],
                      "cover": fm.get("cover") or "", "html_file": fm.get("html_file") or "",
                      "paid": fm.get("access") == "paid", "pay_url": fm.get("pay_url") or "",
                      "keywords": fm.get("keywords") or [], "body": markdown.markdown(body, extensions=["tables", "extra", "sane_lists"])})
    items.sort(key=lambda m: m["date"], reverse=True)
    return items


def entry(m, show_cat=True):
    cat = f'<span class="label"><a href="/category/{m["cat"]["slug"]}/">{m["cat"]["name"]}</a></span>' if show_cat else ""
    paid = '<span class="paid">مدفوع</span>' if m["paid"] else ""
    img = f'<img src="{ESC(m["cover"])}" alt="" loading="lazy">' if m["cover"] else ICONS.get(m["cat"]["slug"], DEFAULT_ICON)
    q = ESC(" ".join([m["title"], m["summary"], m["cat"]["name"]] + list(m["keywords"])))
    return (f'<li class="entry" data-q="{q}"><div class="thumb">{img}</div><div class="body">{cat}<h3><a href="/research/{m["slug"]}/">{ESC(m["title"])}</a>{paid}</h3>'
            f'<p>{ESC(m["summary"])}</p><div class="meta"><span>{ar_date(m["date"])}</span><span>اقرأ البحث ←</span></div></div></li>')


def entries(items, show_cat=True):
    if not items:
        return '<div class="entries"><p class="none"><b>البحوث في الطريق</b>تُنشر هنا البحوث تباعاً، فتابعنا ليصلك جديدها.</p></div>'
    return f'<ul class="entries">{"".join(entry(m, show_cat) for m in items)}</ul>'


def paywall(m):
    btn = f'<a class="btn" href="{ESC(m["pay_url"])}">أكمل قراءة البحث</a>' if m["pay_url"] else '<p class="muted">يتاح قريباً.</p>'
    return f'<div class="paywall"><h3>بقية البحث للمشتركين</h3>{btn}</div>'


def free_part(body):
    parts = MORE.split(body, maxsplit=1)
    if len(parts) == 2:
        return parts[0]
    paras = re.findall(r"<(?:p|h\d|ul|ol|table|blockquote)[\s>].*?</(?:p|h\d|ul|ol|table|blockquote)>", body, re.S)
    return "".join(paras[:3])


def build_research(m):
    path = f"/research/{m['slug']}/"
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": m["title"], "description": m["summary"], "inLanguage": "ar",
           "datePublished": m["date"], "url": DOMAIN + path, "author": org(), "publisher": org(),
           "isAccessibleForFree": not m["paid"], "image": DOMAIN + (m["cover"] or "/og.png")},
          crumbs_ld([("الرئيسية", "/"), (m["cat"]["name"], f"/category/{m['cat']['slug']}/"), (m["title"], path)])]
    hf = m["html_file"]
    if hf.endswith(".html") and not m["paid"]:
        # صفحة جاهزة: تُعرض كما هي، ويُحقن فيها رأس الموقع وشريط علوي
        raw = (ROOT / hf.lstrip("/")).read_text(encoding="utf-8")
        h = head(m["title"], m["summary"], path, og_type="article", jsonld=ld, image=m["cover"] or None)
        h = re.sub(r'<link rel="stylesheet" href="/static/style\.css[^"]*">', "", h)
        raw = re.sub(r"<title>.*?</title>", "", raw, flags=re.S)
        raw = re.sub(r'<meta[^>]+(charset|name="viewport"|name="description")[^>]*>', "", raw)
        raw = re.sub(r"<head[^>]*>", lambda x: x.group(0) + h, raw, count=1)
        bar = (f'<div style="font-family:Amiri,serif;background:#7b2d26;color:#fff;padding:8px 16px;display:flex;gap:18px;align-items:center;direction:rtl;font-size:17px">'
               f'<a href="/" style="color:#fff;text-decoration:none;font-weight:700">{CFG["name"]}</a>'
               f'<a href="/category/{m["cat"]["slug"]}/" style="color:#fff;opacity:.85">{m["cat"]["name"]}</a></div>')
        write(f"research/{m['slug']}/index.html", re.sub(r"(<body[^>]*>)", lambda x: x.group(1) + bar, raw, count=1))
        return path
    body = m["body"]
    if hf.endswith(".pdf") and not m["paid"]:
        body += f'<p><a class="btn line" href="{ESC(hf)}">تنزيل البحث (PDF)</a></p><iframe class="embed" src="{ESC(hf)}" title="{ESC(m["title"])}"></iframe>'
    if m["paid"]:
        body = free_part(body) + paywall(m)
    cover = f'<img class="cover" src="{ESC(m["cover"])}" alt="">' if m["cover"] else ""
    html_ = (page_hero(m["title"], ar_date(m["date"]), [("الرئيسية", "/"), (m["cat"]["name"], f'/category/{m["cat"]["slug"]}/')])
             + f'<article class="wrap page"><div class="prose">{cover}{body}</div></article>')
    write(f"research/{m['slug']}/index.html", page(m["title"], m["summary"], path, html_, og_type="article", jsonld=ld, image=m["cover"] or None))
    return path


# ---------- الصفحات ----------
def page_hero(title, sub, crumbs=(("الرئيسية", "/"),)):
    c = " ‹ ".join(f'<a href="{u}">{n}</a>' for n, u in crumbs)
    return (f'<section class="hero page-hero"><div class="wrap" style="display:block"><p class="crumbs">{c}</p>'
            f'<h1>{title}</h1>{f"<p>{sub}</p>" if sub else ""}</div></section>')

def build_home(research, cats):
    cards = "".join(f'<a class="cat-card" style="--c:{CAT_COLORS.get(c["slug"], "#7b2d26")}" href="/category/{c["slug"]}/"><span class="ic">{ICONS.get(c["slug"], DEFAULT_ICON)}</span><h3>{c["name"]}</h3>'
                    f'<p>{c["desc"]}</p><span class="cnt">{("بحث واحد" if n == 1 else "بحثان" if n == 2 else ar(n) + (" بحوث" if n <= 10 else " بحثاً")) if (n := sum(1 for m in research if m["cat"] is c)) else "قريباً"}</span></a>' for c in cats)
    qs = json.loads((SITE / "mizaj/questions.json").read_text(encoding="utf-8"))
    hum = "".join(f'<div class="humor" style="background:{h["color"]}"><b>{h["name"]}</b><span>{h["qual"]}</span></div>' for h in qs["humors"].values())
    nq = ar(len(qs["questions"]))
    body = f"""<section class="hero"><div class="wrap"><div>
<span class="kicker">{CFG['tagline']}</span>
<h1>الطب العربي القديم<br><em>من كتبه الأصول</em></h1>
<p class="lead">{CFG['description']}</p>
<div class="actions"><a class="btn gold" href="#latest">تصفّح البحوث</a><a class="btn ghost" href="/mizaj/">اعرف مزاجك</a></div>
<p class="hero-quote">«العمر قصير، والصناعة طويلة، والوقت ضيق، والتجربة خطر، والقضاء عسر.»<br><small>أبقراط، الفصول</small></p>
</div><div class="medal">{medal()}</div></div></section>
<section class="pillars"><div class="wrap">
<div class="pillar"><i>{I_SRC}</i><div><b>من الكتب الأصول</b><span>من نصوص الأطباء المتقدمين كابن سينا وابن النفيس، لا من النقول المتأخرة.</span></div></div>
<div class="pillar"><i>{I_CITE}</i><div><b>معزوّ إلى مصدره</b><span>كل معلومة منسوبة إلى قائلها ومعزوّة إلى كتابها وصفحتها.</span></div></div>
<div class="pillar"><i>{I_TREE}</i><div><b>مبوّب ميسّر</b><span>ملخصات وشجرات وجداول تقرّب المادة وتجمع المتفرّق.</span></div></div>
</div></section>
<section class="section" id="cats"><div class="wrap"><div class="sec-title"><div class="orn">{STAR}</div><h2>أقسام الموقع</h2><p>البحوث مبوّبة على أبواب الطب العربي القديم.</p></div>
<div class="cat-grid">{cards}</div></div></section>
<section class="section" id="latest"><div class="wrap"><div class="sec-h"><div><span class="kicker">الجديد</span><h2>أحدث البحوث</h2></div>
<form class="search" role="search" onsubmit="return false">{I_SEARCH}<input id="q" type="search" placeholder="ابحث في البحوث…" aria-label="ابحث في البحوث"></form></div>
{entries(research)}</div></section>
<section class="section"><div class="wrap mz-band"><div><span class="kicker">اختبار المزاج</span><h2>دموي أم صفراوي أم بلغمي أم سوداوي؟</h2>
<p>لكل إنسان مزاج غالب تميل إليه طبيعته. أجب عن أسئلة قصيرة، تعرف مزاجك الغالب ونسبة كل مزاج فيك.</p>
<ul class="checks"><li>{nq} سؤالاً قصيراً</li><li>نتيجة فورية بنسبة كل مزاج</li><li>مبني على كلام الأطباء المتقدمين</li></ul>
<a class="btn" href="/mizaj/">ابدأ الاختبار</a></div><div class="humors">{hum}</div></div></section>
<script>(function(){{var n=function(s){{return s.replace(/[\\u064B-\\u0652\\u0640]/g,'').replace(/[أإآ]/g,'ا').replace(/ى/g,'ي').replace(/ة/g,'ه')}},q=document.getElementById('q');
q&&q.addEventListener('input',function(){{var v=n(q.value.trim());document.querySelectorAll('.entry').forEach(function(e){{e.classList.toggle('hidden',!!v&&n(e.dataset.q).indexOf(v)<0)}})}})}})();</script>"""
    ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": CFG["name"], "url": DOMAIN + "/", "inLanguage": "ar", "description": CFG["description"]},
          dict(org(), **{"@context": "https://schema.org", "sameAs": [u for l, u, _ in contact_links() if u.startswith("http") and "wa.me" not in u]})]
    write("index.html", page(CFG["name"], CFG["description"], "/", body, "/", jsonld=ld))


def build_categories(research, cats):
    for c in cats:
        path = f"/category/{c['slug']}/"
        body = page_hero(c["name"], c["desc"]) + f'<div class="wrap page">{entries([m for m in research if m["cat"] is c], show_cat=False)}</div>'
        write(f"category/{c['slug']}/index.html", page(c["name"], c["desc"] or c["name"], path, body, jsonld=[crumbs_ld([("الرئيسية", "/"), (c["name"], path)])]))


def build_mizaj():
    qs = json.loads((SITE / "mizaj/questions.json").read_text(encoding="utf-8"))
    wa = (CFG.get("whatsapp") or "").strip()
    data = {"humors": qs["humors"], "basics": qs["basics"], "questions": qs["questions"], "whatsapp": wa, "waMsg": CFG.get("whatsapp_message") or ""}
    ask = (f'<div class="ask"><h3>عندك سؤال عن نتيجتك؟</h3><p>راسلنا على واتساب، وأرسل لنا نتيجتك.</p>'
           f'<a class="btn wa" id="mz-wa" href="https://wa.me/{wa}" target="_blank" rel="noopener">تواصل عبر واتساب</a></div>') if wa else ""
    n = len(qs["questions"])
    body = page_hero("اختبار المزاج", f"هل مزاجك دموي أم صفراوي أم بلغمي أم سوداوي؟ أجب عن {ar(n)} سؤالاً قصيراً، وتظهر لك نسبة كل مزاج فيك.") + f"""<div class="wrap page"><div class="mz mz-card" id="mz-app">
<section id="mz-intro" class="step"><h2 tabindex="-1">قبل أن نبدأ</h2><form id="mz-basics">
<fieldset class="field"><legend>الجنس</legend><div class="opts row" id="mz-sex"></div></fieldset>
<div class="field"><label for="mz-age">العمر</label><input id="mz-age" type="number" min="1" max="120" inputmode="numeric" placeholder="بالسنوات"></div>
<fieldset class="field"><legend>جوّ المدينة التي تسكنها</legend><div class="opts row" id="mz-land"></div></fieldset>
<button class="btn" id="mz-start" type="submit" disabled>ابدأ</button></form></section>
<section id="mz-q" class="step hidden"><div class="qtop"><span id="mz-qnum"></span><button id="mz-prev" type="button">→ السابق</button></div>
<div class="progress"><i id="mz-bar"></i></div><h2 id="mz-qt" tabindex="-1"></h2><div class="opts" id="mz-opts" role="radiogroup" aria-labelledby="mz-qt"></div></section>
<section id="mz-result" class="step hidden"><h2 tabindex="-1" class="muted" style="font-size:20px;margin:0">مزاجك الغالب</h2>
<p class="res-name" id="mz-name"></p><p class="res-qual" id="mz-qual"></p><p id="mz-text"></p>
<div class="bars" id="mz-bars"></div>{ask}
<div class="actions"><button class="btn line" id="mz-share" type="button">شارك النتيجة</button><button class="btn line" id="mz-again" type="button">أعد الاختبار</button></div></section>
</div></div>
<script>window.MZ={json.dumps(data, ensure_ascii=False)};</script><script src="/static/mizaj.js?v={TODAY}" defer></script>"""
    ld = [{"@context": "https://schema.org", "@type": "Quiz", "name": "اختبار المزاج", "inLanguage": "ar", "url": DOMAIN + "/mizaj/",
           "about": ["المزاج", "الأخلاط الأربعة", "طب الأخلاط"], "publisher": org()}, crumbs_ld([("الرئيسية", "/"), ("اختبار المزاج", "/mizaj/")])]
    write("mizaj/index.html", page("اختبار المزاج: دموي أم صفراوي أم بلغمي أم سوداوي؟",
          "اختبار قصير يكشف مزاجك الغالب ونسبة الدموي والصفراوي والبلغمي والسوداوي فيك، على طريقة الطب العربي القديم.", "/mizaj/", body, "/mizaj/", jsonld=ld))


def build_mukhtasar():
    # المرآة المختصرة: صفحة تجريبية مستقلة، غير مفهرسة، تحفظ النتائج في جدول Google إن وُضع رابطه في الإعدادات
    t = (SITE / "mizaj/mukhtasar.html").read_text(encoding="utf-8")
    url = (CFG.get("mirror_sheet_url") or "").strip()
    write("mizaj/mukhtasar/index.html", t.replace("%%SHEET_URL%%", url.replace("'", "")))
    m = (SITE / "mizaj/mizan.html").read_text(encoding="utf-8")
    write("mizaj/mizan/index.html", m.replace("%%SHEET_URL%%", url.replace("'", "")))


def build_about():
    items = "".join(f'<li><span>{l}</span><a href="{u}">{ESC(t)}</a></li>' for l, u, t in contact_links())
    body = (page_hero("عن الموقع", CFG["tagline"]) + f'<div class="wrap page"><div class="prose">'
            f'{"".join(f"<p>{ESC(p)}</p>" for p in (CFG.get("about") or "").split(chr(10)) if p.strip())}'
            f'<h2>تواصل معنا</h2><ul class="contacts">{items}</ul></div></div>')
    write("about/index.html", page("عن الموقع", f"عن {CFG['name']} ووسائل التواصل.", "/about/", body, "/about/"))


def build_404():
    body = page_hero("الصفحة غير موجودة", "لعلّ الرابط تغيّر.") + '<div class="wrap page"><a class="btn" href="/">ارجع إلى الرئيسية</a></div>'
    write("404.html", page("الصفحة غير موجودة", "الصفحة المطلوبة غير موجودة.", "/404.html", body).replace("<head>", '<head><meta name="robots" content="noindex">', 1))


def build_meta(urls, research):
    sm = "".join(f"<url><loc>{DOMAIN}{u}</loc><lastmod>{lm}</lastmod></url>" for u, lm in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>')
    write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /404.html\n\nSitemap: {DOMAIN}/sitemap.xml\n")
    write("CNAME", DOMAIN.split("//")[1])
    write(".nojekyll", "")
    write("site.webmanifest", json.dumps({"name": CFG["name"], "short_name": CFG["name"], "lang": "ar", "dir": "rtl", "start_url": "/",
          "display": "standalone", "background_color": "#faf8f3", "theme_color": "#7b2d26",
          "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png"},
                    {"src": "/icon-512-maskable.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}, ensure_ascii=False))
    items = "".join(f"<item><title>{ESC(m['title'])}</title><link>{DOMAIN}/research/{m['slug']}/</link><guid>{DOMAIN}/research/{m['slug']}/</guid>"
                    f"<pubDate>{date.fromisoformat(m['date']).strftime('%a, %d %b %Y')} 00:00:00 +0300</pubDate><description>{ESC(m['summary'])}</description></item>"
                    for m in research[:30])
    write("feed.xml", f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{ESC(CFG["name"])}</title><link>{DOMAIN}/</link>'
          f'<description>{ESC(CFG["description"])}</description><language>ar</language>{items}</channel></rss>')


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(SITE / "static", OUT / "static", ignore=shutil.ignore_patterns("icons"))
    for f in (SITE / "static" / "icons").glob("*"):
        shutil.copy2(f, OUT / f.name)
    shutil.copytree(ROOT / "media", OUT / "media", ignore=shutil.ignore_patterns(".gitkeep"))
    cats = load_categories()
    research = load_research(cats)
    slugs = [m["slug"] for m in research]
    if len(slugs) != len(set(slugs)):
        raise SystemExit("رابطان متشابهان لبحثين: " + ", ".join(s for s in slugs if slugs.count(s) > 1))
    last = max([m["date"] for m in research], default=TODAY)
    urls = [("/", last), ("/mizaj/", TODAY), ("/about/", TODAY)] + [(f"/category/{c['slug']}/", last) for c in cats]
    build_home(research, cats)
    build_categories(research, cats)
    build_mizaj()
    build_mukhtasar()
    build_about()
    build_404()
    urls += [(build_research(m), m["date"]) for m in research]
    build_meta(urls, research)
    print(f"بُني الموقع: {len(research)} بحثاً، {len(cats)} تصنيفات، {len(urls)} رابطاً → {OUT}")


if __name__ == "__main__":
    main()
