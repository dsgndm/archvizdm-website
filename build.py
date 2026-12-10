#!/usr/bin/env python3
"""Builds the static site from data/projects.json.
Usage: python3 build.py   ->   index.html, projects.html, projects/<slug>.html"""
import re
import base64, copy, html, json, posixpath
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CFG = json.loads((ROOT / "data" / "projects.json").read_text(encoding="utf-8"))
SITE_EN = json.loads((ROOT / "data" / "site.json").read_text(encoding="utf-8"))
SITE_ES = json.loads((ROOT / "data" / "site.es.json").read_text(encoding="utf-8"))
PROJ_ES = json.loads((ROOT / "data" / "projects.es.json").read_text(encoding="utf-8"))
UI_ES = json.loads((ROOT / "data" / "ui.es.json").read_text(encoding="utf-8"))
ALTS = json.loads((ROOT / "data" / "alts.json").read_text(encoding="utf-8"))  # gallery alt text: {folder: {file: [es, en]}}
SITE, SVCS = SITE_EN, SITE_EN["services"]
LANG = "en"
MISSING = set()
SVC_ES_SLUG = {x["slug"]: x["slug_es"] for x in SITE_ES["services"]}
ES_PAGES = {"projects.html": "proyectos.html", "process.html": "proceso.html", "about.html": "sobre-mi.html", "services.html": "servicios.html", "contact.html": "contacto.html",
            "for-developers.html": "para-promotoras.html", "for-architects.html": "para-arquitectos.html", "luxury-homes.html": "viviendas-de-lujo.html",
            "interior-design.html": "interiorismo.html", "construction-companies.html": "constructoras.html",
            "thanks.html": "gracias.html", "download-portfolio.html": "descargar-portfolio.html",
            "3d-rendering-cost.html": "precio-infografia-3d.html"}
KINDS, DATA = CFG["kinds"], CFG["projects"]
DATA_EN = DATA
for _p in DATA:  # page URL = asset folder name, so both always match
    _p["slug"] = _p["folder"]
MAJOR = [p for p in DATA if p["tier"] == "major"]
MINOR = [p for p in DATA if p["tier"] == "minor"]


def set_lang(lang):
    """Switch every global the page builders read: language, project texts, site texts."""
    global LANG, DATA, MAJOR, MINOR, SITE, SVCS, idx
    LANG = lang
    DATA = copy.deepcopy(DATA_EN)
    if lang == "es":
        for p in DATA:
            p.update(PROJ_ES.get(p["folder"], {}))
        SITE = SITE_ES
    else:
        SITE = SITE_EN
    SVCS = SITE["services"]
    MAJOR = [p for p in DATA if p["tier"] == "major"]
    MINOR = [p for p in DATA if p["tier"] == "minor"]
    idx = {p["slug"]: n + 1 for n, p in enumerate(DATA)}
    global SHOW_TYPE
    SHOW_TYPE = len({p["type"] for p in DATA}) > 1


SHOW_TYPE = False
typ = lambda p, sep=" · ": (e(t(p["type"])) + sep) if SHOW_TYPE else ""


def t(s):
    """UI string in the current language. English text is the key; Spanish lives in data/ui.es.json."""
    if LANG == "en":
        return s
    if s in UI_ES:
        return UI_ES[s]
    MISSING.add(s)
    return s


def loc(path, lang):
    """Site-root-relative file for an English logical path ('projects/x.html') in the given language.
    Spanish is the default language and lives at the root; English lives under /en/."""
    if lang == "en":
        return "en/" + path
    if path == "index.html":
        return "index.html"
    if path in ES_PAGES:
        return ES_PAGES[path]
    if path.startswith("projects/"):
        return "proyectos/" + path[len("projects/"):]
    if path.startswith("services/"):
        return "servicios/" + SVC_ES_SLUG[path[len("services/"):-5]] + ".html"
    raise ValueError(path)


def pg(path):
    """Link target relative to the current language root."""
    full = loc(path, LANG)
    return full[3:] if LANG == "en" else full


def ab(base):
    """Prefix from the current page to the site root (assets, css, js)."""
    return base + ("../" if LANG == "en" else "")

# ----- Brand & contact settings (edit here) -----
SITE_NAME = "archviz·dm"
MAIN_SITE = "https://www.dsgndm.com"
EMAIL = "dsgndm@proton.me"
PHONE = "637795740"
# Public email shown on the contact page and in the footer (e.g. "info@archvizdm.com", forwarded to EMAIL).
# Leave empty until the address receives mail.
PUBLIC_EMAIL = "info@archvizdm.com"
mail_link = lambda cls="": (f'<a class="{cls}" href="#" data-mail="{b64(PUBLIC_EMAIL)}">{t("Email")}</a>' if PUBLIC_EMAIL else "")
# Public address of the site, no trailing slash (e.g. "https://archvizdm.com"). Needed for canonical URLs,
# social previews, structured data and sitemap.xml. Leave empty until the domain is known.
SITE_URL = "https://archvizdm.com"
# Quote form: paste a Formspree (or similar) endpoint to send briefs by POST. Empty = opens the visitor's email app.
# Web3Forms (recommended): get a free access key at https://web3forms.com with your email and paste it here.
WEB3FORMS_KEY = "c2ffeb78-8d2c-48a5-9878-2d17cc78a758"
FORM_ENDPOINT = "https://api.web3forms.com/submit" if WEB3FORMS_KEY else "https://formsubmit.co/ajax/" + EMAIL  # FormSubmit needs an activation link
# Privacy-friendly analytics (no cookies, no consent banner needed). provider: "vercel" | "plausible" | "umami" | "cloudflare" | ""
#   vercel    -> Vercel Web Analytics (enable it in the project's Analytics tab); ANALYTICS_ID not needed
#   plausible -> ANALYTICS_ID = your domain (e.g. "archvizdm.com")
#   umami     -> ANALYTICS_ID = website id        cloudflare -> ANALYTICS_ID = beacon token
ANALYTICS = "vercel"
ANALYTICS_ID = ""
# Micro-animations on/off (False = static site, no motion at all)
ANIMATIONS = True
# Logo: assets/brand/logo.svg (stacked wordmark). {root} is replaced with the path to the site root.
LOGO = ('<img class="logo-img logo-l" src="{root}assets/brand/logo.svg" alt="archviz·dm" width="120" height="32">'
        '<img class="logo-img logo-d" src="{root}assets/brand/logo-dark.svg" alt="archviz·dm" width="120" height="32">'
        '<img class="logo-img logo-w" src="{root}assets/brand/logo-white.svg" alt="" width="120" height="32">')
logo = lambda base="": LOGO.replace("{root}", ab(base))
# Studio portrait: transparent line drawing (PNG/WebP). Turned into particles on the page.
PORTRAIT = "portrait.png"

e = html.escape
b64 = lambda s: base64.b64encode(s.encode()).decode()
num = lambda i: f"{i:02d}"
idx = {p["slug"]: n + 1 for n, p in enumerate(DATA)}
def rs(p, name, sizes, base=""):
    """srcset/sizes attributes for an image if tools/optimize_images.py has produced WebP variants."""
    stem = name.rsplit(".", 1)[0]
    d = ROOT / "assets" / "projects" / p["folder"]
    ws = sorted(int(f.stem.rsplit("-", 1)[1]) for f in d.glob(f"{stem}-*.webp") if f.stem.rsplit("-", 1)[1].isdigit())
    if not ws:
        return ""
    ss = ", ".join(f"{ab(base)}assets/projects/{p['folder']}/{stem}-{w}.webp {w}w" for w in ws)
    return f' srcset="{ss}" sizes="{sizes}"'


href = lambda p, base="": f"{base}{pg('projects/' + p['slug'] + '.html')}"
img = lambda p, name, base="": f"{ab(base)}assets/projects/{p['folder']}/{name}"

SERVICES = [
    ("Exteriors", "Facades and surroundings, photo-integrated when the project needs it. Light, vegetation and scale that place the building in its real context."),
    ("Interiors", "Furnished and styled spaces with honest materials and natural light, built to validate the project with the client before construction."),
    ("Animation", "Full HD walkthroughs and flythroughs that show the building in motion, with calm and deliberate camera work."),
    ("Sales material", "Colour floor plans, infographics and assets for brochures, site hoardings and promotion websites."),
]
STEPS = [
    ("Brief & documents", "Plans, material specification, location and references. We agree which images are needed and in what order."),
    ("Modelling & materials", "I prepare the 3D model, cameras and finishes. Framings are approved before anything is rendered."),
    ("Light & test renders", "Lighting and atmosphere are tuned through low-resolution tests you can react to early."),
    ("Delivery & revisions", "Final render and retouching. Two revision rounds are included; more may adjust the price."),
]
FAQS = [
    ("What do you need to get started?", "Plans, the materials specification, the location and, if available, a reference of the surroundings such as a photo or drone view. With that I can prepare a closed proposal."),
    ("How long does a project take?", "It depends on the number of images and their complexity. Every proposal includes a week-by-week schedule with a delivery date for each milestone."),
    ("How many revision rounds are included?", "Two rounds are included in the price. If more are needed we talk before continuing, so there are no surprises."),
    ("Which formats do you deliver?", "High-resolution images ready for print or web, and Full HD video. If you need another size or format, tell me at the start."),
    ("Can you start from sketches or an early design?", "Yes. For early-stage images a clear massing model, or even sketches with dimensions, can be enough. We agree the level of detail in the brief so the image matches the stage of the project."),
    ("How do we review the work?", "Previews arrive as private links or PDFs with numbered views, so every comment can point to a specific image. Final files are delivered through a download link."),
    ("What if the design changes after approval?", "Corrections are part of the revision rounds. Changes to the design itself mean rebuilding parts of the model, so I quote them separately and tell you before doing any extra work."),
    ("Do you work with architects and developers?", "Yes. I usually collaborate with architecture studios, developers and interior designers: they bring the project and I turn it into images."),
]

FAVICON = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' fill='%23F1F3F7'/%3E%3Crect x='14' y='44' width='9' height='9' fill='%23F03C0E'/%3E%3C/svg%3E"


# ---------------------------------------------------------------- shared
THEME = ("<script>(function(d){try{var m=localStorage.getItem('dm-theme')}catch(e){}"
         "var t=m||'light';d.setAttribute('data-theme',t)})(document.documentElement)</script>")
GATE = ("<script>(function(d){d.classList.add('js');"
        "if(matchMedia('(prefers-reduced-motion: reduce)').matches)return;"
        "d.classList.add('anim');"
        "setTimeout(function(){if(!window.__dm)d.classList.remove('anim')},3000)})(document.documentElement)</script>")


def analytics_tag():
    if ANALYTICS == "vercel":
        return ('<script>window.va=window.va||function(){(window.vaq=window.vaq||[]).push(arguments)};</script>'
                '<script defer src="/_vercel/insights/script.js"></script>')
    if not (ANALYTICS and ANALYTICS_ID):
        return ""
    return {
        "plausible": f'<script defer data-domain="{e(ANALYTICS_ID)}" src="https://plausible.io/js/script.js"></script>',
        "umami": f'<script defer src="https://cloud.umami.is/script.js" data-website-id="{e(ANALYTICS_ID)}"></script>',
        "cloudflare": f"<script defer src=\"https://static.cloudflareinsights.com/beacon.min.js\" data-cf-beacon='{{\"token\": \"{e(ANALYTICS_ID)}\"}}'></script>",
    }.get(ANALYTICS, "")


def faq_ld():
    return {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": LANG,
            "mainEntity": [{"@type": "Question", "name": html.unescape(t(q)), "acceptedAnswer": {"@type": "Answer", "text": html.unescape(t(a))}} for q, a in FAQS]}


def abs_url(path):
    return f"{SITE_URL.rstrip('/')}/{path}" if SITE_URL else ""


def canon(path, lang):
    """Public URL of a page (EN logical path) in a language."""
    f = loc(path, lang)
    return abs_url({"index.html": "", "en/index.html": "en/"}.get(f, f))


def head(title, desc, base="", path=None, ld=None, og="assets/og.jpg"):
    gate = GATE if ANIMATIONS else ""
    seo = ""
    if SITE_URL and path is not None:
        url = canon(path, LANG)
        alt = "".join(f'\n<link rel="alternate" hreflang="{l}" href="{canon(path, l)}">' for l in ("en", "es"))
        alt += f'\n<link rel="alternate" hreflang="x-default" href="{canon(path, "es")}">'
        seo = (f'<link rel="canonical" href="{url}">{alt}\n<meta property="og:url" content="{url}">\n'
               f'<meta property="og:image" content="{abs_url(og)}">\n<meta name="twitter:card" content="summary_large_image">')
        if ld:
            seo += "\n" + "\n".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    return f"""<!doctype html>
<html lang="{LANG}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="{'es_ES' if LANG == 'es' else 'en_GB'}">
<meta name="theme-color" content="#F1F3F7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#121212" media="(prefers-color-scheme: dark)">
{THEME}
{seo}
<link rel="icon" href="{ab(base)}assets/brand/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{ab(base)}assets/brand/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{ab(base)}assets/brand/apple-touch-icon.png">
{gate}
<link rel="preload" href="{ab(base)}assets/fonts/archivo-wdth.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{ab(base)}css/style.css">
{analytics_tag()}
</head>
"""


def crumb_nav(items, cls=""):
    """items: [(name, href or None)] -> visible breadcrumb; last item = current page"""
    li = []
    for i, (n, h) in enumerate(items):
        last = i == len(items) - 1
        li.append(f'<li aria-current="page"><span>{e(n)}</span></li>' if last else f'<li><a href="{h}">{e(n)}</a></li>')
    return f'<nav class="crumbs {cls}" aria-label="{t("Breadcrumb")}"><ol>{"".join(li)}</ol></nav>'


def crumbs(items):
    """items: [(name, EN logical path)] -> BreadcrumbList JSON-LD"""
    out = []
    for i, (n, p) in enumerate(items):
        pp, _, frag = p.partition("#")
        out.append({"@type": "ListItem", "position": i + 1, "name": n, "item": canon(pp, LANG) + (("#" + frag) if frag else "")})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": out}


def lang_links(cur):
    """(desktop switcher html, mobile link html) pointing at the same page in the other language."""
    if not cur:
        return "", ""
    other = "es" if LANG == "en" else "en"
    here, there = loc(cur, LANG), loc(cur, other)
    target = posixpath.relpath(there, posixpath.dirname(here) or ".")
    parts = []
    for l in ("en", "es"):
        if l == LANG:
            parts.append(f'<span class="on" aria-current="true">{l.upper()}</span>')
        else:
            parts.append(f'<a href="{target}" lang="{l}" hreflang="{l}" aria-label="{"Español" if l == "es" else "English"}">{l.upper()}</a>')
    desk = f'<span class="lang mono">{parts[1]}{parts[0]}</span>'
    mob = f'<a class="mm-lang mono" href="{target}" lang="{other}" hreflang="{other}">{"Español" if other == "es" else "English"}</a>'
    return desk, mob


def NAV(base=""):
    """Main pages, same order in header, mobile menu and footer."""
    return [(t("Projects"), f"{base}{pg('projects.html')}"), (t("Services"), f"{base}{pg('services.html')}"), (t("About"), f"{base}{pg('about.html')}"),
            (t("Process"), f"{base}{pg('process.html')}"), (t("Contact"), f"{base}{pg('contact.html')}")]


def header(base="", home=None, cur=None):
    if home is None:
        home = f"{base}index.html" if base else ""
    links = NAV(base)
    home_i = f'<a class="nav-home" href="{base}index.html" aria-label="{t("Home")}"{' aria-current="page"' if cur == "index.html" else ""}><svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true"><path d="M3 9.2 10 3l7 6.2V17h-4.6v-4.6H7.6V17H3z" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round"/></svg></a>'
    sec = {"projects.html": 0, "services.html": 1, "about.html": 2, "process.html": 3, "contact.html": 4, "3d-rendering-cost.html": 1}
    on = sec.get(cur) if cur in sec else (0 if (cur or "").startswith("projects/") else 1 if (cur or "").startswith("services/") else None)
    cmark = lambda n: ' class="on" aria-current="page"' if n == on else ""
    nav = home_i + "".join(f'<a href="{h}"{cmark(n)}>{x}</a>' for n, (x, h) in enumerate(links))
    desk, mob = lang_links(cur)
    return f"""<body id="page">
<a class="skip" href="#main">{t("Skip to content")}</a>
<header class="site-header">
  <a class="logo logo-h" href="{home or '#top'}" aria-label="{SITE_NAME} — {t('home')}">{logo(base)}<span class="logo-tip" aria-hidden="true">{t("Back to top ↑") if not home else t("← Home")}</span></a>
  <nav class="nav-desktop" aria-label="Main">{nav}</nav>
  <div class="head-right"><div class="prefs" role="group" aria-label="{t('Language and theme')}">{desk}{'<span class="pf-sep" aria-hidden="true"></span>' if desk else ''}<button class="theme-ic" type="button" role="switch" aria-checked="false" aria-label="{t('Dark mode')}"><span class="ti" aria-hidden="true"></span></button></div><a class="btn head-cta" href="{base}{pg('contact.html')}">{t("Let’s talk")}</a></div>
  <button class="menu-btn" type="button" aria-label="{t('Open menu')}">{t("Menu")}</button>
</header>
<div class="mobile-menu" aria-label="Menu"><a href="{base}index.html">{t("Home")}</a>{"".join(f'<a href="{h}"{cmark(n)}>{x}</a>' for n, (x, h) in enumerate(links))}<div class="mm-prefs">{mob}<button class="theme-ic mm-theme" type="button" role="switch" aria-checked="false" aria-label="{t('Dark mode')}"><span class="ti" aria-hidden="true"></span><span class="tm-l">{t("Dark mode")}</span></button></div></div>
"""


LANDING_ORDER = ["developers", "builders", "architects", "interiors", "luxury"]


def footer(base=""):
    col = lambda title, items: f'<div class="ft-col"><span class="ft-h mono">{title}</span>{"".join(f"<a href=\"{h}\">{x}</a>" for x, h in items)}</div>'
    explore = NAV(base)
    who = [(e(LANDINGS[k][LANG]["nav"]), f"{base}{pg(LANDINGS[k]['file'])}") for k in LANDING_ORDER if k in LANDINGS]
    svcs = [(e(sv["short"]), f"{base}{pg('services/' + sv['slug'] + '.html')}") for sv in SVCS[:4]]
    svcs.append((t("What it costs"), f"{base}{pg('3d-rendering-cost.html')}"))
    return f"""<footer class="site-footer ft2">
  <div class="wrap">
    <div class="ft-grid">
      <div class="ft-brand2">
        <a class="ft-logo" href="{base}index.html" aria-label="{SITE_NAME}">{logo(base)}</a>
        <p>{t("Architectural visualization and 3D renders")}</p>
        <a class="ft-pdf" href="{base}{pg('download-portfolio.html')}">{t("Portfolio PDF")} ↓</a>
        {mail_link("ft-pdf")}
      </div>
      {col(t("Explore"), explore)}
      {col(t("Who it’s for"), who)}
      {col(t("Services"), svcs)}
    </div>
    <div class="ft-bottom mono"><span>© 2026 {SITE_NAME}</span><a href="{MAIN_SITE}" target="_blank" rel="noopener">dsgn·dm UX/UI ↗</a><a href="#page">{t("Back to top ↑")}</a></div>
  </div>
  <div class="ft-giant" aria-hidden="true"></div>
</footer>
<a class="sticky-cta" href="{base}{pg('contact.html')}" aria-label="{t("Let’s talk")}">{t("Let’s talk")}</a>
<script src="{ab(base)}js/main.js" defer></script>
</body>
</html>
"""


def marks():
    return '<span class="mark tl"></span><span class="mark tr"></span><span class="mark bl"></span><span class="mark br"></span>'


# ---------------------------------------------------------------- home
def hero():
    """Full-width image hero: the featured projects crossfade behind the headline; the index below drives them."""
    def slide(p, n):
        if p.get("loop"):
            return (f'<video class="hx-img{" on" if n == 0 else ""}" data-loop src="{ab("")}assets/projects/{p["folder"]}/{p["loop"]}" poster="{img(p, "hero.jpg")}" '
                    f'muted loop playsinline preload="metadata" aria-label="{e(p["title"])}" width="2400" height="1350"></video>')
        return None
    imgs = "".join(
        slide(p, n) or f'<img class="hx-img{" on" if n == 0 else ""}" src="{img(p, "hero.jpg")}"{rs(p, "hero.jpg", "(max-width:900px) and (orientation:portrait) 170vh, 100vw")} alt="{e(p["title"])}" width="2400" height="1350"'
        f'{' fetchpriority="high"' if n == 0 else " loading=lazy"}>' for n, p in enumerate(MAJOR))
    items = "".join(
        f'<button class="hx-item" type="button" data-title="{e(p["title"])}" data-dims="{e(p["location"])}" data-href="{href(p)}" aria-label="{e(p["title"])}"></button>'
        for n, p in enumerate(MAJOR))
    return f"""<section class="hero hero-bleed" id="top">
  <h1 class="sr-only">{t("Architecture, seen <em>before</em> it’s built.").replace("<em>", "").replace("</em>", "")}</h1>
  <div class="hx-stage">
      <div class="hx-frame on-img">
        {imgs}
        <div class="hx-shade" aria-hidden="true"></div>
        <a class="hx-cap hx-l" href="#"><span class="hx-t"></span><span class="mono hx-d"></span><span class="hx-n" hidden></span></a>
        <div class="hx-list" style="--n:{len(MAJOR)}">{items}</div>
      </div>
  </div>
</section>"""


def spread(p, n):
    """Featured project card on the home: one frame whose images change with a soft horizontal wipe."""
    names = [x for x in ["hero.jpg", "exterior-01.jpg", "interior-01.jpg", "exterior-02.jpg", "interior-02.jpg"]
             if (ROOT / "assets" / "projects" / p["folder"] / x).exists()][:4]
    imgs = "".join(f'<img class="fc-img{" on" if k == 0 else ""}" src="{img(p, x)}"{rs(p, x, "(max-width:700px) 100vw, " + "50vw")} alt="{e(p["title"]) if k == 0 else ""}" width="1800" height="1200" loading="lazy">' for k, x in enumerate(names))
    dots = "".join(f'<i{" class=on" if k == 0 else ""}></i>' for k in range(len(names)))
    return f"""    <a class="fcard rv" href="{href(p)}" style="--d:{n}">
      <span class="fc-frame">{imgs}<span class="fc-shade" aria-hidden="true"></span>
        <span class="fc-cap"><span class="fc-dots" aria-hidden="true">{dots}</span><span class="fc-t">{e(p['title'])}</span><span class="mono fc-m">{e(p['location'])}</span><span class="fc-go" aria-hidden="true">→</span></span></span>
    </a>"""


def alt_thumbs(p, sizes, base=""):
    """Extra thumbnails for the projects filter: an interior view shown when filtering by interiors, and vice versa."""
    out = ""
    for k in ("int", "ext"):
        n = f"index_{k}.jpg"
        if (ROOT / "assets" / "projects" / p["folder"] / n).exists():
            out += f'<img class="alt alt-{k}" src="{img(p, n, base)}"{rs(p, n, sizes, base)} alt="" width="1200" height="800" loading="lazy">'
    return out


def pcard(p, base="", sizes="(max-width:700px) 100vw, (max-width:1100px) 50vw, 33vw", heading="h3", alts=False, pic="index.jpg"):
    """Project card used in every project grid: image, name, location and image count. No numbers."""
    count = len(p["exterior"]) + len(p["interior"])
    return f"""      <a class="pcard" href="{href(p, base)}" data-scope="{' '.join(k for k, ok in (('ext', p['exterior']), ('int', p['interior']), ('vid', p.get('video'))) if ok)}" data-n="{idx[p['slug']]}" data-title="{e(p['title'])}" data-loc="{e(p['location'])}" data-type="{e(t(p['type']))}">
        <span class="frame"><img src="{img(p, pic, base)}"{rs(p, pic, sizes, base)} alt="{e(p['title'])}" width="1200" height="800" loading="lazy">{alt_thumbs(p, sizes, base) if alts else ""}</span>
        <span class="pc-cap"><{heading} class="pc-t">{e(p['title'])}</{heading}><span class="ar" aria-hidden="true">→</span>
          <span class="mono pc-m">{typ(p)}{e(p['location'])}</span></span>
      </a>"""


def sorter():
    sort = "".join(f'<button class="ix-sort{" on" if k == "n" else ""}" type="button" data-sort="{k}" aria-pressed="{"true" if k == "n" else "false"}">{lbl}</button>' for k, lbl in (("n", t("Selection")), ("title", "A–Z"), ("loc", t("Location"))))
    return f'<div class="ix-sorts mono" role="group" aria-label="{t("Sort projects")}">{sort}</div>'

def work_card(p, n):
    c = p["card"]
    return f"""      <a class="work w{n + 1} rv" href="{href(p)}">
        <div class="frame"><img src="{img(p, 'card.jpg')}"{rs(p, 'card.jpg', '(max-width:900px) 100vw, 50vw')} alt="{e(p['title'])}" width="{c['w']}" height="{c['h']}" loading="lazy"></div>
        <div class="cap"><span class="mono n">{num(n + 1)}</span><h3>{e(p['title'])}</h3><span class="mono tag">{e(t(p['type']))} · {e(p['location'])}</span><p>{e(p['summary'])}</p></div>
      </a>"""


def row(p):
    return f"""      <a class="row" href="{href(p)}" data-img="{img(p, 'thumb.jpg')}">
        <span class="mono n">{num(idx[p['slug']])}</span>
        <div class="row-thumb"><img src="{img(p, 'thumb.jpg')}" alt="" width="480" height="320" loading="lazy"></div>
        <h3>{e(p['title'])}</h3>
        <span class="mono type">{e(t(p['type']))}</span>
        <span class="mono loc">{e(p['location'])}</span>
        <span class="ar">↗</span>
      </a>"""


def portrait(base=""):
    """Studio portrait: line drawing rebuilt with WebGL particles (js/main.js, .pp). The drawing itself is the fallback."""
    src = f"{ab(base)}assets/brand/{PORTRAIT}"
    return f"""<div class="frame pp" data-src="{src}">
        <img class="pp-still" src="{src}" alt="" width="1230" height="1279" loading="lazy">
        <canvas aria-hidden="true"></canvas></div>"""


def archive_section(rows):
    """Minor projects list. Omitted entirely while there are none."""
    if not MINOR:
        return ""
    return f"""<section id="archive" style="padding-top:0">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({t("Archive")})</span><h2 class="display">{t("More<br>projects")}</h2></div>
      <a class="mono ulink" href="{pg("projects.html")}">{t("All projects →")}</a></div>
    <div class="list rv">
{rows}
    </div>
  </div>
</section>
<div class="preview" aria-hidden="true"><img alt="" src="" width="480" height="320"></div>"""


def teaser(label, text, link, link_label, items=""):
    """One quiet line on the home that points to a full page."""
    return f"""<section class="teaser">
  <div class="wrap tz rv">
    <span class="mono label">({label})</span>
    <div class="tz-body"><p class="tz-lead">{text}</p>{items}<a class="mono ulink" href="{link}">{link_label}</a></div>
  </div>
</section>"""


# Home: before/after comparison. "placeholder": True while the clay pass is a stand-in generated from the final render.
HOME_COMPARE = {"project": "quinta-atlantica", "clay": "pass-clay.jpg", "final": "hero.jpg", "placeholder": True}
# Home: a full-width image pause between blocks (project folder, image)
HOME_PAUSE = ("novalinas", "exterior-03.jpg")


def statement():
    return f"""<section class="statement">
  <div class="wrap"><p class="st-line rv">{t("Architectural visualization from Santander — light, material and calm.")}</p></div>
</section>"""


def compare_block():
    c = HOME_COMPARE
    p = next((x for x in DATA if x["folder"] == c["project"]), None)
    if not p or not (ROOT / "assets" / "projects" / p["folder"] / c["clay"]).exists():
        return ""
    note = f'<span class="mono phold ba-note">[ {t("clay pass pending")} ]</span>' if c.get("placeholder") else ""
    return f"""<section class="compare">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({t("Process")})</span><h2 class="display">{t("From model to image")}</h2></div>{note}</div>
    <div class="ba rv" style="--x:50%">
      <img class="ba-final" src="{img(p, c['final'])}"{rs(p, c['final'], '100vw')} alt="{e(p['title'])} — {t('final render')}" width="2400" height="1350" loading="lazy">
      <img class="ba-clay" src="{img(p, c['clay'])}"{rs(p, c['clay'], '100vw')} alt="{e(p['title'])} — {t('clay model')}" width="2400" height="1350" loading="lazy">
      <span class="ba-line" aria-hidden="true"><span class="ba-knob">↔</span></span>
      <span class="mono ba-l">{t("Clay")}</span><span class="mono ba-r">{t("Final")}</span>
      <input class="ba-range" type="range" min="0" max="100" value="50" aria-label="{t("Compare clay model and final render")}">
    </div>
  </div>
</section>"""


def figures():
    """Key figures told as one sentence; the numbers are highlighted and count up when they appear."""
    def val(v):
        if v.strip().startswith("["):
            return f'<span class="ph">{e(v)}</span>'
        d = "".join(ch for ch in v if ch.isdigit())
        rest = v.replace(d, "", 1) if d else v
        return f'<span class="cnt" data-to="{d}" data-pad="{len(d)}">{d}</span>{e(rest)}' if d else e(v)
    v = [f"<b>{val(x['value'])}</b>" for x in SITE["stats"][:2]]
    if LANG == "es":
        line = f"Más de {v[0]} años visualizando arquitectura y más de {v[1]} proyectos 3D para clientes de toda España e internacionales: algunos de los estudios de arquitectura más prestigiosos, promotoras inmobiliarias y constructoras."
    else:
        line = f"Over {v[0]} years visualizing architecture and over {v[1]} 3D projects for clients across Spain and abroad: some of the most prestigious architecture studios, real-estate developers and construction companies."
    return f"""<section class="numbers f3">
  <div class="wrap"><span class="mono label">({t("In figures")})</span>
    <p class="f3-p rv">{line}</p>
  </div>
</section>"""


def pause():
    folder, name = HOME_PAUSE
    p = next((x for x in DATA if x["folder"] == folder), None)
    if not p or not (ROOT / "assets" / "projects" / folder / name).exists():
        return ""
    return f"""<a class="pause" href="{href(p)}" aria-label="{e(p['title'])}"><img src="{img(p, name)}"{rs(p, name, '100vw')} alt="{e(p['title'])}" width="2400" height="1350" loading="lazy"><span class="mono pause-cap">{e(p['title'])} · {e(p['location'])}</span></a>"""


def service_pic(n, sv):
    """Image used for a service: a render from the work that fits it."""
    pr = MAJOR[n % len(MAJOR)] if n < 3 else MAJOR[1 % len(MAJOR)]
    pic = "interior-03.jpg" if "interior" in sv["slug"] else ("exterior-03.jpg" if "animation" in sv["slug"] else ("hero.jpg" if n >= 3 else "exterior-01.jpg"))
    if not (ROOT / "assets" / "projects" / pr["folder"] / pic).exists():
        pic = "hero.jpg"
    return pr, pic


SERVICE_PICS = [("infantes-15", "exterior-01.jpg"), ("penaherbosa-27", "interior-01.jpg"), ("amura", "hero.jpg"), ("abra-de-la-marina", "exterior-07.jpg")]


SVC_SCOPE = {"exterior-visualization": ("ext", lambda p: bool(p["exterior"])),
             "interior-visualization": ("int", lambda p: bool(p["interior"])),
             "architectural-animation": ("vid", lambda p: bool(p.get("video")))}


def svc_work(sv):
    """(filter key, number of projects) for a service, or None."""
    if sv["slug"] not in SVC_SCOPE:
        return None
    k, f = SVC_SCOPE[sv["slug"]]
    n = sum(1 for p in DATA if f(p))
    return (k, n) if n else None


def services_strip():
    """Home: services as an accordion. One open at a time: description, an image from the work and a link."""
    rows = []
    for n, sv in enumerate(SVCS[:4]):
        f, pic = SERVICE_PICS[n] if n < len(SERVICE_PICS) else ("", "")
        pr = next((x for x in DATA if x["folder"] == f), None)
        if not pr or not (ROOT / "assets" / "projects" / f / pic).exists():
            pr, pic = service_pic(n, sv)
        op = n == 0
        rows.append(f"""      <div class="s1-row{' open' if op else ''}">
        <button class="s1-h" type="button" aria-expanded="{'true' if op else 'false'}" aria-controls="s1-{n}"><span class="s1-n">{n + 1:02d}</span><span class="s1-t">{e(sv['short'])}</span><span class="s1-x" aria-hidden="true"></span></button>
        <div class="s1-b" id="s1-{n}"><div class="s1-bi">
          <div class="s1-txt"><p>{e(sv['lead'])}</p><span class="s1-links"><a class="ulink" href="{pg('services/' + sv['slug'] + '.html')}">{t("Learn more")} →</a>{(lambda w: f'<a class="ulink s1-work" href="{pg("projects.html")}#{w[0]}">{t("See {n} projects").replace("{n}", str(w[1]))} →</a>' if w else "")(svc_work(sv))}</span></div>
          <ul class="chips">{"".join(f"<li>{e(x)}</li>" for x in sv["includes"])}</ul>
        </div></div>
      </div>""")
    return f"""<section class="svc-list s1">
  <div class="wrap">
    <div class="sl-top rv"><span class="mono label">({t("Services")})</span><a class="mono ulink" href="{pg('services.html')}">{t("All services →")}</a></div>
    <div class="s1-list rv">
{chr(10).join(rows)}
    </div>
  </div>
</section>"""


PF_STYLE = "strip"  # home portfolio band: "strip" (dark band, moving page strip) | "row" (one large link line with fanned pages)


def portfolio_band(base=""):
    """Home: download the portfolio PDF (made from the site by tools/make_pdf.py)."""
    other = "en" if LANG == "es" else "es"
    f = ROOT / pdf_name()
    size = f" · {f.stat().st_size / 1e6:.0f} MB" if f.exists() else ""
    pages = 4 + len(DATA) + len(PRINT_FULL)
    meta = f"PDF · {pages} {t('pages')}{size}"
    href, href_o = f"{base}{pg('download-portfolio.html')}", f"{ab(base)}{loc('download-portfolio.html', other)}"
    other_l = "English version" if other == "en" else "Versión en español"
    thumbs = [f"{ab(base)}assets/brand/portfolio-p{k}.jpg" for k in range(1, 8) if (ROOT / "assets" / "brand" / f"portfolio-p{k}.jpg").exists()]
    if PF_STYLE == "row":
        fan = "".join(f'<img src="{u}" alt="" width="800" height="450" loading="lazy" style="--k:{k}">' for k, u in enumerate(thumbs[:3]))
        return f"""<section class="pf-row">
  <div class="wrap">
    <a class="pfr rv" href="{href}">
      <span class="pfr-l"><span class="mono label">({t("Portfolio PDF")})</span><span class="pfr-t">{t("Download the portfolio")} <span class="ar">↓</span></span><span class="pfr-m mono">{meta}</span></span>
      <span class="pfr-fan" aria-hidden="true">{fan}</span>
    </a>
    <a class="pfr-o mono ulink" href="{href_o}">{other_l} ↓</a>
  </div>
</section>"""
    strip = "".join(f'<img src="{u}" alt="" width="800" height="450" loading="lazy">' for u in thumbs)
    return f"""<section class="pf-strip">
  <div class="wrap pfs-top rv">
    <div><span class="mono label">({t("Portfolio PDF")})</span><h2 class="pfs-h">{t("The portfolio, in one PDF")}</h2></div>
    <div class="pfs-r"><p>{t("A selection of projects, services and process, ready to share with your team or your client.")}</p>
      <div class="pf-acts"><a class="btn" href="{href}">{t("Download PDF")} <span class="ar">↓</span></a><a class="ulink" href="{href_o}">{other_l} ↓</a></div>
      <span class="pf-meta mono">{meta}</span></div>
  </div>
  <a class="pfs-track" href="{href}" download aria-label="{t("Download PDF")}"><span class="pfs-run">{strip}{strip}</span></a>
</section>"""


def pricing_hook():
    return f"""<section class="price-hook">
  <div class="wrap ph-row rv">
    <div><span class="mono label">({t("Process")})</span>
      <p class="ph-lead">{t("From the first plans to the final image, in seven clear steps.")}</p></div>
    <a class="btn" href="{pg('process.html')}">{t("See the process")} <span class="ar">→</span></a>
  </div>
</section>"""


HOME_STACK = ["villas-de-quintana", "penaherbosa-27", "abra-de-la-marina", "acacio"]
HOME_CLIPS = [("acacio", 1, "exterior-07.jpg"), ("penaherbosa-27", 2, "interior-12.jpg"), ("villas-de-quintana", 3, "hero.jpg"), ("penaherbosa-27", 4, "interior-07.jpg")]  # home hero: (project, clip assets/lanzamiento/hero-N-960|1600.mp4, still for phones held upright); empty = still images of HOME_STACK
HOME_HERO_IMG = {"acacio": "exterior-07.jpg"}  # image used in the home hero when it is not the project's hero.jpg  # projects on the home, in this order


HOME_MORE_SKIP = ["barlovento"]  # projects left out of the home grid (still in Projects)
HOME_MORE_MAX = 7  # tiles in the home grid before the orange "All projects" tile


def more_work(skip):
    """Home, right after the stacked screens: the rest of the work as a compact grid, so the size of the portfolio is visible."""
    rest = [p for p in DATA if p["folder"] not in skip and p["folder"] not in HOME_MORE_SKIP][:HOME_MORE_MAX]
    tiles = "\n".join(f"""      <a class="mw-c" href="{href(p)}">
        <span class="mw-f"><img src="{img(p, 'index.jpg')}"{rs(p, 'index.jpg', '(max-width:700px) 72vw, (max-width:1100px) 33vw, 25vw')} alt="{e(p['title'])}" width="1200" height="800" loading="lazy"></span>
        <span class="mw-t">{e(p['title'])}</span><span class="mw-m">{e(p['location'])}</span>
      </a>""" for p in rest)
    return f"""<section class="more-work">
  <div class="wrap">
    <div class="mw-head rv">
      <h2 class="mw-h">{t("More work")}</h2>
      <a class="mw-all" href="{pg('projects.html')}"><span class="mw-n">{len(DATA)}</span><span class="mw-l">{t("projects")}<br>{t("See them all")} <span class="ar">→</span></span></a>
    </div>
    <div class="mw-grid rv">
{tiles}
      <a class="mw-c mw-end" href="{pg('projects.html')}"><span class="mw-f"><span class="mw-endin"><span class="mw-n">{len(DATA)}</span><span>{t("All projects")} <span class="ar">→</span></span></span></span></a>
    </div>
  </div>
</section>"""


def hero_slider():
    """Home: one full-screen hero that cycles through the featured projects, one image each (js/main.js, .hs)."""
    clips = [(next(x for x in DATA if x["folder"] == f), n, st) for f, n, st in HOME_CLIPS
             if any(x["folder"] == f for x in DATA) and (ROOT / "assets" / "lanzamiento" / f"hero-{n}.jpg").exists()]
    if clips:
        # two sets: video for wide screens, still image (with the slow pan) for phones held upright; js/main.js uses the visible one
        B = ab("")
        stack = [p for p, _, _ in clips]
        on = lambda k: " on intro" if k == 0 else ""
        stills = "".join(f'<img class="stk-img hs-still{on(k)}" src="{img(p, st)}"{rs(p, st, "170vh")} alt="{e(p["title"])}" loading="lazy" decoding="async">' for k, (p, n, st) in enumerate(clips))  # lazy: hidden on wide screens, so not downloaded there
        vids = "".join(f'<video class="stk-img hs-v{on(k)}" muted playsinline preload="none" data-src="{B}assets/lanzamiento/hero-{n}" '
                       f'style="background-image:url({B}assets/lanzamiento/hero-{n}.jpg)" aria-label="{e(p["title"])}"></video>' for k, (p, n, st) in enumerate(clips))
        ims = stills + vids
        return hero_markup(stack, ims, skip=list(dict.fromkeys(p["folder"] for p in stack)))
    stack = [next(x for x in DATA if x["folder"] == f) for f in HOME_STACK if any(x["folder"] == f for x in DATA)]
    hi = lambda p: HOME_HERO_IMG.get(p["folder"], "hero.jpg")
    ims = "".join(f'<img class="stk-img{" on intro" if k == 0 else ""}" src="{img(p, hi(p))}"{rs(p, hi(p), "(max-width:900px) and (orientation:portrait) 170vh, 100vw")} alt="{e(p["title"])}" width="2400" height="1350"{" fetchpriority=\"high\"" if k == 0 else " loading=\"lazy\""} decoding="async">' for k, p in enumerate(stack))
    return hero_markup(stack, ims, skip=[p["folder"] for p in stack])


def hero_markup(stack, ims, skip):
    segs = "".join(f'<button type="button" class="hs-s{" on" if k == 0 else ""}" data-i="{k}" aria-label="{e(p["title"])}"><i></i></button>' for k, p in enumerate(stack))
    titles = "".join(f'<a class="hs-t{" on" if k == 0 else ""}" href="{href(p)}"{"" if k == 0 else " tabindex=\"-1\" aria-hidden=\"true\""}><span class="stk-t">{e(p["title"])}</span><span class="stk-go">{t("View project")} <span aria-hidden="true">→</span></span></a>' for k, p in enumerate(stack))
    return f"""<section class="hs on-img" id="top">
  <span class="stk-in">{ims}</span><span class="hx-shade" aria-hidden="true"></span>
  <div class="hs-cap">
    <h1 class="hs-h1">{t("Architectural visualization and 3D renders")}</h1>
    <div class="hs-segs" role="group" aria-label="{t("Featured")}">{segs}</div>
    <div class="hs-row"><div class="hs-titles">{titles}</div></div>
  </div>
</section>
{more_work(skip)}"""


def work_stack(n_max=4):
    """Home: the featured projects as full screens that stack over each other while scrolling (js/main.js, .stk).
    The first screen is the opening of the site; a hint invites to scroll."""
    def pics(p):
        c = ["hero.jpg", "exterior-01.jpg", "interior-01.jpg", "exterior-02.jpg", "interior-02.jpg"]
        return [x for x in c if (ROOT / "assets" / "projects" / p["folder"] / x).exists()][:4]
    items = []
    stack = [next(x for x in DATA if x["folder"] == f) for f in HOME_STACK if any(x["folder"] == f for x in DATA)]
    for n, p in enumerate(stack[:n_max]):
        ims = "".join(f'<img class="stk-img{" on" if k == 0 else ""}{" intro" if n == 0 and k == 0 else ""}" src="{img(p, x)}"{rs(p, x, "(max-width:900px) and (orientation:portrait) 170vh, 100vw")} '
                      f'alt="{e(p["title"]) if k == 0 else ""}" width="2400" height="1350"{"" if n == 0 and k == 0 else ' loading="lazy"'} decoding="async"'
                      f'{' fetchpriority="high"' if n == 0 and k == 0 else ""}>' for k, x in enumerate(pics(p)))
        hint = ""
        items.append(f'''    <a class="stk-item on-img{" stk-first" if n == 0 else ""}" href="{href(p)}" style="z-index:{n + 1}">
      <span class="stk-in">{ims}</span><span class="stk-dim" aria-hidden="true"></span><span class="hx-shade" aria-hidden="true"></span>
      <span class="stk-cap"><span class="stk-t">{e(p["title"])}</span><span class="stk-go">{t("View project")} <span aria-hidden="true">→</span></span></span>{hint}
    </a>''')
    gap = '\n    <div class="stk-gap" aria-hidden="true"></div>\n'
    return f'''<section class="stk-sec" id="top">
  <h1 class="sr-only">{t("archviz·dm — Architectural visualization")}</h1>
  <div class="stk" id="work">
{gap.join(items)}{gap}  </div>
  <nav class="stk-rail" aria-label="{t("Featured")}">{"".join(f'<button type="button" class="sr-b{" on" if k == 0 else ""}" data-i="{k}" aria-label="{e(p["title"])}">' + "".join('<i class="sr-s" aria-hidden="true"></i>' for _ in pics(p)) + '</button>' for k, p in enumerate(stack[:n_max]))}</nav>
  <div class="stk-ov">
    <button class="stk-next" type="button" data-next="1" aria-label="{t("Scroll to see more")}"><i aria-hidden="true"><svg viewBox="0 0 24 24" width="20" height="20"><path d="M12 4v15M6 13l6 6 6-6" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg></i></button>
  </div>
</section>
{more_work([p["folder"] for p in stack[:n_max]])}'''


def index_page():
    works = "\n".join(spread(p, n) for n, p in enumerate(MAJOR[:6]))
    svc_items = '<p class="tz-list mono">' + "".join(f'<a href="{pg("services/" + x["slug"] + ".html")}">{e(x["short"])}</a>' for x in SVCS[:4]) + "</p>"
    return head(t("archviz·dm — Architectural visualization"),
                t("Architectural visualization: stills, animation and sales material for architects, developers and interior designers."),
                path="index.html", ld=[org_ld()]) + header(cur="index.html") + f"""
<main id="main">
{hero_slider()}


{figures()}


{services_strip()}

{pricing_hook()}

{portfolio_band()}

{contact_section()}
</main>
""" + footer()


def contact_section(base=""):
    """Slim call to action at the end of every page; the full details and form live on the contact page."""
    return f"""<section class="cta-band">
  <div class="wrap cta-row rv">
    <p class="display">{t("Have a project in <em>mind?</em>")}</p>
    <a class="btn" href="{base}{pg('contact.html')}">{t("Let’s talk")} <span class="ar">→</span></a>
  </div>
</section>"""


def contact_full(base=""):
    return f"""<section id="contact" class="contact">
  <div class="wrap">
    <span class="mono label">({t("Contact")})</span>
    <h2 class="display rv">{t("Have a project in <em>mind?</em>")}</h2>
    <div class="contact-grid rv">
      <p class="contact-lead">{t("Send plans, a location and a deadline. You will receive a closed proposal with a week-by-week schedule.")}</p>
      {f'<p class="contact-mail">{t("Prefer email? Write to")} {mail_link("ulink")}</p>' if PUBLIC_EMAIL else ""}
    </div>
    {quote_form()}
  </div>
</section>"""


def contact_page():
    return head(t("Contact — archviz·dm"), t("Send plans, a location and a deadline. You will receive a closed proposal with a week-by-week schedule."),
                path="contact.html", ld=[crumbs([(t("Home"), "index.html"), (t("Contact"), "contact.html")])]) + header("", home="index.html", cur="contact.html") + f"""
<main id="main" class="contact-page">
{contact_full().replace('<h2 class="display rv">', '<h1 class="display rv">', 1).replace('</h2>', '</h1>', 1)}
</main>
""" + footer("")


NOINDEX = '<meta name="robots" content="noindex">'


def msg_page(path, title, label, h1, body, acts, extra="", aside=""):
    """Small utility pages (form sent, portfolio download): real pages so Vercel Web Analytics counts them as conversions."""
    two = " msg-2" if aside else ""
    return (head(title, title, path=path) + header("", home="index.html", cur=path)).replace('<meta charset="utf-8">', '<meta charset="utf-8">\n' + NOINDEX, 1) + f"""
<main id="main" class="msg-page"{extra}>
  <section class="wrap msg{two}">
    <div class="msg-t">
      {f'<a class="msg-back mono ulink" href="index.html" data-back>← {t("Back")}</a>' if aside else ""}
      <span class="mono label">({label})</span>
      <h1 class="display">{h1}</h1>
      <div class="msg-b">{body}</div>
      <div class="msg-acts">{acts}</div>
    </div>{aside}
  </section>
</main>
""" + footer("")


def pdf_aside():
    """Download page: the portfolio cover and a few of its pages, so the visitor sees what is arriving."""
    B = ab("")
    pages = "".join(f'<img src="{B}assets/brand/portfolio-p{k}.jpg" alt="" width="800" height="450" loading="lazy">'
                    for k in range(1, 5) if (ROOT / "assets" / "brand" / f"portfolio-p{k}.jpg").exists())
    return (f'\n    <div class="msg-a"><img class="msg-cov" src="{B}assets/brand/portfolio-cover.jpg" alt="{t("Portfolio PDF")}" width="1200" height="675">'
            f'<div class="msg-pages">{pages}</div></div>')


def thanks_page():
    return msg_page("thanks.html", t("Message sent — archviz·dm"), t("Message sent"), t("Thank you."),
                    f'<p>{t("Your message has arrived. I will get back to you soon.")}</p>',
                    f'<a class="btn" href="{pg("projects.html")}">{t("See projects")} <span class="ar">→</span></a><a class="ulink" href="index.html">{t("Back to home")}</a>')


def download_page():
    other = "en" if LANG == "es" else "es"
    f = ROOT / pdf_name()
    size = f" · {f.stat().st_size / 1e6:.0f} MB" if f.exists() else ""
    pdf = f"{ab('')}{pdf_name()}"
    other_l = "English version" if other == "en" else "Versión en español"
    return msg_page("download-portfolio.html", t("Portfolio PDF — archviz·dm"), t("Portfolio PDF"), t("Your download has started."),
                    f'<p>{t("If it does not start on its own, download it here:")} <a class="ulink" href="{pdf}" download>{pdf_name()}</a> <span class="mono muted">PDF{size}</span></p>'
                    f'<p class="mono"><a class="ulink" href="{ab("")}{pdf_name(other)}" download>{other_l} ↓</a></p>',
                    f'<a class="btn" href="{pg("projects.html")}">{t("See projects")} <span class="ar">→</span></a><a class="ulink" href="{pg("contact.html")}">{t("Let’s talk")}</a>',
                    extra=f' data-autodl="{pdf}"', aside=pdf_aside())


# ---------------------------------------------------------------- cost guide (SEO page, not in the main menu)
COST_IMGS = [("villas-de-quintana", "hero.jpg"), ("penaherbosa-27", "interior-12.jpg"), ("la-gerra", "exterior-01.jpg"), ("acacio", "exterior-07.jpg")]
COST = {
    "en": {
        "title": "How much does a 3D architectural render cost? — archviz·dm",
        "desc": "What the price of a 3D architectural render depends on, what is always included and what to send for a closed quote. Architectural visualization from northern Spain for clients in Spain and abroad, in English and Spanish.",
        "crumb": "Cost", "label": "Cost", "h1": "What a 3D render costs",
        "lead": "There is no single price for a 3D architectural render: it depends on the type of image, how many you need, the documentation you have, the surroundings, the deadline and where the images will be used. With your plans and the list of views, you get a closed proposal in writing, with the price and a week-by-week schedule, before any work starts.",
        "types_l": "Types of image", "types_h": "Not every image takes the same work",
        "types": [("Exterior", "Facade, plot, vegetation and street."), ("Interior", "Furniture, styling and natural light."), ("Aerial", "The whole development and its setting."), ("Night", "A second lighting set-up, inside and out.")],
        "f_l": "What affects the price", "f_h": "Seven things that set the price",
        "factors": [
            ("Type of image", "An exterior needs the plot, vegetation and street; an interior needs furniture and styling; an aerial view needs a much larger setting; a night view needs its own lighting."),
            ("Number of images", "The model is built once and every view uses it, so each additional image takes less work than the first. A set is the most efficient way to present a development."),
            ("Documentation", "Plans, elevations, sections and a materials specification mean less to interpret. A ready 3D model saves time; sketches or an early design are possible too, with the level of detail agreed at the start."),
            ("Surroundings and detail", "Landscaping, neighbouring buildings, views, people and furniture add realism, and work. We agree for each view what it needs to show."),
            ("Photo-integration", "Placing the building in a real photograph needs the photo and a site reference."),
            ("Delivery schedule", "Work is usually delivered in milestones: first the exterior images, then the interiors, then the video and, finally, the sales material such as the logo, brochures or site hoardings. Tight schedules are possible but may change the price, so tell me the dates at the start."),
            ("Use of the images", "A site hoarding, a brochure, a sales website or a competition board need different sizes and framings. Animation depends on its length and the number of shots, and is produced from the same model as the stills."),
        ],
        "set_l": "Single image or set", "set_h": "One image or a full set",
        "set": [("A single image", "For a competition, a cover, a hoarding or a first presentation to the client. One view, worked in detail."),
                ("A set of images", "For selling a development: exteriors, interiors and, if needed, aerial and night views, plus colour plans. One model, consistent light, every room the buyer will ask about.")],
        "inc_h": "Always included", "need_h": "What I need from you",
        "reg_l": "Where I work", "reg_h": "From northern Spain, for clients anywhere",
        "reg_p": ["I work in English and Spanish with architects, developers and interior designers in Spain and abroad. The whole process runs online: documents by email, numbered previews to review online and digital delivery of the final files.",
                  "Most of the projects in this portfolio are in Cantabria, in northern Spain; I also work for Asturias, the Basque Country and the rest of the country. If you are nearby, we can meet in person."],
        "reg_list": "Projects in", "cta": "Ask for a quote",
        "faq": [
            ("How much does a 3D architectural render cost?", "It depends on the type of image, the number of images, the documentation, the surroundings, the deadline and the final use. Each project gets a closed proposal in writing, with the price and a week-by-week schedule, before work starts."),
            ("Do you work with international clients?", "Yes. I work in English and Spanish, and the whole process runs online: documents by email, numbered previews to review and digital delivery of the final files, wherever the project is."),
            ("Is it cheaper to order several images?", "Per image, yes: the 3D model is built once and every view uses it, so each additional image takes less work than the first."),
            ("Are revisions charged?", "Two revision rounds are included in the price. Changes to the design itself mean rebuilding parts of the model, so I quote them separately and tell you before doing any extra work."),
            ("How long does it take?", "It depends on the number of images and their complexity. Work is delivered in milestones (exteriors, interiors, video and sales material) and every proposal includes a week-by-week schedule with a delivery date for each one."),
            ("Do you work in Asturias and the Basque Country?", "Yes. The work is done remotely: documents by email, numbered previews to review online and digital delivery of the final files. The same applies to the rest of Spain."),
            ("What does an architectural animation cost?", "It depends on its length and the number of shots. It is produced from the same model as the stills, so ordering both together makes the most of the work."),
            ("What do I need to ask for a quote?", "Plans, the materials specification, the location and, if available, a photo or drone view of the site, plus the deadline and where the images will be used."),
        ],
    },
    "es": {
        "title": "Cuánto cuesta una infografía 3D — archviz·dm",
        "desc": "De qué depende el precio de una infografía 3D, qué incluye siempre y qué enviar para recibir un presupuesto cerrado. Visualización arquitectónica para Cantabria, Asturias, País Vasco, el resto de España y clientes internacionales.",
        "crumb": "Precio", "label": "Precio", "h1": "Cuánto cuesta una infografía 3D",
        "lead": "No hay un precio único para una infografía 3D: depende del tipo de imagen, de cuántas necesitas, de la documentación que tengas, del entorno, del plazo y de dónde se van a usar. Con tus planos y la lista de vistas recibes una propuesta cerrada por escrito, con el precio y un calendario semana a semana, antes de empezar.",
        "types_l": "Tipos de imagen", "types_h": "No todas las imágenes llevan el mismo trabajo",
        "types": [("Exterior", "Fachada, parcela, vegetación y calle."), ("Interior", "Mobiliario, decoración y luz natural."), ("Aérea", "La promoción entera y su entorno."), ("Nocturna", "Una segunda iluminación, dentro y fuera.")],
        "f_l": "Qué influye en el precio", "f_h": "Siete cosas que marcan el precio",
        "factors": [
            ("Tipo de imagen", "Un exterior necesita la parcela, la vegetación y la calle; un interior, mobiliario y decoración; una vista aérea, un entorno mucho mayor; una vista nocturna, su propia iluminación."),
            ("Número de imágenes", "El modelo se construye una vez y todas las vistas lo aprovechan, así que cada imagen adicional lleva menos trabajo que la primera. Un conjunto es la forma más eficiente de presentar una promoción."),
            ("Documentación", "Plantas, alzados, secciones y memoria de materiales significan menos cosas que interpretar. Un modelo 3D ya preparado ahorra tiempo; también se puede partir de bocetos o de un diseño inicial, acordando el nivel de detalle al principio."),
            ("Entorno y detalle", "Paisajismo, edificios vecinos, vistas, personas y mobiliario dan realismo, y también trabajo. Acordamos en cada vista qué tiene que enseñar."),
            ("Integración fotográfica", "Colocar el edificio en una fotografía real requiere la foto y una referencia del solar."),
            ("Plazo de entrega", "Normalmente el trabajo se entrega por hitos: primero las imágenes exteriores, después las interiores, a continuación el vídeo y, por último, el material de venta, como el logo, los catálogos o las vallas de obra. Los plazos ajustados son posibles, pero pueden cambiar el precio, así que dime las fechas desde el principio."),
            ("Uso de las imágenes", "Una valla de obra, un folleto, la web de venta o un panel de concurso piden tamaños y encuadres distintos. Una animación depende de su duración y del número de planos, y se hace con el mismo modelo que las imágenes."),
        ],
        "set_l": "Imagen suelta o conjunto", "set_h": "Una imagen o un conjunto",
        "set": [("Una imagen", "Para un concurso, una portada, una valla o una primera presentación al cliente. Una vista, trabajada a fondo."),
                ("Un conjunto de imágenes", "Para vender una promoción: exteriores, interiores y, si hace falta, vistas aéreas y nocturnas, además de planos en color. Un solo modelo, la misma luz y todas las estancias por las que preguntará el comprador.")],
        "inc_h": "Siempre incluido", "need_h": "Qué necesito de ti",
        "reg_l": "Dónde trabajo", "reg_h": "Cantabria, Asturias, País Vasco y el resto de España",
        "reg_p": ["La mayoría de los proyectos de este portfolio están en Cantabria. Si estás cerca, podemos vernos en persona.",
                  "En Asturias, el País Vasco y el resto de España el trabajo se organiza igual: documentación por email, vistas numeradas para revisar en línea y entrega digital.",
                  "También trabajo en inglés con clientes internacionales, con el mismo proceso en remoto."],
        "reg_list": "Proyectos en", "cta": "Pedir presupuesto",
        "faq": [
            ("¿Cuánto cuesta una infografía 3D?", "Depende del tipo de imagen, del número de imágenes, de la documentación, del entorno, del plazo y del uso final. Cada proyecto recibe una propuesta cerrada por escrito, con el precio y un calendario semana a semana, antes de empezar."),
            ("¿Sale más barato encargar varias imágenes?", "Por imagen, sí: el modelo 3D se construye una vez y todas las vistas lo aprovechan, así que cada imagen adicional lleva menos trabajo que la primera."),
            ("¿Se cobran las revisiones?", "El precio incluye dos rondas de revisión. Los cambios en el propio diseño obligan a rehacer partes del modelo, así que los presupuesto aparte y te aviso antes de hacer ningún trabajo extra."),
            ("¿Cuánto se tarda?", "Depende del número de imágenes y de su complejidad. El trabajo se entrega por hitos (exteriores, interiores, vídeo y material de venta) y cada propuesta incluye un calendario semana a semana con la fecha de entrega de cada uno."),
            ("¿Trabajas con clientes internacionales?", "Sí. Trabajo en inglés y en español, y todo el proceso se hace en remoto: documentación por email, vistas numeradas para revisar y entrega digital de los archivos finales, esté donde esté el proyecto."),
            ("¿Trabajas en Asturias y el País Vasco?", "Sí. El trabajo se hace en remoto: documentación por email, vistas numeradas para revisar en línea y entrega digital de los archivos finales. Igual que en el resto de España."),
            ("¿Cuánto cuesta una animación arquitectónica?", "Depende de su duración y del número de planos. Se hace con el mismo modelo que las imágenes, así que encargar las dos cosas juntas aprovecha mejor el trabajo."),
            ("¿Qué necesito para pedir presupuesto?", "Planos, memoria de materiales, la ubicación y, si la tienes, una foto o vista de dron del solar, además de la fecha de entrega y dónde se usarán las imágenes."),
        ],
    },
}


def cost_page():
    c = COST[LANG]
    Pj = lambda f: next(p for p in DATA if p["folder"] == f)
    P = SITE["pricing"]
    types = "".join(f'<figure class="ct-ty rv"><span class="ct-f"><img src="{img(Pj(f), n)}"{rs(Pj(f), n, "(max-width:700px) 50vw, 25vw")} alt="{e(h)} · {e(Pj(f)["title"])}" loading="lazy"></span>'
                    f'<figcaption><b>{e(h)}</b><span>{e(d)}</span></figcaption></figure>' for (f, n), (h, d) in zip(COST_IMGS, c["types"]))
    factors = "".join(f'<li class="ct-r rv"><span class="ct-n">{k + 1:02d}</span><h3>{e(h)}</h3><p>{e(d)}</p></li>' for k, (h, d) in enumerate(c["factors"]))
    sets = "".join(f'<div class="ct-set rv"><span class="mono label">({k + 1:02d})</span><h3>{e(h)}</h3><p>{e(d)}</p></div>' for k, (h, d) in enumerate(c["set"]))
    places = sorted({p["location"].split(",")[0] for p in DATA})
    faqs = "\n".join(f'        <details><summary><span class="mono n">{num(n + 1)}</span>{e(q)}</summary><p>{e(a)}</p></details>' for n, (q, a) in enumerate(c["faq"]))
    fld = {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": LANG,
           "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in c["faq"]]}
    svc = {"@context": "https://schema.org", "@type": "Service", "name": c["h1"], "serviceType": t("Architectural visualization"),
           "provider": {"@type": "ProfessionalService", "name": SITE_NAME, "url": canon("index.html", LANG)},
           "areaServed": ["Cantabria", "Asturias", t("Basque Country"), t("Spain"), "Europe"], "availableLanguage": ["es", "en"], "description": c["desc"]}
    check = '<span class="deal-i"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>'
    return head(c["title"], c["desc"], path="3d-rendering-cost.html",
                ld=[crumbs([(t("Home"), "index.html"), (t("Services"), "services.html"), (c["crumb"], "3d-rendering-cost.html")]), fld, svc]) + header("", home="index.html", cur="3d-rendering-cost.html") + f"""
<main id="main" class="cost-page">
<section class="p-top">
  <div class="wrap">
    {crumb_nav([(t("Home"), "index.html"), (t("Services"), pg("services.html")), (c["crumb"], None)])}
    <h1 class="display">{e(c["h1"])}</h1>
    <p class="lead rv ct-lead">{e(c["lead"])}</p>
  </div>
</section>

<section style="padding-top:0">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({e(c["types_l"])})</span><h2 class="display">{e(c["types_h"])}</h2></div></div>
    <div class="ct-types">{types}</div>
  </div>
</section>

<section>
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({e(c["f_l"])})</span><h2 class="display">{e(c["f_h"])}</h2></div></div>
    <ol class="ct-list">{factors}</ol>
  </div>
</section>

<section style="padding-top:0">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({e(c["set_l"])})</span><h2 class="display">{e(c["set_h"])}</h2></div></div>
    <div class="ct-sets">{sets}</div>
  </div>
</section>

<section class="deal">
  <div class="wrap deal-grid">
    <div class="deal-card deal-in rv">
      <span class="mono label">({t("Included")})</span>
      <h2 class="deal-h">{e(c["inc_h"])}</h2>
      <ul>{"".join(f'<li>{check}{e(x)}</li>' for x in P['included'])}</ul>
    </div>
    <div class="deal-card deal-need rv">
      <span class="mono label">({t("To get started")})</span>
      <h2 class="deal-h">{e(c["need_h"])}</h2>
      <ol>{"".join(f'<li><span class="deal-n">{n + 1:02d}</span>{e(x)}</li>' for n, x in enumerate(P['needs']))}</ol>
      <a class="btn deal-cta" href="{pg('contact.html')}">{e(c["cta"])} <span class="ar">→</span></a>
    </div>
  </div>
</section>

<section>
  <div class="wrap ct-reg">
    <div class="rv"><span class="mono label">({e(c["reg_l"])})</span><h2 class="ct-reg-h">{e(c["reg_h"])}</h2></div>
    <div class="rv">{"".join(f"<p>{e(x)}</p>" for x in c["reg_p"])}
      <p class="ct-places mono"><span>{e(c["reg_list"])}</span> {" · ".join(e(x) for x in places)}</p>
      <a class="ulink" href="{pg('projects.html')}">{t("See projects")} →</a></div>
  </div>
</section>

<section id="faq" style="padding-top:0">
  <div class="wrap faq">
    <div class="faq-aside rv"><span class="mono label">(FAQ)</span><h2 class="display">{t("Good<br>questions")}</h2></div>
    <div class="faq-list rv">
{faqs}
    </div>
  </div>
</section>
{contact_section()}
</main>
""" + footer("")


# ---------------------------------------------------------------- projects index
def projects_page():
    base = ""
    scopes = [(k, lbl, [p for p in DATA if f(p)]) for k, lbl, f in (
        ("ext", t("Exteriors"), lambda p: bool(p["exterior"])),
        ("int", t("Interiors"), lambda p: bool(p["interior"])),
        ("vid", t("Animation"), lambda p: bool(p.get("video"))))]
    filters = f'<div class="flts" role="group" aria-label="{t("Filter projects")}"><button class="flt on" type="button" data-f="all" aria-pressed="true">{t("All")}<sup>{len(DATA)}</sup></button>' + "".join(
        f'<button class="flt" type="button" data-f="{k}" aria-pressed="false">{lbl}<sup>{len(ps)}</sup></button>' for k, lbl, ps in scopes if ps) + '</div>'
    cards = "\n".join(pcard(p, heading="h2", alts=True) for p in DATA)
    return head(t("Projects — archviz·dm"), t("All architectural visualization projects by archviz·dm: residential, interiors, exteriors, commercial and animation."), path="projects.html",
                ld=[crumbs([(t("Home"), "index.html"), (t("Projects"), "projects.html")])]) + header("", home="index.html", cur="projects.html") + f"""
<main id="main">
<section class="p-top">
  <div class="wrap">
    <span class="mono label">({t("Projects")})</span>
    <h1 class="display">{t("All<br>projects")}</h1>
    {filters}
  </div>
</section>
<section style="padding-top:0">
  <div class="wrap"><div class="pgrid ix-body">
{cards}
  </div></div>
</section>
{contact_section()}
</main>
""" + footer("")


# ---------------------------------------------------------------- project page
def gallery_alt(p, name, title, k):
    """Descriptive alt for a gallery image (data/alts.json), plus project and place for image search."""
    pair = ALTS.get(p["folder"], {}).get(name)
    if pair:
        return f"{pair[0] if LANG == 'es' else pair[1]} — {p['title']}, {p['location']}"
    return f"{p['title']}, {p['location']} — {t(title).lower()} {k}"


def gallery_group(p, group, title, base, start_no):
    kinds = p[group]
    if not kinds:
        return "", start_no
    items, total, no = [], 0, start_no
    for k, kind in enumerate(kinds, 1):
        kd = KINDS[kind]
        total += kd["span"]
        name = f"{group}-{k:02d}.jpg"
        items.append(
            f'      <figure class="gi s{kd["span"]} rv"><button class="zoom" type="button" data-full="{img(p, name, base)}" aria-label="{t("Open image")} {no}">'
            f'<img src="{img(p, name, base)}"{rs(p, name, f"(max-width:700px) 100vw, {round(kd["span"] / 12 * 100)}vw", base)} alt="{e(gallery_alt(p, name, title, k))}" width="{kd["w"]}" height="{kd["h"]}" loading="lazy" style="aspect-ratio:{kd["w"]}/{kd["h"]}"></button></figure>')
        no += 1
    if total % 12:
        print(f"  ! {p['slug']} {group}: row spans add up to {total} (not a multiple of 12)")
    out = f"""<section class="gal" id="{group}s">
  <div class="wrap">
    <div class="gal-head rv"><span class="mono label">({t(title)})</span></div>
    <div class="ggrid">
{chr(10).join(items)}
    </div>
  </div>
</section>"""
    return out, no


YT_PARAMS = "enablejsapi=1&autoplay=1&mute=1&controls=0&loop=1&playlist={id}&modestbranding=1&rel=0&playsinline=1&iv_load_policy=3&disablekb=1&fs=0"


def hero_vid(p, base):
    """Ambient video in the project hero: returns (class + data attributes for .ph-in, sound link)."""
    v = p.get("video") or {}
    if not v.get("ambient"):
        return ('"', "")
    yid, src = v.get("youtube", ""), v.get("src", "")
    data = (f' data-yt="https://www.youtube-nocookie.com/embed/{yid}?{YT_PARAMS.format(id=yid)}"' if yid else "") + \
           (f' data-mp4="{ab(base)}assets/projects/{p["folder"]}/{src}"' if src else "")
    link = f'<a class="ph-sound" href="https://youtu.be/{yid}" target="_blank" rel="noopener">{t("Watch with sound")} <span aria-hidden="true">↗</span></a>' if yid else ""
    return (f' vamb"{data}', link)


def video_block(p, base):
    v = p.get("video")
    if v is None:
        return ""
    if v.get("ambient"):
        # Silent, looping, no controls: plays by itself when it comes into view (YouTube id or an mp4 next to the images)
        yid, src = v.get("youtube", ""), v.get("src", "")
        data = (f' data-yt="https://www.youtube-nocookie.com/embed/{yid}?{YT_PARAMS.format(id=yid)}"' if yid else "") + \
               (f' data-mp4="{ab(base)}assets/projects/{p["folder"]}/{src}"' if src else "")
        link = f'<a class="ulink vlink" href="https://youtu.be/{yid}" target="_blank" rel="noopener">{t("Watch with sound on YouTube")} ↗</a>' if yid else ""
        return f"""<section class="vid-top" id="video">
  <div class="wrap">
    <div class="gal-head rv"><span class="mono label">({t("Animation")})</span>{link}</div>
    <div class="vframe vamb rv"{data} role="img" aria-label="{e(p['title'])} — {t("Animation")}"><span class="vload" aria-hidden="true"></span></div>
  </div>
</section>"""
    src, emb = v.get("src", ""), v.get("embed", "")
    empty = "" if (src or emb) else " data-empty"
    src_attr = f' data-src="{ab(base)}assets/projects/{p["folder"]}/{src}"' if src else ""
    emb_attr = f' data-embed="{e(emb)}"' if emb else ""
    note = '<span class="mono vnote">Placeholder — add video.mp4 or a Vimeo/YouTube link in projects.json</span>' if not (src or emb) else ""
    return f"""<section class="vid" id="video">
  <div class="wrap">
    <div class="gal-head rv"><div><span class="mono label">({t("Animation")})</span></div><span class="mono muted">Full HD · 1920 × 1080 px</span></div>
    <div class="vframe rv"{empty}{src_attr}{emb_attr}>
      {marks()}
      <img src="{img(p, 'video-poster.jpg', base)}"{rs(p, 'video-poster.jpg', '100vw', base)} alt="{e(p['title'])} — {t("video poster")}" width="1920" height="1080" loading="lazy">
      <button class="play" type="button" aria-label="{t("Play video")}"><span></span></button>
      {note}
    </div>
  </div>
</section>"""


def passes_block(p, base):
    if not p.get("passes"):
        return ""
    return f"""<section class="passes" id="passes">
  <div class="wrap">
    <div class="gal-head rv"><div><span class="mono label">({t("Render passes")})</span></div><span class="mono muted">{t("Drag: wireframe → clay → final")}</span></div>
    <div class="pass-view rv">
      {marks()}
      <img class="final" src="{img(p, 'pass-final.jpg', base)}"{rs(p, 'pass-final.jpg', '100vw', base)} alt="{t("Final render")}" width="2400" height="1350" loading="lazy">
      <img class="clay" src="{img(p, 'pass-clay.jpg', base)}"{rs(p, 'pass-clay.jpg', '100vw', base)} alt="{t("Clay render")}" width="2400" height="1350" loading="lazy">
      <img class="wire" src="{img(p, 'pass-wire.jpg', base)}"{rs(p, 'pass-wire.jpg', '100vw', base)} alt="{t("Wireframe")}" width="2400" height="1350" loading="lazy">
    </div>
    <input class="pass-range" type="range" min="0" max="100" value="0" step="1" aria-label="{t("Render passes")}">
    <div class="pass-labels mono"><span>{t("Wireframe")}</span><span>{t("Clay")}</span><span>{t("Final")}</span></div>
  </div>
</section>"""


JOURNEY = [  # the designer's own path, as told. No dates.
    ("Base", [("3D Studio", "MS-DOS · where it started"), ("LightWave", ""), ("Softimage", ""), ("3ds Max", "Always, across many versions")]),
    ("Render", [("Brazil r/s", ""), ("finalRender", ""), ("Corona Renderer", ""), ("V-Ray", "Many years")]),
    ("Real time", [("Lumion", ""), ("Twinmotion", ""), ("D5 Render", "Today")]),
]


def journey():
    cols = "\n".join(f'''      <div class="jr-c"><span class="mono label">{t(g)}</span><ol>{"".join(f'<li><span class="jr-t">{e(n)}</span>' + (f'<span class="jr-s">{t(d)}</span>' if d else "") + '</li>' for n, d in items)}</ol></div>''' for g, items in JOURNEY)
    return f"""<section class="journey" style="padding-top:0">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({t("Path")})</span><h2 class="display">{t("From MS-DOS<br>to real time")}</h2></div>
      <p class="sec-sub">{t("I started with 3D Studio on MS-DOS and have stayed with 3ds Max through many versions, changing render engines along the way.")}</p></div>
    <div class="jr rv">
{cols}
    </div>
  </div>
</section>"""


def about_page():
    principles = [
        ("Light first", "Light decides how a space feels. I tune it early, with test renders, before polishing anything else."),
        ("Honest materials", "Finishes are modelled and lit to read as they will in reality, not as an idealised version of them."),
        ("Calm composition", "Framings follow the architect’s intent, with camera heights chosen the way people will actually see the building."),
        ("Direct contact", "One conversation from the first reference to the final delivery, with clear milestones and no surprises."),
    ]
    pr = "\n".join(f'      <div class="svc rv"><span class="mono n">{num(n + 1)}</span><h3>{t(h)}</h3><p>{t(d)}</p></div>' for n, (h, d) in enumerate(principles))
    steps = "\n".join(f'      <div class="step rv"><span class="mono n">{num(n + 1)}</span><h3>{t(h)}</h3><p>{t(d)}</p></div>' for n, (h, d) in enumerate(STEPS))
    ld = [crumbs([(t("Home"), "index.html"), (t("About"), "about.html")])]
    return head(t("About — archviz·dm"), t("The architectural visualization designer behind archviz·dm: from 3D Studio on MS-DOS to real-time rendering, from Santander."),
                path="about.html", ld=ld) + header("", home="index.html", cur="about.html") + f"""
<main id="main">
<section class="p-top">
  <div class="wrap">
    <span class="mono label">({t("About")})</span>
    <h1 class="display">{t("One person,<br>start to finish.")}</h1>
  </div>
</section>

<section style="padding-top:0">
  <div class="wrap studio studio-nofig">
    <div class="studio-copy rv">
      <div><p class="studio-lead">{t("Drawings become images that are <em>understood, felt</em> and approved.")}</p></div>
      <p>{t("I’m an architectural visualization designer. I work on my own from {link}Santander: nearby if you are in Cantabria, remotely for the rest of Spain and abroad. Not a studio: one person who has spent years turning drawings into stills, animation and sales material for architects, developers and interior designers.").replace("{link}", "")}</p>
      <p>{t("Every project is handled by me personally, so the person you brief is the person who builds the images.")}</p>
      <dl class="spec mono">
        <dt>{t("Experience")}</dt><dd>20+ {t("years")}</dd>
        <dt>{t("Tools")}</dt><dd>3ds Max · D5 Render</dd>
        <dt>{t("Languages")}</dt><dd>{t("Spanish · English")}</dd>
        <dt>{t("Disciplines")}</dt><dd>{t("Exteriors")} · {t("Interiors")} · {t("Animation")} · {t("Sales material")}</dd>
        <dt>{t("Base")}</dt><dd>Santander, {t("Spain")}</dd>
      </dl>
    </div>
  </div>
</section>

{journey()}

<section style="padding-top:0">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({t("Principles")})</span><h2 class="display">{t("How I<br>see it")}</h2></div>
      <p class="sec-sub">{t("Four ideas that guide every image, whatever the size of the project.")}</p></div>
    <div class="services">
{pr}
    </div>
  </div>
</section>

<section>
  <div class="wrap brief-grid">
    <div class="rv"><span class="mono label">({t("Beyond archviz")})</span></div>
    <p class="brief-lead rv">{t("I also design interfaces, brands and websites.")}</p>
    <div class="brief-cols rv">
      <div><p>{t("If your project needs more than images — a promotion website, a visual identity for a development — it can all stay in one place.")}</p></div>
      <div><a class="btn" href="{MAIN_SITE}" target="_blank" rel="noopener">dsgn·dm UX/UI <span class="ar">↗</span></a></div>
    </div>
  </div>
</section>

{contact_section()}
</main>
""" + footer("")


PRINT_PICKS = {  # portfolio PDF: main image + two supporting shots per project (chosen for composition)
    "villas-de-quintana": ("exterior-02.jpg", "exterior-01.jpg", "exterior-04.jpg"),
    "perez-galdos": ("hero.jpg", "exterior-04.jpg", "interior-02.jpg"),
    "acacio": ("hero.jpg", "exterior-02.jpg", "exterior-03.jpg"),
    "quinta-atlantica": ("hero.jpg", "interior-03.jpg", "exterior-01.jpg"),
    "penaherbosa-27": ("hero.jpg", "interior-04.jpg", "interior-08.jpg"),
    "infantes-15": ("hero.jpg", "interior-02.jpg", "exterior-02.jpg"),
    "la-gerra": ("exterior-02.jpg", "exterior-01.jpg", "interior-04.jpg"),
    "amura": ("hero.jpg", "exterior-07.jpg", "exterior-04.jpg"),
    "abra-de-la-marina": ("hero.jpg", "exterior-05.jpg", "exterior-04.jpg"),
    "novalinas": ("hero.jpg", "exterior-03.jpg", "interior-01.jpg"),
    "suances": ("hero.jpg", "exterior-03.jpg", "interior-03.jpg"),
    "barlovento": ("hero.jpg", "exterior-02.jpg", "exterior-03.jpg"),
}
PRINT_POS = {}  # (folder, image) -> CSS object-position, to fine-tune a crop in the PDF
PRINT_FULL = {"quinta-atlantica": "exterior-04.jpg", "penaherbosa-27": "interior-01.jpg", "abra-de-la-marina": "exterior-11.jpg", "acacio": "exterior-07.jpg"}  # full-bleed spreads


def pdf_name(lang=None):
    return f"archvizdm-portfolio-{lang or LANG}.pdf"


def print_page():
    """Portfolio PDF (16:9, 1920 x 1080 px), rendered by tools/make_pdf.py from print/<lang>.html.
    A summary of the site: cover, about, a selection of each project, services and process, contact."""
    B = "../"
    src = lambda p, n: f"{B}assets/projects/{p['folder']}/{n}"
    web = SITE_URL.replace("https://", "").rstrip("/") if SITE_URL else "archvizdm.com"
    logo_w = f'<img class="lg" src="{B}assets/brand/logo-white.svg" alt="archviz·dm">'
    logo_k = f'<img class="lg" src="{B}assets/brand/logo.svg" alt="archviz·dm">'
    foot = lambda k, dark=False: f'<div class="ft{" ftd" if dark else ""}"><span>archviz·dm</span><span>{k}</span></div>'
    cover_p = next(p for p in DATA if p["folder"] == "villas-de-quintana")
    pages = [f"""<section class="pg cov">
  <img class="bg" src="{src(cover_p, 'hero.jpg')}" alt=""><img class="shade" src="{B}assets/brand/print-shade.png" alt="">
  <div class="cov-top">{logo_w}<span>{web}</span></div>
  <div class="cov-b"><span class="lbl">({t("Portfolio")})</span><h1>{t("Architecture, <em>before</em> it’s built.")}</h1>
    <p>{t("Architectural visualization")}</p></div>
</section>"""]
    jr = "".join(f'<div><span class="lbl">{t(g)}</span><p>{" · ".join(e(n) for n, _ in items)}</p></div>' for g, items in JOURNEY)
    svcs = "".join(f'<li><b>{e(x["short"])}</b><span>{e(x["lead"])}</span></li>' for x in SVCS[:4])
    pages.append(f"""<section class="pg about">
  <div class="ab-l"><span class="lbl">({t("About")})</span><h2>{t("One person,<br>start to finish.")}</h2>
    <p class="big">{t("Drawings become images that are <em>understood, felt</em> and approved.")}</p>
    <p>{t("Over 20 years visualizing architecture and over 60 3D projects for clients across Spain and abroad: some of the most prestigious architecture studios, real-estate developers and construction companies.")}</p>
    <div class="figs"><div><b>20+</b><span>{t("years of experience")}</span></div><div><b>60+</b><span>{t("3D projects")}</span></div></div></div>
  <div class="ab-r"><span class="lbl">({t("Services")})</span><ul class="svc">{svcs}</ul>
    <span class="lbl">({t("Path")})</span><div class="jr">{jr}</div></div>
  {foot(t("About"))}
</section>""")
    for p in DATA:
        picks = [n for n in PRINT_PICKS.get(p["folder"], ("hero.jpg",)) if (ROOT / "assets" / "projects" / p["folder"] / n).exists()]
        if p["folder"] in PRINT_FULL:
            pages.append(f"""<section class="pg full"><img class="bg" src="{src(p, PRINT_FULL[p['folder']])}" alt=""><img class="shade" src="{B}assets/brand/print-shade.png" alt="">
  <div class="full-cap"><span class="lbl">{e(p['location'])}</span><h2>{e(p['title'])}</h2></div>
</section>""")
        side = "".join(f'<div class="ph"><img src="{src(p, n)}" alt="" style="object-position:{PRINT_POS.get((p["folder"], n), "50% 50%")}"></div>' for n in picks[1:3])
        scope = " · ".join(t(s) for s, ok in (("Exteriors", p["exterior"]), ("Interiors", p["interior"]), ("Animation", p.get("video"))) if ok)
        pages.append(f"""<section class="pg proj">
  <div class="pl">
    <div class="ph main"><img src="{src(p, picks[0])}" alt="" style="object-position:{PRINT_POS.get((p['folder'], picks[0]), '50% 50%')}"></div>
    <div class="pr-t"><div><span class="lbl">{e(p['location'])}</span><h3>{e(p['title'])}</h3></div><div><p>{e(p['summary'])}</p><span class="sc">{scope}</span></div></div>
  </div>
  <div class="pr">{side}</div>
</section>""")
    steps = "".join(f'<li><b>{n + 1:02d}</b><span>{t(h)}</span><i>{t(o)}</i></li>' for n, (h, d, o) in enumerate(PHASES))
    pages.append(f"""<section class="pg proc">
  <span class="lbl">({t("Process")})</span><h2>{t("From the plans to the image")}</h2>
  <ol class="steps">{steps}</ol>
  {foot(t("Process"), True)}
</section>""")
    pages.append(f"""<section class="pg ctc">
  <div class="cov-top">{logo_w}<span>{web}</span></div>
  <div><h2>{t("Have a project in <em>mind?</em>")}</h2>
  <div class="rows"><div><span>Email</span><b>{e(EMAIL)}</b></div><div><span>Web</span><b>{web}</b></div><div><span>{t("Base")}</span><b>Santander · {t("Spain")}</b></div></div></div>
</section>""")
    return f"""<!doctype html>
<html lang="{LANG}">
<head><meta charset="utf-8"><meta name="robots" content="noindex"><title>archviz·dm — {t("Portfolio")}</title>
<link rel="stylesheet" href="{B}css/print.css"></head>
<body>
{"".join(pages)}
</body>
</html>
"""


def hero_media(p, base):
    """Hero of a project page: a muted looping video if the project has "loop", otherwise the still."""
    if p.get("loop"):
        return (f'<video data-loop src="{ab(base)}assets/projects/{p["folder"]}/{p["loop"]}" poster="{img(p, "hero.jpg", base)}" '
                f'muted loop playsinline preload="metadata" aria-label="{e(p["title"])}" width="2400" height="1350"></video>')
    return f'<img src="{img(p, "hero.jpg", base)}"{rs(p, "hero.jpg", "(max-width:900px) and (orientation:portrait) 170vh, 100vw", base)} alt="{e(p["title"])}" width="2400" height="1350" fetchpriority="high">'


def story_block(p):
    """Optional case study (challenge / solution / result) for projects that have a "story" in projects.json."""
    st = p.get("story")
    if not st:
        return ""
    cols = "".join(f'<div class="factor"><h3>{t(lbl)}</h3><p>{e(st[k])}</p></div>' for k, lbl in (("challenge", "Challenge"), ("solution", "Solution"), ("result", "Result")) if st.get(k))
    return f"""<section class="story"><div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({t("Case study")})</span></div></div>
    <div class="story-cols rv">{cols}</div>
  </div></section>"""


def quote_block(p):
    q = p.get("quote")
    if not q:
        return ""
    return f"""<section class="pquote"><div class="wrap rv"><blockquote>{e(q['text'])}</blockquote>
    <p class="mono"><span>{e(q.get('name', ''))}</span> <span class="muted">{e(q.get('role', ''))}</span></p></div></section>"""


def project_page(p):
    base = "../"
    i = DATA.index(p)
    nxt = DATA[(i + 1) % len(DATA)]
    n_ext, n_int = len(p["exterior"]), len(p["interior"])
    scope = [s for s, ok in (("Exteriors", n_ext), ("Interiors", n_int), ("Animation", p.get("video") is not None)) if ok]
    delivered = []
    if n_ext: delivered.append(f"{n_ext} " + t("exterior still" if n_ext == 1 else "exterior stills"))
    if n_int: delivered.append(f"{n_int} " + t("interior still" if n_int == 1 else "interior stills"))
    if p.get("video") is not None: delivered.append(t("1 video, Full HD"))
    meta = ([(t("Type"), t(p["type"]))] if SHOW_TYPE else []) + [
            (t("Scope"), " · ".join(t(x) for x in scope)), (t("Software"), p["software"]), (t("Client"), t(p["client"]))]
    dl = "".join(f'<div><dt class="mono">{k}</dt><dd>{e(v)}</dd></div>' for k, v in meta)

    text = "".join(f"<p>{e(x)}</p>" for x in (p.get("brief"), p.get("approach")) if x) or f"<p>{e(p['summary'])}</p>"
    brief = f"""<section class="p-info" id="brief">
  <div class="wrap p-info-grid">
    <dl class="p-meta">{dl}</dl>
    <div class="p-text rv">{text}</div>
  </div>
</section>"""

    ext, no = gallery_group(p, "exterior", "Exteriors", base, 1)
    inter, no = gallery_group(p, "interior", "Interiors", base, no)
    # video before stills for the animation-first project
    first_video = p["type"] == "Animation"
    body = [video_block(p, base), brief, story_block(p), ext, inter]
    body += [passes_block(p, base), quote_block(p)]

    prv = DATA[(i - 1) % len(DATA)]
    return head(t("{title} — {type} visualization | archviz·dm").format(title=p["title"], type=t(p["type"]).lower() if LANG == "es" else t(p["type"])), p.get("description") or p["summary"], base, path=f"projects/{p['slug']}.html", og=f"assets/projects/{p['folder']}/hero.jpg",
                ld=[crumbs([(t("Home"), "index.html"), (t("Projects"), "projects.html"), (p["title"], f"projects/{p['slug']}.html")])]) + header(base, cur=f"projects/{p['slug']}.html") + f"""
<main id="main">
<section class="p-cover">
    <div class="p-hero on-img"><div class="ph-in">{hero_media(p, base)}</div>
      <div class="hx-shade" aria-hidden="true"></div>
      <div class="pc-title"><div class="pc-h">{crumb_nav([(t("Home"), base + "index.html"), (t("Projects"), base + pg("projects.html")), (p["title"], None)], "on-dark")}<h1 class="display">{e(p['title'])}</h1></div><span class="pc-side"><span class="mono">{e(p['location'])}</span></span></div>
    </div>
</section>
{chr(10).join(b for b in body if b)}
<section class="next-sec">
  <div class="wrap">
    <div class="pn-bar mono"><a href="{prv['slug']}.html">← {e(prv['title'])}</a><a href="{base}{pg('projects.html')}">{t("All projects")} ({len(DATA)})</a></div>
    <a class="p-next2" href="{nxt['slug']}.html">
      <span class="pn2-txt"><span class="mono label">({t("Next project")})</span><span class="pn2-t">{e(nxt['title'])}</span><span class="pn2-m">{e(nxt['location'])}</span></span>
      <span class="pn2-f"><img src="{img(nxt, 'index.jpg', base)}"{rs(nxt, 'index.jpg', '(max-width:700px) 100vw, 34vw', base)} alt="" width="1200" height="800" loading="lazy"></span>
      <span class="pn2-ar" aria-hidden="true">→</span>
    </a>
  </div>
</section>
{contact_section(base)}
</main>
<div class="lightbox" aria-hidden="true">
  <button class="lb-close mono" type="button">{t("Close")}</button>
  <button class="lb-prev mono" type="button" aria-label="{t("Previous")}">←</button>
  <img alt="">
  <button class="lb-next mono" type="button" aria-label="{t("Next")}">→</button>
  <span class="lb-count mono"></span>
</div>
""" + footer(base)


# ---------------------------------------------------------------- extra: form, trust, pricing, services, SEO
def ph(t):
    """Text in [ brackets ] is a placeholder: render muted so it is obvious it still needs content."""
    return f'<span class="phold">{e(t)}</span>' if t.startswith("[") else e(t)


def quote_form():
    opts = lambda xs: "".join(f"<option>{e(x)}</option>" for x in xs)
    return f"""<form class="quote rv" data-to="{b64(EMAIL)}" data-endpoint="{e(FORM_ENDPOINT)}" data-thanks="{pg('thanks.html')}">
      {f'<input type="hidden" name="access_key" value="{WEB3FORMS_KEY}"><input type="hidden" name="subject" value="{t("New project enquiry — archviz·dm")}"><input type="hidden" name="from_name" value="archvizdm.com">' if WEB3FORMS_KEY else f'<input type="hidden" name="_subject" value="{t("New project enquiry — archviz·dm")}"><input type="hidden" name="_template" value="table"><input type="hidden" name="_captcha" value="false">'}
      <span class="mono label">({t("Send a brief")})</span>
      <div class="q-grid">
        <label><span class="mono">{t("Name")}</span><input name="name" required autocomplete="name"></label>
        <label><span class="mono">Email</span><input type="email" name="email" required autocomplete="email"></label>
        <label><span class="mono">{t("Project type")}</span><select name="type">{opts([t(x) for x in ["Exterior images", "Interior images", "Animation", "Sales material", "A bit of everything", "Not sure yet"]])}</select></label>
        <label><span class="mono">{t("Timeline")}</span><select name="timeline">{opts([t(x) for x in ["Flexible", "Within a month", "1 to 2 months", "Urgent — under 2 weeks"]])}</select></label>
        <label class="wide"><span class="mono">{t("Link to plans or references (Drive, WeTransfer…)")}</span><input type="url" name="link" placeholder="https://"></label>
        <label class="wide"><span class="mono">{t("Message")}</span><textarea name="message" rows="4" required></textarea></label>
        <input class="hp" name="company" tabindex="-1" autocomplete="off" aria-hidden="true">
      </div>
      <div class="q-foot"><button class="btn" type="submit">{t("Send brief")} <span class="ar">→</span></button><span class="q-status mono" role="status"></span></div>
    </form>"""


def trust_section():
    stats = "".join(f'<div class="fig"><strong class="display">{ph(x["value"])}</strong><span class="mono">{e(x["label"])}</span></div>' for x in SITE["stats"])
    clients = "".join(f'<div class="client mono">{ph(c)}</div>' for c in SITE["clients"])
    quotes = "".join(f'<figure class="quote-card"><blockquote>{ph(t["quote"])}</blockquote><figcaption class="mono"><span>{ph(t["name"])}</span><span class="muted">{ph(t["role"])}</span></figcaption></figure>' for t in SITE["testimonials"])
    return f"""<section id="proof">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({t("Clients")})</span><h2 class="display">{t("Worked<br>with")}</h2></div>
      <p class="sec-sub">{t("Architects, developers and interior designers who trust me with their projects.")}</p></div>
    <div class="figs rv">{stats}</div>
    <div class="clients rv">{clients}</div>
    <div class="quotes rv">{quotes}</div>
  </div>
</section>"""


def org_ld():
    return {"@context": "https://schema.org", "@type": "ProfessionalService", "name": SITE_NAME, "url": canon("index.html", LANG),
            "image": abs_url("assets/og.jpg"), "description": t("Architectural visualization: stills, animation and sales material for architects, developers and interior designers."), "inLanguage": LANG,
            "address": {"@type": "PostalAddress", "addressLocality": "Santander", "addressRegion": "Cantabria", "addressCountry": "ES"},
            "areaServed": ["Cantabria", t("Spain"), "Europe"], "knowsLanguage": ["es", "en"]}


PHASES = [
    ("Brief", "We start from your plans, elevations, materials and references. We agree how many images, which views and what each one has to tell, and you get a closed proposal with dates.", "Closed proposal and schedule"),
    ("3D model", "I build the model in 3ds Max from the drawings: architecture, landscape and the surroundings that matter for each view.", "Model ready for cameras"),
    ("Framing", "Before anything is rendered we fix the cameras with quick, untextured previews. This is where the composition of every image is decided.", "Approved framings"),
    ("Materials & light", "Materials, vegetation, furniture and people go in, and the light is tuned in D5 Render: time of day, sky and atmosphere for each view.", "First full previews"),
    ("Revisions", "You review numbered previews and comment on each image. Two revision rounds are included to adjust materials, light or details.", "Corrections applied"),
    ("Render & post", "Final high-resolution render and retouching in Photoshop: colour, contrast and the small details that make an image feel real.", "Final images"),
    ("Delivery", "Files ready for print, web and social media, in the sizes you need. If the project includes animation, it is produced from the same model.", "High-resolution files"),
]


def process_page():
    phases = "\n".join(f"""      <li class="pz rv">
        <span class="pz-n">{n + 1:02d}</span>
        <div class="pz-b"><h3>{t(h)}</h3><p>{t(d)}</p><span class="pz-out"><span class="pz-ol mono">{t("Deliverable")}</span><span class="pz-ot">{t(o)}</span><svg class="pz-oi" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></span></div>
      </li>""" for n, (h, d, o) in enumerate(PHASES))
    P = SITE["pricing"]
    li = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs)
    faqs = "\n".join(f'        <details><summary><span class="mono n">{num(n + 1)}</span>{t(q)}</summary><p>{t(a)}</p></details>' for n, (q, a) in enumerate(FAQS))
    return head(t("Process — archviz·dm"), t("The phases of an architectural visualization project with archviz·dm, from the brief to the delivery of the final images."),
                path="process.html", ld=[crumbs([(t("Home"), "index.html"), (t("Process"), "process.html")]), faq_ld()]) + header("", home="index.html", cur="process.html") + f"""
<main id="main">
<section class="p-top">
  <div class="wrap">
    <span class="mono label">({t("Process")})</span>
    <h1 class="display">{t("From plans to image")}</h1>
    <p class="lead rv">{t("Every project follows the same seven steps. You always know what comes next, what you will see and when you need to give your approval.")}</p>
  </div>
</section>

<section class="pz-sec" style="padding-top:0">
  <div class="wrap">
    <ol class="pz-list"><span class="pz-line" aria-hidden="true"><i></i></span>
{phases}
    </ol>
  </div>
</section>

<section class="deal">
  <div class="wrap deal-grid">
    <div class="deal-card deal-in rv">
      <span class="mono label">({t("Included")})</span>
      <h2 class="deal-h">{t("Every project includes")}</h2>
      <ul>{"".join(f'<li><span class="deal-i"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>{e(x)}</li>' for x in P['included'])}</ul>
    </div>
    <div class="deal-card deal-need rv">
      <span class="mono label">({t("To get started")})</span>
      <h2 class="deal-h">{t("What I need from you")}</h2>
      <ol>{"".join(f'<li><span class="deal-n">{n + 1:02d}</span>{e(x)}</li>' for n, x in enumerate(P['needs']))}</ol>
      <a class="btn deal-cta" href="{pg('contact.html')}">{t("Send the brief")} <span class="ar">→</span></a>
    </div>
  </div>
</section>

<section class="cta-mini">
  <div class="wrap cta-row rv">
    <p class="display">{t("What would it cost?")}</p>
    <a class="btn" href="{pg("3d-rendering-cost.html")}">{t("How it is priced")} <span class="ar">→</span></a>
  </div>
</section>

<section id="faq" style="padding-top:0">
  <div class="wrap faq">
    <div class="faq-aside rv"><span class="mono label">(FAQ)</span><h2 class="display">{t("Good<br>questions")}</h2></div>
    <div class="faq-list rv">
{faqs}
    </div>
  </div>
</section>

{contact_section()}
</main>
""" + footer("")


def pricing_page():
    P = SITE["pricing"]
    steps = "\n".join(f'      <div class="step rv"><span class="mono n">{num(n + 1)}</span><h3>{t(h)}</h3><p>{t(d)}</p></div>' for n, (h, d) in enumerate(STEPS))
    rows = "\n".join(f"""      <div class="prow rv"><span class="mono n">{num(n + 1)}</span>
        <div class="pname"><h3>{e(tr['name'])}</h3><p>{e(tr['desc'])}</p></div>
        <ul class="mono">{''.join(f'<li>{e(i)}</li>' for i in tr['includes'])}</ul>
        <div class="pfrom"><strong class="display">{ph(tr['from'])}</strong><span class="mono muted">{t("Typical time")} · {ph(tr['time'])}</span></div></div>""" for n, tr in enumerate(P["tiers"]))
    extras = "".join(f'<div class="xrow"><div><h3>{e(n)}</h3><p>{e(d)}</p></div><strong class="display">{ph(pr)}</strong></div>' for n, d, pr in P["extras"])
    factors = "".join(f'<div class="factor"><h3>{e(a)}</h3><p>{e(b)}</p></div>' for a, b in P["factors"])
    li = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs)
    faqs = "\n".join(f'        <details><summary><span class="mono n">{num(n + 1)}</span>{t(q)}</summary><p>{t(a)}</p></details>' for n, (q, a) in enumerate(FAQS))
    return head(t("Process & pricing — archviz·dm"), t("How an architectural visualization project works with archviz·dm, what is included, what affects the price and what to send to get a proposal."),
                path="pricing.html", ld=[crumbs([(t("Home"), "index.html"), (t("Process & pricing"), "pricing.html")]), faq_ld()]) + header("", home="index.html", cur="process.html") + f"""
<main id="main">
<section class="p-top">
  <div class="wrap">
    <span class="mono label">({t("Process &amp; pricing")})</span>
    <h1 class="display">{t("Process &amp;<br>pricing")}</h1>
    <p class="lead rv">{e(P['intro'])}</p>
  </div>
</section>

<section style="padding-top:0">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({t("Formats")})</span><h2 class="display">{t("From<br>price")}</h2></div></div>
    <div class="ptable">
{rows}
    </div>
    <p class="mono muted pnote rv">{t("Starting points, not final quotes. VAT not included.")}</p>
  </div>
</section>

<section style="padding-top:0">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({t("Add-ons")})</span><h2 class="display">{t("Optional<br>extras")}</h2></div></div>
    <div class="xlist rv">{extras}</div>
  </div>
</section>

<section class="workflow">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({t("Process")})</span><h2 class="display">{t("How we<br>work")}</h2></div></div>
    <div class="timeline">
{steps}
    </div>
  </div>
</section>

<section class="deal">
  <div class="wrap deal-grid">
    <div class="deal-card deal-in rv">
      <span class="mono label">({t("Included")})</span>
      <h2 class="deal-h">{t("Every project includes")}</h2>
      <ul>{"".join(f'<li><span class="deal-i"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>{e(x)}</li>' for x in P['included'])}</ul>
    </div>
    <div class="deal-card deal-need rv">
      <span class="mono label">({t("To get started")})</span>
      <h2 class="deal-h">{t("What I need from you")}</h2>
      <ol>{"".join(f'<li><span class="deal-n">{n + 1:02d}</span>{e(x)}</li>' for n, x in enumerate(P['needs']))}</ol>
      <a class="btn deal-cta" href="{pg('contact.html')}">{t("Send the brief")} <span class="ar">→</span></a>
    </div>
  </div>
</section>

<section style="padding-top:0">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({t("Price factors")})</span><h2 class="display">{t("What changes<br>the price")}</h2></div></div>
    <div class="factors rv">{factors}</div>
  </div>
</section>

<section id="faq" style="padding-top:0">
  <div class="wrap faq">
    <div class="faq-aside rv"><span class="mono label">(FAQ)</span><h2 class="display">{t("Good<br>questions")}</h2></div>
    <div class="faq-list rv">
{faqs}
    </div>
  </div>
</section>

{contact_section()}
</main>
""" + footer("")


LANDINGS = {
    "developers": {
        "file": "for-developers.html", "es_file": "para-promotoras.html",
        "projects": ["villas-de-quintana", "quinta-atlantica", "abra-de-la-marina", "acacio", "la-gerra", "perez-galdos"],
        "hero": ("quinta-atlantica", "exterior-04.jpg"),
        "en": {
            "nav": "Developers", "label": "For real-estate developers",
            "title": "3D visualization for real-estate developers — archviz·dm",
            "desc": "Renders, animation and sales material to sell a development off-plan: exteriors, communal areas, show-home interiors and everything the sales campaign needs.",
            "h1": "Sell your development <em>before</em> it exists.",
            "lead": "Images, animation and sales material to market off-plan: buyers see their home, their terrace and their view before the first stone is laid.",
            "why_l": "What the images are for", "why_h": "One 3D model, the whole campaign",
            "why": [("Off-plan sales", "Buyers decide on what they see. The images have to carry the finishes, the light and the views of the home they are buying."),
                    ("Investors and financing", "A clear set of images explains the product to partners, banks and investors far better than a set of plans."),
                    ("Web, portals and print", "The same model gives images for the development’s website, property portals, brochures, hoardings and social media."),
                    ("Changes without starting over", "If finishes or layouts change during the campaign, the model is updated and the views are rendered again.")],
            "pack_l": "A typical set", "pack_h": "What a development usually needs",
            "pack": ["Street-level exteriors and an aerial view of the plot", "Communal areas: pool, gardens, entrance", "Show-home interiors: living room, kitchen, bedroom, bathroom",
                     "A dusk or night view for the campaign", "A short animation for the web and social media", "Sales material: development logo, brochure, landing page"],
            "work_l": "Developments", "work_h": "Selected developments",
            "faq": [("How many images does a development need?", "It depends on the product, but a well-chosen set of six to ten views (exteriors, communal areas and a few interiors) covers most campaigns. I propose the shots in the first step."),
                    ("Can I start with the basic design plans?", "Yes. Floor plans, elevations and sections in DWG or PDF are enough to start; the model is refined as the project advances."),
                    ("Do you also design the development’s brand and website?", "Yes. Logo, brochure, landing page and pieces for portals and social media, all with the same look as the images."),
                    ("How long does it take?", "It depends on the number of views. You get a closed proposal with a calendar before we start, with the camera angles approved before the final renders.")],
            "cta": "Tell me about your development",
        },
        "es": {
            "nav": "Promotoras", "label": "Para promotoras inmobiliarias",
            "title": "Infografías 3D para promotoras inmobiliarias — archviz·dm",
            "desc": "Infografías, animación y material comercial para vender una promoción sobre plano: exteriores, zonas comunes, interiores tipo y todo lo que necesita la campaña de venta.",
            "h1": "Vende tu promoción <em>antes</em> de que exista.",
            "lead": "Imágenes, animación y material de venta para comercializar sobre plano: que el comprador vea su casa, su terraza y su vista antes de la primera piedra.",
            "why_l": "Para qué sirven las imágenes", "why_h": "Un modelo 3D, toda la campaña",
            "why": [("Venta sobre plano", "El comprador decide por lo que ve. Las imágenes tienen que transmitir los acabados, la luz y las vistas de la vivienda que está comprando."),
                    ("Inversores y financiación", "Un buen conjunto de imágenes explica el producto a socios, bancos e inversores mucho mejor que un juego de planos."),
                    ("Web, portales e impresos", "El mismo modelo da imágenes para la web de la promoción, los portales inmobiliarios, folletos, vallas y redes sociales."),
                    ("Cambios sin empezar de cero", "Si cambian los acabados o la distribución durante la campaña, se actualiza el modelo y se vuelven a renderizar las vistas.")],
            "pack_l": "Un conjunto tipo", "pack_h": "Lo que suele necesitar una promoción",
            "pack": ["Exteriores a pie de calle y una vista aérea de la parcela", "Zonas comunes: piscina, jardines, acceso", "Interiores tipo: salón, cocina, dormitorio, baño",
                     "Una vista al atardecer o de noche para la campaña", "Una animación corta para la web y las redes", "Material comercial: logo de la promoción, folleto, landing"],
            "work_l": "Promociones", "work_h": "Promociones seleccionadas",
            "faq": [("¿Cuántas imágenes necesita una promoción?", "Depende del producto, pero un conjunto bien elegido de seis a diez vistas (exteriores, zonas comunes y algunos interiores) cubre la mayoría de campañas. Te propongo los encuadres en el primer paso."),
                    ("¿Puedo empezar con los planos del proyecto básico?", "Sí. Con plantas, alzados y secciones en DWG o PDF se puede empezar; el modelo se ajusta a medida que avanza el proyecto."),
                    ("¿Diseñas también la marca y la web de la promoción?", "Sí. Logo, folleto, landing y piezas para portales y redes, todo con la misma estética que las imágenes."),
                    ("¿Cuánto se tarda?", "Depende del número de vistas. Antes de empezar recibes una propuesta cerrada con calendario, y los encuadres se aprueban antes de los renders finales.")],
            "cta": "Cuéntame tu promoción",
        },
    },
    "architects": {
        "file": "for-architects.html", "es_file": "para-arquitectos.html",
        "projects": ["perez-galdos", "infantes-15", "amura", "novalinas", "penaherbosa-27", "suances"],
        "hero": ("infantes-15", "hero.jpg"),
        "en": {
            "nav": "Architects", "label": "For architecture studios",
            "title": "Architectural visualization for architecture studios — archviz·dm",
            "desc": "Renders and animation for architecture studios: images that explain the design to clients, competition juries and planning authorities, faithful to your materials and your intent.",
            "h1": "Your project, <em>as you</em> imagined it.",
            "lead": "Visualization for architecture studios: images that explain the design to clients, juries and authorities, faithful to your materials, your framing and your intent.",
            "why_l": "What the images are for", "why_h": "From the drawings to the decision",
            "why": [("Client presentations", "Most clients don’t read plans. A good image shows them what you have designed and speeds up the decisions."),
                    ("Competitions", "Images with a clear idea behind them, planned back from the submission date so they arrive on time."),
                    ("Planning and approvals", "Views from the street that show the real impact of the project on its surroundings."),
                    ("Publication and your website", "Images for the project report, publications, your studio’s website and social media.")],
            "pack_l": "How I work with studios", "pack_h": "An extension of your studio",
            "pack": ["From your plans or your 3D model", "Materials, framing and atmosphere decided with you", "Camera angles approved before the final renders",
                     "Two rounds of changes included", "Direct contact with the person making the images", "High-resolution files for print and web"],
            "work_l": "Architecture", "work_h": "Selected projects",
            "faq": [("Can you work from our 3D model?", "Yes. I can start from your plans or from your model, and bring it into 3ds Max to work on materials, light and camera."),
                    ("Can you meet a competition deadline?", "Tell me the submission date in the first contact and we plan the work back from it, with the views agreed at the start."),
                    ("Do you also do animation?", "Yes. Walkthroughs and short animations that show the building in motion, for presentations, juries and social media."),
                    ("Who decides how the images look?", "You do. I propose the camera angles and the atmosphere; materials, framing and the final look are agreed with you before rendering.")],
            "cta": "Tell me about your project",
        },
        "es": {
            "nav": "Arquitectos", "label": "Para estudios de arquitectura",
            "title": "Visualización arquitectónica para estudios de arquitectura — archviz·dm",
            "desc": "Infografías y animación para estudios de arquitectura: imágenes que explican el diseño a clientes, jurados de concursos y administraciones, fieles a tus materiales y a tu idea.",
            "h1": "Tu proyecto, <em>tal como</em> lo has pensado.",
            "lead": "Visualización para estudios de arquitectura: imágenes que explican el diseño a clientes, jurados y administraciones, fieles a tus materiales, tus encuadres y tu idea.",
            "why_l": "Para qué sirven las imágenes", "why_h": "De los planos a la decisión",
            "why": [("Presentación al cliente", "La mayoría de clientes no lee planos. Una buena imagen le enseña lo que has diseñado y agiliza las decisiones."),
                    ("Concursos", "Imágenes con una idea clara detrás, planificadas desde la fecha de entrega para que lleguen a tiempo."),
                    ("Licencias y aprobaciones", "Vistas desde la calle que muestran el impacto real del proyecto en su entorno."),
                    ("Publicación y web del estudio", "Imágenes para la memoria, publicaciones, la web de tu estudio y las redes.")],
            "pack_l": "Cómo trabajo con estudios", "pack_h": "Una extensión de tu estudio",
            "pack": ["A partir de tus planos o tu modelo 3D", "Materiales, encuadres y atmósfera decididos contigo", "Encuadres aprobados antes de los renders finales",
                     "Dos rondas de cambios incluidas", "Trato directo con quien hace las imágenes", "Archivos en alta resolución para imprenta y web"],
            "work_l": "Arquitectura", "work_h": "Proyectos seleccionados",
            "faq": [("¿Puedes trabajar a partir de nuestro modelo 3D?", "Sí. Puedo partir de tus planos o de tu modelo, y llevarlo a 3ds Max para trabajar materiales, luz y cámara."),
                    ("¿Puedes ajustarte a la fecha de un concurso?", "Dime la fecha de entrega en el primer contacto y planificamos el trabajo hacia atrás, con las vistas acordadas desde el principio."),
                    ("¿Haces también animación?", "Sí. Recorridos y animaciones cortas que muestran el edificio en movimiento, para presentaciones, jurados y redes."),
                    ("¿Quién decide cómo son las imágenes?", "Tú. Yo propongo los encuadres y la atmósfera; los materiales, el encuadre y el aspecto final se acuerdan contigo antes de renderizar.")],
            "cta": "Cuéntame tu proyecto",
        },
    },
}

LANDINGS.update({
    "luxury": {
        "file": "luxury-homes.html", "es_file": "viviendas-de-lujo.html",
        "projects": ["villas-de-quintana", "infantes-15", "acacio", "abra-de-la-marina", "perez-galdos", "amura"],
        "hero": ("acacio", "exterior-07.jpg"),
        "en": {
            "nav": "Luxury homes", "label": "For luxury homes and villas",
            "title": "3D visualization for luxury homes and villas — archviz·dm",
            "desc": "Renders for villas, chalets and high-end homes: materials, gardens, pools and views, shown at the time of day that shows them best.",
            "h1": "Homes that sell <em>by their light</em>.",
            "lead": "Villas, chalets and high-end homes visualized with the care they deserve: materials, gardens, pools and views, at the time of day that shows them best.",
            "why_l": "What makes the difference", "why_h": "The detail is the argument",
            "why": [("Materials up close", "Stone, timber, glass and textiles rendered so the buyer can almost touch them."),
                    ("The right time of day", "Morning, sunset or night: every view at the moment that shows the house at its best."),
                    ("Outdoors as much as indoors", "In a high-end home, the garden, the terrace and the pool weigh as much as the living room."),
                    ("Few views, very well chosen", "For a single home, a short set of strong images works better than a long gallery.")],
            "pack_l": "A typical set", "pack_h": "What a villa usually needs",
            "pack": ["The main façade from the garden", "Pool and terrace", "The house at dusk with the lights on",
                     "Living room and kitchen open to the outside", "Main bedroom and bathroom", "An aerial view of the plot"],
            "work_l": "Homes", "work_h": "Villas and high-end homes",
            "faq": [("Can you show the house at night?", "Yes. A dusk or night view with the interior lit is often the image that sells a high-end home best."),
                    ("Who chooses the furniture and decoration?", "I propose a style that fits the architecture and the buyer, and we adjust it with your references before the final renders."),
                    ("Is it worth it for a single home?", "Yes. A short set of four to six well-chosen views is enough to present a villa in a portal, a brochure or a private sale."),
                    ("Can the images be used for buyers abroad?", "Yes. You receive high-resolution files for print and web, ready for international portals and presentations.")],
            "cta": "Tell me about the home",
        },
        "es": {
            "nav": "Viviendas de lujo", "label": "Para viviendas de lujo y villas",
            "title": "Infografías 3D para viviendas de lujo y villas — archviz·dm",
            "desc": "Infografías para villas, chalets y viviendas de alto standing: materiales, jardines, piscinas y vistas, a la hora del día que mejor los muestra.",
            "h1": "Viviendas que se venden <em>por su luz</em>.",
            "lead": "Villas, chalets y viviendas de alto standing visualizadas con el cuidado que merecen: materiales, jardines, piscinas y vistas, a la hora del día que mejor los muestra.",
            "why_l": "Lo que marca la diferencia", "why_h": "El detalle es el argumento",
            "why": [("Materiales de cerca", "Piedra, madera, vidrio y textiles representados para que el comprador casi pueda tocarlos."),
                    ("La hora justa", "Mañana, atardecer o noche: cada vista en el momento que mejor enseña la casa."),
                    ("Fuera tanto como dentro", "En una vivienda de alto standing, el jardín, la terraza y la piscina pesan tanto como el salón."),
                    ("Pocas vistas, muy cuidadas", "Para una sola vivienda funciona mejor un conjunto corto de imágenes potentes que una galería larga.")],
            "pack_l": "Un conjunto tipo", "pack_h": "Lo que suele necesitar una villa",
            "pack": ["La fachada principal desde el jardín", "Piscina y terraza", "La casa al anochecer con las luces encendidas",
                     "Salón y cocina abiertos al exterior", "Dormitorio y baño principales", "Una vista aérea de la parcela"],
            "work_l": "Viviendas", "work_h": "Villas y viviendas de alto standing",
            "faq": [("¿Puedes mostrar la casa de noche?", "Sí. Una vista al anochecer o de noche con el interior iluminado suele ser la imagen que mejor vende una vivienda de alto standing."),
                    ("¿Quién elige el mobiliario y la decoración?", "Propongo un estilo acorde con la arquitectura y el comprador, y lo ajustamos con tus referencias antes de los renders finales."),
                    ("¿Compensa para una sola vivienda?", "Sí. Con un conjunto corto de cuatro a seis vistas bien elegidas basta para presentar una villa en un portal, un dossier o una venta privada."),
                    ("¿Sirven las imágenes para compradores extranjeros?", "Sí. Recibes archivos en alta resolución para impresión y web, listos para portales internacionales y presentaciones.")],
            "cta": "Cuéntame la vivienda",
        },
    },
    "interiors": {
        "file": "interior-design.html", "es_file": "interiorismo.html",
        "interiors_only": True, "pack_pic": ("quinta-atlantica", "interior-03.jpg"),
        "projects": ["penaherbosa-27", "quinta-atlantica", "la-gerra", "infantes-15", "perez-galdos", "suances"],
        "hero": ("penaherbosa-27", "interior-01.jpg"),
        "en": {
            "nav": "Interior designers", "label": "For interior designers and show homes",
            "title": "Interior visualization for interior designers and show homes — archviz·dm",
            "desc": "Interior renders for interior designers, developers and virtual show homes: finishes, furniture and natural light that help to decide and to sell.",
            "h1": "Interiors you <em>want to live in</em>.",
            "lead": "Finishes, furniture and natural light that help to decide and to sell.",
            "why_l": "What the images are for", "why_h": "Decide before building",
            "why": [("Choosing finishes", "Compare floors, worktops or tiles in the same view before ordering anything."),
                    ("A virtual show home", "Show the furnished home to buyers without building a show flat."),
                    ("Natural light", "How the space feels with daylight, sun through the curtains or warm evening light."),
                    ("Lived-in, not empty", "Furniture, objects and people make the scale and the use of each room easy to understand.")],
            "pack_l": "A typical set", "pack_h": "What an interior set usually includes",
            "pack": ["Living and dining room", "Kitchen with its finishes", "Main bedroom",
                     "Bathroom", "Close-ups of materials and details", "Finish options for the same view"],
            "work_l": "Interiors", "work_h": "Selected interiors",
            "faq": [("Can you show several finish options?", "Yes. The same view can be rendered with different materials so the client or the buyer can compare them."),
                    ("Do you choose the furniture?", "I propose it following your style and references; if you work with specific brands or pieces, I use them."),
                    ("Can you work from our material catalogue?", "Yes. Send me the references, samples or product codes and I recreate them in the scene."),
                    ("Do you do interiors without exteriors?", "Yes. Many projects are interiors only: a show home, a refurbishment or a single room.")],
            "cta": "Tell me about the interior",
        },
        "es": {
            "nav": "Interioristas", "label": "Para interioristas y pisos piloto",
            "title": "Infografías de interiores para interioristas y pisos piloto — archviz·dm",
            "desc": "Infografías de interiores para interioristas, promotoras y pisos piloto virtuales: acabados, mobiliario y luz natural que ayudan a decidir y a vender.",
            "h1": "Interiores en los que <em>apetece vivir</em>.",
            "lead": "Acabados, mobiliario y luz natural que ayudan a decidir y a vender.",
            "why_l": "Para qué sirven las imágenes", "why_h": "Decidir antes de obrar",
            "why": [("Elegir acabados", "Comparar suelos, encimeras o revestimientos en la misma vista antes de pedir nada."),
                    ("Un piso piloto virtual", "Enseñar la vivienda amueblada a los compradores sin construir un piso piloto."),
                    ("Luz natural", "Cómo se siente el espacio con luz de día, sol entre las cortinas o la luz cálida de la tarde."),
                    ("Habitado, no vacío", "Muebles, objetos y personas hacen fácil entender la escala y el uso de cada estancia.")],
            "pack_l": "Un conjunto tipo", "pack_h": "Lo que suele incluir un conjunto de interiores",
            "pack": ["Salón comedor", "Cocina con sus acabados", "Dormitorio principal",
                     "Baño", "Detalles de materiales", "Opciones de acabados en una misma vista"],
            "work_l": "Interiores", "work_h": "Interiores seleccionados",
            "faq": [("¿Puedes mostrar varias opciones de acabados?", "Sí. La misma vista se puede renderizar con distintos materiales para que el cliente o el comprador los compare."),
                    ("¿Eliges tú el mobiliario?", "Lo propongo siguiendo tu estilo y tus referencias; si trabajas con marcas o piezas concretas, uso esas."),
                    ("¿Puedes trabajar con nuestro catálogo de materiales?", "Sí. Envíame las referencias, muestras o códigos de producto y los recreo en la escena."),
                    ("¿Haces interiores sin exteriores?", "Sí. Muchos proyectos son solo de interiores: un piso piloto, una reforma o una sola estancia.")],
            "cta": "Cuéntame el interior",
        },
    },
    "builders": {
        "file": "construction-companies.html", "es_file": "constructoras.html",
        "projects": ["la-gerra", "abra-de-la-marina", "novalinas", "amura", "quinta-atlantica", "villas-de-quintana"],
        "hero": ("la-gerra", "exterior-01.jpg"),
        "en": {
            "nav": "Construction companies", "label": "For construction companies",
            "title": "3D visualization for construction companies — archviz·dm",
            "desc": "Renders for construction companies: images for tenders, site hoardings, the sales team and the owners, made from the project drawings.",
            "h1": "From plan <em>to site</em>, everyone sees the same.",
            "lead": "Visualization for construction companies: images for tenders, site hoardings, the sales team and the owners, made from the project drawings.",
            "why_l": "What the images are for", "why_h": "One image, many audiences",
            "why": [("Tenders and proposals", "Show the finished result in the offer, not only the plans and the budget."),
                    ("Site hoardings", "Large-format images that present the building on site while it is being built."),
                    ("Explaining the project", "Clear views help to explain the project to the owner, suppliers and the team."),
                    ("Handover and portfolio", "Images for the developer, the buyers and your company’s own portfolio.")],
            "pack_l": "A typical set", "pack_h": "What a construction company usually needs",
            "pack": ["An aerial view of the whole development", "Street-level views", "Large-format images for hoardings",
                     "Communal areas and entrance", "A short animation", "Files ready for print and web"],
            "work_l": "Developments", "work_h": "Selected developments",
            "faq": [("Can the images be printed on a large hoarding?", "Yes. Tell me the final size and the images are rendered at the resolution it needs."),
                    ("Can you work from the execution drawings?", "Yes. Plans, elevations and sections in DWG or PDF, from the basic design to the execution project."),
                    ("Can the same model serve several phases?", "Yes. The 3D model is kept, so new views or phases can be added later without starting over."),
                    ("Can you meet a tender deadline?", "Tell me the submission date in the first contact and we plan the views back from it.")],
            "cta": "Tell me about the project",
        },
        "es": {
            "nav": "Constructoras", "label": "Para constructoras",
            "title": "Infografías 3D para constructoras — archviz·dm",
            "desc": "Infografías para constructoras: imágenes para licitaciones, lonas de obra, el equipo comercial y la propiedad, a partir de los planos del proyecto.",
            "h1": "Del plano <em>a la obra</em>, todos ven lo mismo.",
            "lead": "Visualización para constructoras: imágenes para licitaciones, lonas de obra, el equipo comercial y la propiedad, a partir de los planos del proyecto.",
            "why_l": "Para qué sirven las imágenes", "why_h": "Una imagen, muchos públicos",
            "why": [("Licitaciones y ofertas", "Enseñar el resultado terminado en la oferta, no solo los planos y el presupuesto."),
                    ("Lonas y vallas de obra", "Imágenes de gran formato que presentan el edificio en la propia obra mientras se construye."),
                    ("Explicar el proyecto", "Vistas claras que ayudan a explicar el proyecto a la propiedad, los proveedores y el equipo."),
                    ("Entrega y portfolio", "Imágenes para la promotora, los compradores y el portfolio de tu propia empresa.")],
            "pack_l": "Un conjunto tipo", "pack_h": "Lo que suele necesitar una constructora",
            "pack": ["Una vista aérea de todo el conjunto", "Vistas a pie de calle", "Imágenes en gran formato para lonas",
                     "Zonas comunes y acceso", "Una animación corta", "Archivos listos para imprenta y web"],
            "work_l": "Promociones", "work_h": "Promociones seleccionadas",
            "faq": [("¿Se pueden imprimir las imágenes en una lona grande?", "Sí. Dime el tamaño final y las imágenes se renderizan a la resolución que necesita."),
                    ("¿Puedes trabajar con los planos de ejecución?", "Sí. Plantas, alzados y secciones en DWG o PDF, del proyecto básico al de ejecución."),
                    ("¿El mismo modelo sirve para varias fases?", "Sí. El modelo 3D se conserva, así que se pueden añadir vistas o fases más adelante sin empezar de cero."),
                    ("¿Puedes ajustarte a la fecha de una licitación?", "Dime la fecha de entrega en el primer contacto y planificamos las vistas hacia atrás.")],
            "cta": "Cuéntame el proyecto",
        },
    },
})


EXTRA_TXT = {
    "developers": {
        "en": {"l": "Planned back from the launch", "h": "What to prepare at each stage",
               "steps": [("Before the launch", "Façade, aerial view and the development’s logo: the images that open the campaign and the conversations with investors."),
                         ("Launch", "Website, portals and brochure: show-home interiors and communal areas join the exteriors."),
                         ("During the works", "Hoardings, social media and a short animation keep the development visible while it is built."),
                         ("Last homes", "New views of the homes still for sale, or a night view to refresh the campaign.")],
               "ch": "Where the images are used", "chips": ["Development website", "Property portals", "Brochure and dossier", "Hoardings and fences", "Social media", "Sales office", "Investor presentation"]},
        "es": {"l": "Planificado desde el lanzamiento", "h": "Qué preparar en cada etapa",
               "steps": [("Antes del lanzamiento", "Fachada, vista aérea y logo de la promoción: las imágenes que abren la campaña y las conversaciones con inversores."),
                         ("Lanzamiento", "Web, portales y folleto: a los exteriores se suman los interiores tipo y las zonas comunes."),
                         ("Durante la obra", "Lonas, redes sociales y una animación corta mantienen la promoción visible mientras se construye."),
                         ("Últimas viviendas", "Vistas nuevas de las viviendas que quedan por vender, o una vista nocturna para renovar la campaña.")],
               "ch": "Dónde se usan las imágenes", "chips": ["Web de la promoción", "Portales inmobiliarios", "Folleto y dossier", "Lonas y vallas", "Redes sociales", "Oficina de ventas", "Presentación a inversores"]},
    },
    "builders": {
        "en": {"l": "Large format", "h": "Images made for the site fence", "size": "Final size of the hoarding",
               "p": "Tell me the final size of the hoarding and the images are rendered at the resolution it needs, so they stay sharp at several metres wide.",
               "steps": [("Tender", "One or two strong views for the offer."), ("Works", "Hoardings and fences while the building goes up."), ("Handover", "Images for the owner, the buyers and your portfolio.")]},
        "es": {"l": "Gran formato", "h": "Imágenes pensadas para la valla de obra", "size": "Tamaño final de la lona",
               "p": "Dime el tamaño final de la lona y las imágenes se renderizan a la resolución que necesita, para que se vean nítidas a varios metros de ancho.",
               "steps": [("Licitación", "Una o dos vistas potentes para la oferta."), ("Obra", "Lonas y vallas mientras se levanta el edificio."), ("Entrega", "Imágenes para la propiedad, los compradores y tu portfolio.")]},
    },
    "architects": {
        "en": {"l": "Competitions", "h": "Planned back from the deadline",
               "steps": [("Submission date", "The starting point: tell me the deadline in the first contact."), ("Views agreed", "We choose together which images the panels need."),
                         ("Camera angles approved", "Framing and atmosphere are fixed before rendering."), ("Final images", "Delivered with time to lay out the panels.")],
               "rule_l": "Your project, your criteria", "rules": [("You decide", "Materials, framing and the final look."), ("I propose", "Camera angles, light and atmosphere."), ("We agree", "Everything before the final renders.")]},
        "es": {"l": "Concursos", "h": "Planificado desde la fecha de entrega",
               "steps": [("Fecha de entrega", "El punto de partida: dime la fecha en el primer contacto."), ("Vistas acordadas", "Elegimos juntos qué imágenes necesitan los paneles."),
                         ("Encuadres aprobados", "El encuadre y la atmósfera se cierran antes de renderizar."), ("Imágenes finales", "Entregadas con tiempo para maquetar los paneles.")],
               "rule_l": "Tu proyecto, tu criterio", "rules": [("Tú decides", "Materiales, encuadres y el aspecto final."), ("Yo propongo", "Encuadres, luz y atmósfera."), ("Lo acordamos", "Todo, antes de los renders finales.")]},
    },
    "luxury": {
        "en": {"l": "Day and night", "h": "The same house, at two moments", "day": "By day", "night": "By night",
               "p": "A high-end home is also sold at night: the lit interior, the pool and the garden lights tell a different story from the daylight view.",
               "mat_l": "Up close", "mat_h": "Materials you can almost touch", "mats": ["Stone and marble", "Timber", "Textiles", "Glass and light"]},
        "es": {"l": "Día y noche", "h": "La misma casa, en dos momentos", "day": "De día", "night": "De noche",
               "p": "Una vivienda de alto standing también se vende de noche: el interior iluminado, la piscina y las luces del jardín cuentan otra historia que la vista de día.",
               "mat_l": "De cerca", "mat_h": "Materiales que casi se pueden tocar", "mats": ["Piedra y mármol", "Madera", "Textiles", "Vidrio y luz"]},
    },
    "interiors": {
        "en": {"l": "Room by room", "h": "A whole home, inside", "p": "An interior set covers every room the buyer will ask about. This is a complete example, room by room.",
               "rooms": ["Living-dining room", "Kitchen", "Dining area", "Main bedroom", "Bedroom", "Bathroom"]},
        "es": {"l": "Estancia a estancia", "h": "Una vivienda completa, por dentro", "p": "Un conjunto de interiores recorre todas las estancias por las que preguntará el comprador. Este es un ejemplo completo, estancia a estancia.",
               "rooms": ["Salón-comedor", "Cocina", "Comedor", "Dormitorio principal", "Dormitorio", "Baño"]},
    },
}


def landing_extra(key):
    """A block that only one landing has."""
    c = EXTRA_TXT.get(key, {}).get(LANG)
    if not c:
        return ""
    P = lambda f: next(p for p in DATA if p["folder"] == f)
    pic = lambda f, n, sizes="(max-width:900px) 100vw, 50vw", cls="": f'<img{cls} src="{img(P(f), n)}"{rs(P(f), n, sizes)} alt="{e(P(f)["title"])}" loading="lazy">'
    head_ = lambda: f'<div class="sec-head rv"><div><span class="mono label">({e(c["l"])})</span><h2 class="display">{e(c["h"])}</h2></div></div>'
    if key == "developers":
        steps = "".join(f'<li><span class="tl-dot" aria-hidden="true"></span><b>{e(a)}</b><p>{e(b)}</p></li>' for a, b in c["steps"])
        chips = "".join(f"<li>{e(x)}</li>" for x in c["chips"])
        return f"""<section class="ln-x" style="padding-top:0"><div class="wrap">{head_()}
  <ol class="tl rv">{steps}</ol>
  <div class="ch rv"><span class="mono label">({e(c['ch'])})</span><ul class="chips">{chips}</ul></div>
</div></section>"""
    if key == "builders":
        steps = "".join(f'<li><span class="ln-n">{n + 1:02d}</span><b>{e(a)}</b><p>{e(b)}</p></li>' for n, (a, b) in enumerate(c["steps"]))
        return f"""<section class="ln-x" style="padding-top:0"><div class="wrap">{head_()}
  <div class="hoard rv"><div class="hoard-f">{pic("quinta-atlantica", "hero.jpg", "100vw")}<span class="hoard-w mono">← {e(c['size'])} →</span></div></div>
  <div class="hoard-b rv"><p class="sec-sub">{e(c['p'])}</p><ol class="ph3">{steps}</ol></div>
</div></section>"""
    if key == "architects":
        steps = "".join(f'<li><span class="tl-dot" aria-hidden="true"></span><b>{e(a)}</b><p>{e(b)}</p></li>' for a, b in c["steps"])
        rules = "".join(f'<li><b>{e(a)}</b><span>{e(b)}</span></li>' for a, b in c["rules"])
        return f"""<section class="ln-x" style="padding-top:0"><div class="wrap">{head_()}
  <ol class="tl tl-back rv">{steps}</ol>
  <div class="rules rv"><span class="mono label">({e(c['rule_l'])})</span><ul>{rules}</ul></div>
</div></section>"""
    if key == "luxury":
        crops = [("quinta-atlantica", "interior-03.jpg", "35% 88%"), ("quinta-atlantica", "interior-08.jpg", "62% 78%"), ("quinta-atlantica", "interior-05.jpg", "55% 72%"), ("quinta-atlantica", "interior-02.jpg", "62% 38%")]
        mats = "".join(f'<figure class="mat"><span class="mat-f"><img src="{img(P(f), n)}" alt="" loading="lazy" style="--o:{pos}"></span><figcaption>{e(lbl)}</figcaption></figure>' for (f, n, pos), lbl in zip(crops, c["mats"]))
        return f"""<section class="ln-x" style="padding-top:0"><div class="wrap">{head_()}
  <div class="dn rv"><figure>{pic("abra-de-la-marina", "hero.jpg")}<figcaption class="mono">{e(c['day'])}</figcaption></figure><figure>{pic("abra-de-la-marina", "exterior-11.jpg")}<figcaption class="mono">{e(c['night'])}</figcaption></figure></div>
  <p class="sec-sub rv" style="margin-top:22px">{e(c['p'])}</p>
  <div class="sec-head rv" style="margin-top:clamp(64px,7vw,112px)"><div><span class="mono label">({e(c['mat_l'])})</span><h2 class="display">{e(c['mat_h'])}</h2></div></div>
  <div class="mats rv">{mats}</div>
</div></section>"""
    if key == "interiors":
        rooms = list(zip(c["rooms"], ["interior-12.jpg", "interior-02.jpg", "interior-01.jpg", "interior-09.jpg", "interior-08.jpg", "interior-10.jpg"]))
        tabs = "".join(f'<button type="button" class="rm-t{" on" if n == 0 else ""}" data-i="{n}" aria-pressed="{"true" if n == 0 else "false"}">{e(r)}</button>' for n, (r, _) in enumerate(rooms))
        imgs = "".join(f'<img class="rm-i{" on" if n == 0 else ""}" src="{img(P("penaherbosa-27"), f)}"{rs(P("penaherbosa-27"), f, "100vw")} alt="{e(r)}" loading="lazy">' for n, (r, f) in enumerate(rooms))
        return f"""<section class="ln-x" style="padding-top:0"><div class="wrap">{head_()}
  <p class="sec-sub rv" style="margin:-8px 0 28px">{e(c['p'])}</p>
  <div class="rooms rv"><div class="rm-tabs mono" role="group">{tabs}</div><div class="rm-f">{imgs}</div><span class="rm-cap mono">Peñaherbosa 27 · Santander</span></div>
</div></section>"""
    return ""


SPOTLIGHT = {"developers": ("quinta-atlantica", ["exterior-04.jpg", "interior-03.jpg", "interior-05.jpg"]),
             "builders": ("la-gerra", ["exterior-01.jpg", "exterior-03.jpg", "exterior-02.jpg"]),
             "architects": ("perez-galdos", ["exterior-04.jpg", "exterior-02.jpg", "interior-01.jpg"]),
             "interiors": ("penaherbosa-27", ["interior-05.jpg", "interior-04.jpg", "interior-03.jpg"]),
             "luxury": ("infantes-15", ["exterior-01.jpg", "interior-01.jpg", "interior-02.jpg"])}


def spotlight(key):
    """Landing block: one project told as a short case (brief + approach from the project data), with three images."""
    if key not in SPOTLIGHT:
        return ""
    f, pics = SPOTLIGHT[key]
    p = next(x for x in DATA if x["folder"] == f)
    pics = [n for n in pics if (ROOT / "assets" / "projects" / f / n).exists()][:3]
    ims = "".join(f'<span class="sp-i sp-i{k}"><img src="{img(p, n)}"{rs(p, n, "(max-width:900px) 100vw, 40vw")} alt="{e(p["title"])}" loading="lazy"></span>' for k, n in enumerate(pics))
    return f"""<section class="spot" style="padding-top:0">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({t("Case study")})</span><h2 class="display">{e(p['title'])}</h2></div></div>
    <div class="sp-grid rv">
      <div class="sp-ims">{ims}</div>
      <div class="sp-txt">
        <span class="mono sp-loc">{e(p['location'])}</span>
        <div><span class="mono label">({t("The brief")})</span><p>{e(p['brief'])}</p></div>
        <div><span class="mono label">({t("The approach")})</span><p>{e(p['approach'])}</p></div>
        <a class="ulink" href="{href(p)}">{t("See the full project")} →</a>
      </div>
    </div>
  </div>
</section>"""


def landing_page(key):
    """Landing for one audience (developers / architects): pitch, uses, typical set, selected projects, FAQ."""
    L = LANDINGS[key]
    c = L[LANG]
    hp = next(p for p in DATA if p["folder"] == L["hero"][0])
    projs = [p for f in L["projects"] for p in DATA if p["folder"] == f]
    why = "".join(f'<li class="ln-w"><span class="ln-n">{n + 1:02d}</span><h3>{e(a)}</h3><p>{e(b)}</p></li>' for n, (a, b) in enumerate(c["why"]))
    pack = "".join(f'<li><span class="deal-i"><svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>{e(x)}</li>' for x in c["pack"])
    inner = L.get("interiors_only")
    pic_of = lambda p: "index_int.jpg" if inner and (ROOT / "assets" / "projects" / p["folder"] / "index_int.jpg").exists() else "index.jpg"
    cards = "\n".join(pcard(p, pic=pic_of(p)) for p in projs)
    pk = L.get("pack_pic", (projs[1]["folder"], "index.jpg"))
    pp = next(p for p in DATA if p["folder"] == pk[0])
    faqs = "\n".join(f'        <details><summary><span class="mono n">{num(n + 1)}</span>{e(q)}</summary><p>{e(a)}</p></details>' for n, (q, a) in enumerate(c["faq"]))
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": LANG,
          "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in c["faq"]]}
    return head(c["title"], c["desc"], path=L["file"], ld=[crumbs([(t("Home"), "index.html"), (c["nav"], L["file"])]), ld], og=f"assets/projects/{hp['folder']}/{L['hero'][1]}") + header("", home="index.html", cur=L["file"]) + f"""
<main id="main">
<section class="ln-hero on-img">
  <img class="ln-bg" src="{img(hp, L['hero'][1])}"{rs(hp, L['hero'][1], '100vw')} alt="{e(hp['title'])}" width="2400" height="1350" fetchpriority="high">
  <span class="hx-shade" aria-hidden="true"></span>
  <div class="wrap ln-cap">
    <h1>{c['h1']}</h1>
  </div>
</section>

<section>
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({e(c['why_l'])})</span><h2 class="display">{e(c['why_h'])}</h2></div></div>
    <ol class="ln-why rv">{why}</ol>
  </div>
</section>

{landing_extra(key)}

<section class="deal" style="padding-top:0">
  <div class="wrap deal-grid ln-pack">
    <div class="deal-card deal-in rv">
      <span class="mono label">({e(c['pack_l'])})</span>
      <h2 class="deal-h">{e(c['pack_h'])}</h2>
      <ul>{pack}</ul>
    </div>
    <div class="ln-pic rv"><img src="{img(pp, pk[1])}"{rs(pp, pk[1], '(max-width:900px) 100vw, 50vw')} alt="{e(pp['title'])}" width="1200" height="800" loading="lazy"></div>
  </div>
</section>

{spotlight(key)}

<section style="padding-top:0">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({e(c['work_l'])})</span><h2 class="display">{e(c['work_h'])}</h2></div></div>
    <div class="pgrid ix-body">
{cards}
    </div>
    <a class="all-link rv" href="{pg('projects.html')}"><span>{t("All projects")}</span><span class="mono">{num(len(DATA))}</span><span class="ar" aria-hidden="true">→</span></a>
  </div>
</section>

<section id="faq">
  <div class="wrap faq">
    <div class="faq-aside rv"><span class="mono label">(FAQ)</span><h2 class="display">{t("Good<br>questions")}</h2></div>
    <div class="faq-list rv">
{faqs}
    </div>
  </div>
</section>

{contact_section()}
</main>
""" + footer("")


def services_page():
    """Overview of the services: one large row per service, each with an image from the work, linking to its page."""
    rows = []
    for n, sv in enumerate(SVCS[:4]):
        pr, pic = service_pic(n, sv)
        inc = "".join(f"<li>{e(x)}</li>" for x in sv["includes"])
        rows.append(f"""    <a class="svrow svtxt rv" href="{pg('services/' + sv['slug'] + '.html')}">
      <span class="sv-body"><span class="sv-top"><span class="sv-t"><span class="sv-n">{n + 1:02d}</span>{e(sv['short'])}</span><span class="sv-lead">{e(sv['lead'])}</span></span>
        <span class="sv-bot"><ul class="chips">{inc}</ul>{(lambda w: f'<span class="mono sv-work">{t("{n} projects in the portfolio").replace("{n}", str(w[1]))}</span>' if w else "")(svc_work(sv))}<span class="mono sv-go">{t("Learn more")} <span class="ar">→</span></span></span></span>
    </a>""")
    aud = "".join(f'<a class="aud rv" href="{pg(L["file"])}"><span class="mono label">({e(L[LANG]["label"])})</span><span class="aud-t">{L[LANG]["h1"]}</span><span class="mono aud-go">{t("Learn more")} <span class="ar">→</span></span></a>' for L in (LANDINGS[k] for k in LANDING_ORDER))
    local = SVCS[4] if len(SVCS) > 4 else None
    loc_line = f"""<section class="teaser"><div class="wrap tz rv"><span class="mono label">(Santander)</span><div class="tz-body"><p class="tz-lead">{e(local['lead'])}</p><a class="mono ulink" href="{pg('services/' + local['slug'] + '.html')}">{e(local['short'])} →</a></div></div></section>""" if local else ""
    return head(t("Services — archviz·dm"), t("Architectural visualization services: exterior and interior renders, animation and sales material for developments."),
                path="services.html", ld=[crumbs([(t("Home"), "index.html"), (t("Services"), "services.html")])]) + header("", home="index.html", cur="services.html") + f"""
<main id="main">
<section class="p-top">
  <div class="wrap">
    <span class="mono label">({t("Services")})</span>
    <h1 class="display">{t("What<br>I do")}</h1>
  </div>
</section>
<section style="padding-top:0">
  <div class="wrap svlist">
{chr(10).join(rows)}
  </div>
</section>
{loc_line}
<section class="aud-sec"><div class="wrap aud-grid">{aud}</div></section>
{contact_section()}
</main>
""" + footer("")


def service_page(sv):
    base = "../"
    li = lambda xs: "".join(f"<li>{e(x)}</li>" for x in xs)
    rel = [p for p in DATA if p["type"] in sv["types"]][:3]
    cards = "\n".join(pcard(p, base) for p in rel)
    faqs = "\n".join(f'        <details><summary><span class="mono n">{num(n + 1)}</span>{e(q)}</summary><p>{e(a)}</p></details>' for n, (q, a) in enumerate(sv["faqs"]))
    path = f"services/{sv['slug']}.html"
    ld = [crumbs([(t("Home"), "index.html"), (t("Services"), "services.html"), (sv["short"], path)]),
          {"@context": "https://schema.org", "@type": "Service", "name": sv["title"], "description": sv["meta"], "areaServed": ["Cantabria", t("Spain")], "inLanguage": LANG,
           "provider": {"@type": "ProfessionalService", "name": SITE_NAME, "url": canon("index.html", LANG)}}]
    others = "".join(f'<a href="{posixpath.basename(pg("services/" + x["slug"] + ".html"))}">{e(x["short"])}</a>' for x in SVCS if x["slug"] != sv["slug"])
    return head(f"{sv['title']} | archviz·dm", sv["meta"], base, path=path, ld=ld) + header(base, cur=path) + f"""
<main id="main">
<section class="p-top">
  <div class="wrap">
    {crumb_nav([(t("Home"), base + "index.html"), (t("Services"), base + pg("services.html")), (sv["short"], None)])}
    <h1 class="display">{e(sv['title'])}</h1>
  </div>
</section>
<section class="brief">
  <div class="wrap brief-grid">
    <div class="rv"><span class="mono label">({t("Overview")})</span></div>
    <p class="brief-lead rv">{e(sv['lead'])}</p>
    <div class="brief-cols rv">
      <div><span class="mono label">({t("What you get")})</span><ul class="mono">{li(sv['includes'])}</ul></div>
      <div><span class="mono label">({t("Useful for")})</span><ul class="mono">{li(sv['usefulFor'])}</ul></div>
    </div>
  </div>
</section>
{"" if not rel else f'''<section style="padding-top:0">
  <div class="wrap">
    <div class="sec-head rv"><div><span class="mono label">({t("Related work")})</span><h2 class="display">{t("Selected<br>projects")}</h2></div>
      <a class="mono ulink" href="{base}{pg("projects.html")}">{t("All projects →")}</a></div>
    <div class="pgrid">
{cards}
    </div>
  </div>
</section>'''}
<section class="cta-mini">
  <div class="wrap cta-row rv">
    <p class="display">{t("What would it cost?")}</p>
    <a class="btn" href="{base}{pg("3d-rendering-cost.html")}">{t("How it is priced")} <span class="ar">→</span></a>
  </div>
</section>
<section id="faq">
  <div class="wrap faq">
    <div class="faq-aside rv"><span class="mono label">(FAQ)</span><h2 class="display">{t("Good<br>questions")}</h2>
      <p class="svc-others mono">{t("Also:")} {others}</p></div>
    <div class="faq-list rv">
{faqs}
    </div>
  </div>
</section>
{contact_section(base)}
</main>
""" + footer(base)


# ----- Página oculta para prospección: /lanzamiento -----
# Solo en español. No se enlaza desde la web, no está en el sitemap y lleva noindex.
# Se personaliza con el enlace: lanzamiento?para=quorum-promociones&tipo=promotora|arquitecto|reforma
LAUNCH_AUD = [
    ("promotora", "Promotoras e inmobiliarias", "Tu próxima promoción, lista para vender desde el primer día.",
     "Imágenes, vídeo, marca, catálogo y web con un solo proveedor, a tiempo para abrir la venta sobre plano.",
     ["Exteriores e interiores para vender sobre plano", "Logo e identidad de la promoción", "Catálogo, valla de obra y landing", "Entregas por fases, sin coordinar a tres proveedores"],
     ("amura", "hero.jpg"), "Ideal si vas a lanzar una promoción"),
    ("arquitecto", "Estudios de arquitectura", "Tu proyecto, visto antes de construirse.",
     "Un colaborador al que recomendar con tranquilidad: trabajo con tus planos, respeto tu diseño y te hago quedar bien ante el promotor.",
     ["Imágenes para concurso, licencia o presentación", "Fiel a tus planos y materiales", "Material de venta si el promotor lo necesita", "Trato directo y discreto, sin intermediarios"],
     ("villas-de-quintana", "exterior-08.jpg"), "Ideal si presentas un proyecto"),
    ("reforma", "Empresas de reformas", "Que tus clientes vean su casa reformada antes de empezar.",
     "Imágenes realistas del resultado para cerrar presupuestos: tu cliente decide antes, con menos dudas y menos cambios en obra.",
     ["Interiores fotorrealistas de la vivienda reformada", "Alternativas de materiales y acabados", "Imágenes para tu web y tus redes", "Plazos cerrados desde el primer día"],
     ("penaherbosa-27", "interior-02.jpg"), "Ideal si vendes reformas"),
]
LAUNCH_HERO = {
    "": ("Vende antes de construir", "Imágenes, vídeo y material de venta para tu próximo proyecto."),
    "promotora": ("Vende antes de construir", "Imágenes, vídeo y material de venta para lanzar tu próxima promoción."),
    "arquitecto": ("Tu proyecto, antes de existir", "Interiores y exteriores fieles a tus planos, para presentar y convencer."),
    "reforma": ("Su casa, antes de la obra", "Interiores fotorrealistas para cerrar presupuestos con tus clientes."),
}
LAUNCH_SERIES = [
    ("edificios", "Edificios residenciales", "amura", ["hero.jpg", "exterior-06.jpg", "exterior-07.jpg"],
     "Fachada, accesos, zonas comunes y vistas: todo lo necesario para vender un edificio entero sobre plano."),
    ("lujo", "Viviendas de lujo", "villas-de-quintana", ["hero.jpg", "exterior-04.jpg", "exterior-02.jpg"],
     "Exteriores, jardín y piscina con la luz de cada momento del día, para viviendas que se venden por cómo se viven."),
    ("interiores", "Interiores", "penaherbosa-27", ["hero.jpg", "interior-04.jpg", "interior-08.jpg"],
     "Viviendas ambientadas con luz y materiales reales. Para estudios de arquitectura, interiorismo y empresas de reformas."),
]
LAUNCH_PHASES = [
    ("Exteriores", "Lo primero que ve el comprador: fachada, entorno y vista aérea.", ["Infografías exteriores", "Vista aérea", "Fotomontaje en el entorno"],
     '<path d="M6 42V18l14-8 14 8v24M6 42h36M34 42V24h8v18M14 24h4m4 0h4M14 31h4m4 0h4"/>'),
    ("Interiores", "Viviendas ambientadas para que se imagine viviendo dentro.", ["Salón y cocina", "Dormitorios y baños", "Planos comerciales"],
     '<path d="M8 34v-9a4 4 0 0 1 4-4h24a4 4 0 0 1 4 4v9M5 34h38v6H5zM10 40v3m28-3v3M14 21v-5a3 3 0 0 1 3-3h14a3 3 0 0 1 3 3v5"/>'),
    ("Vídeo", "Un recorrido que se comparte solo, en la web y en redes.", ["Vídeo Full HD", "Clips para redes"],
     '<rect x="6" y="11" width="36" height="26"/><path d="M21 19v10l8-5z"/><path d="M6 42h36"/>'),
    ("Material de venta", "Todo listo para abrir la oficina de ventas.", ["Logo y marca", "Catálogo y folletos", "Valla y lona de obra", "Landing"],
     '<path d="M8 10h22l10 10v22H8z"/><path d="M30 10v10h10M14 28h20M14 34h14"/>'),
]
LAUNCH_HERO_PL = {
    "": ("Vended antes de construir", "Imágenes, vídeo y material de venta para vuestro próximo proyecto."),
    "promotora": ("Vended antes de construir", "Imágenes, vídeo y material de venta para lanzar vuestra próxima promoción."),
    "arquitecto": ("Vuestro proyecto, antes de existir", "Interiores y exteriores fieles a vuestros planos, para presentar y convencer."),
    "reforma": ("Su casa, antes de la obra", "Interiores fotorrealistas para cerrar presupuestos con vuestros clientes."),
}
LAUNCH_CLIENT = {
    "": ("Cuando arranque vuestro próximo proyecto, puedo teneros las imágenes y el material de venta listos antes de que empiece la obra.",
         ["Infografías exteriores e interiores", "Vídeo y material de venta", "Un solo interlocutor, por fases"]),
    "promotora": ("Cuando arranquéis vuestra próxima promoción, puedo teneros las imágenes y todo el material listos antes de abrir la venta.",
                  ["Infografías y vídeo para vender sobre plano", "Marca, catálogo, valla y landing de la promoción", "Un solo interlocutor y entregas por fases"]),
    "arquitecto": ("Cuando presentéis vuestro próximo proyecto, puedo ayudaros a que se entienda y convenza desde la primera imagen.",
                   ["Imágenes para concurso, licencia o cliente", "Fieles a vuestros planos, materiales y criterio", "Material de venta si el promotor lo necesita"]),
    "reforma": ("Cuando preparéis vuestro próximo presupuesto, vuestro cliente podrá ver su casa reformada antes de decidir.",
                ["Interiores fotorrealistas de la reforma", "Alternativas de acabados para elegir", "Imágenes para vuestra web y vuestras redes"]),
}
LAUNCH_NAV = [("para-ti", "Para vosotros"), ("trabajos", "Trabajos"), ("para-quien", "Para quién"), ("formatos", "Formatos"), ("proceso", "Proceso")]
LAUNCH_CLIPS = 4  # assets/lanzamiento/hero-N-{1600,960}.mp4 + hero-N.jpg


def _ph(x, y, w, h, dims, label="Tu proyecto aquí", r=3):
    """Hueco para el proyecto: bloque con icono de imagen, etiqueta y medidas (unidades del viewBox)."""
    fs = round(max(8, min(w * .07, h * .095, 18)), 1)
    cx, cy = x + w / 2, y + h / 2
    tw, th = fs * 9.2, fs * 3.1
    k = fs * 1.15  # escala del icono
    iy = cy - fs * 1.55 - k
    icon = (f'<g class="ic"><rect x="{cx - k*1.5:.1f}" y="{iy - k:.1f}" width="{k*3:.1f}" height="{k*2.2:.1f}" rx="{k*.25:.1f}"/>'
            f'<path d="M{cx - k*1.5:.1f} {iy + k*1.05:.1f}l{k*1.05:.1f}-{k*1.05:.1f} {k*.75:.1f} {k*.7:.1f} {k*.5:.1f}-{k*.45:.1f} {k*1.2:.1f} {k*.8:.1f}"/>'
            f'<circle class="sun" cx="{cx + k*.75:.1f}" cy="{iy - k*.35:.1f}" r="{k*.32:.1f}"/></g>') if h > fs * 6.6 else ""
    ty = cy + (fs * .9 if icon else 0)
    return (f'<g class="ph"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/>'
            f'<path class="x" d="M{x + r} {y + r}L{x + w - r} {y + h - r}M{x + w - r} {y + r}L{x + r} {y + h - r}"/>' + icon +
            f'<rect class="tag" x="{cx - tw/2:.1f}" y="{ty - th/2:.1f}" width="{tw:.1f}" height="{th:.1f}" rx="{fs*.3:.1f}"/>'
            f'<text x="{cx}" y="{ty - fs*.12:.1f}" font-size="{fs}" text-anchor="middle">{label}</text>'
            f'<text class="m" x="{cx}" y="{ty + fs*1.02:.1f}" font-size="{fs*.7:.1f}" text-anchor="middle">{dims}</text></g>')


def _lines(x, y, w, n, gap=10, last=.6, cls="tl"):
    return "".join(f'<path class="{cls}" d="M{x} {y + i*gap}h{w * (last if i == n-1 else 1):.0f}"/>' for i in range(n))


def _cast(x1, x2, y=264, skew=34, h=9):
    """Sombra proyectada en el suelo, hacia la derecha (luz desde arriba a la izquierda)."""
    return f'<path class="cs" d="M{x1} {y}H{x2}l{skew} {h}H{x1 + skew}z"/>'


def _drop(x, y, w, h, r, dx=9, dy=8):
    """Sombra arrojada de un objeto plano sobre la superficie."""
    return f'<rect class="cs" x="{x + dx}" y="{y + dy}" width="{w}" height="{h}" rx="{r}"/>'


def launch_mockups():
    """Soportes sintetizados, en alzado, lienzo 400 × 300. Tres estilos con el mismo dibujo:
    bloques de color (por defecto), Notion (?mk=notion) y línea (?mk=linea). Los .fd son detalles extra."""
    M = []
    M.append(("mk-billboard", "Valla publicitaria", "800 × 300 cm",
        _cast(100, 300, 262, 46, 12) +
        '<rect class="ln post" x="122" y="160" width="14" height="104" rx="3"/><rect class="ln post" x="264" y="160" width="14" height="104" rx="3"/>'
        '<rect class="fd dk" x="116" y="196" width="168" height="7" rx="2"/><path class="fd dkl" d="M129 203 202 248M271 203 198 248"/>'
        '<rect class="ln paper" x="40" y="36" width="320" height="128" rx="6"/><rect class="fd dk" x="40" y="150" width="320" height="14" rx="3"/>'
        '<rect class="fd dk" x="70" y="24" width="20" height="12" rx="2"/><rect class="fd dk" x="190" y="24" width="20" height="12" rx="2"/><rect class="fd dk" x="310" y="24" width="20" height="12" rx="2"/>'
        + _ph(50, 46, 300, 100, "800 × 300 cm")))
    M.append(("mk-phone", "Landing en el móvil", "390 × 844 px",
        _drop(126, 18, 148, 248, 18, 12, 8) +
        '<rect class="ln paper body" x="126" y="18" width="148" height="248" rx="18"/><rect class="fd scr" x="134" y="26" width="132" height="232" rx="12"/>'
        '<rect class="ink" x="184" y="32" width="32" height="8" rx="4"/>'
        '<path class="tl b" d="M144 56h30"/><rect class="fd dk" x="240" y="52" width="16" height="8" rx="2"/>'
        + _ph(142, 66, 116, 84, "390 × 844", "Tu imagen")
        + '<path class="tl b" d="M144 166h84"/>' + _lines(144, 180, 100, 2, 9, .6)
        + '<rect class="ac" x="144" y="202" width="62" height="18" rx="3"/><rect class="fd dk" x="212" y="202" width="44" height="18" rx="3"/>'
        '<rect class="fd dk" x="144" y="228" width="54" height="20" rx="3"/><rect class="fd dk" x="204" y="228" width="52" height="20" rx="3"/>'))
    M.append(("mk-flyer", "Flyer y folleto", "A5 · 148 × 210 mm",
        _drop(176, 34, 132, 186, 5) + '<rect class="ln paper soft back" x="176" y="34" width="132" height="186" rx="5"/>'
        '<rect class="fd dk" x="246" y="54" width="48" height="60" rx="2"/>' + _lines(250, 130, 44, 3, 9, .6, "tl fd")
        + _drop(92, 54, 148, 206, 5) + '<rect class="ln paper" x="92" y="54" width="148" height="206" rx="5"/>' + _ph(104, 66, 124, 104, "148 × 210 mm")
        + '<rect class="ac" x="106" y="180" width="22" height="4" rx="2"/><path class="tl b" d="M106 194h90"/>' + _lines(106, 208, 110, 2, 9, .6)
        + '<rect class="ac" x="106" y="228" width="46" height="16" rx="3"/>'
        + "".join(f'<rect class="fd dkq" x="{206 + (i % 4) * 5.5}" y="{222 + (i // 4) * 5.5}" width="4.5" height="4.5" rx=".6"/>' for i in (0, 1, 3, 4, 6, 9, 10, 12, 13, 15))))
    M.append(("mk-catalog", "Catálogo en papel", "A4 · 210 × 297 mm",
        _drop(54, 46, 292, 210, 6) + '<rect class="ln paper" x="54" y="46" width="292" height="210" rx="6"/><rect class="fd fold2" x="186" y="46" width="28" height="210"/><path class="ln soft" d="M200 54v194"/>'
        + _ph(66, 58, 122, 186, "210 × 297 mm")
        + '<rect class="ac" x="214" y="66" width="30" height="5" rx="2"/><path class="tl b" d="M214 86h104"/>' + _lines(214, 102, 116, 3, 9, .6)
        + _ph(214, 136, 118, 72, "", "Interior") + _lines(214, 222, 116, 2, 9, .5)
        + '<path class="fd tln" d="M74 248h8M318 248h8"/>'))
    M.append(("mk-screen", "Pantalla en la oficina de ventas", "Vídeo 1920 × 1080",
        _cast(140, 260, 254, 40, 10) +
        '<rect class="ln post" x="186" y="200" width="28" height="44" rx="3"/><rect class="ln post" x="140" y="240" width="120" height="14" rx="3"/>'
        '<rect class="ln paper bezel" x="50" y="22" width="300" height="182" rx="7"/>' + _ph(62, 34, 276, 156, "1920 × 1080 px")
        + '<rect class="fd wt" x="76" y="178" width="248" height="4" rx="2"/><rect class="fd acf" x="76" y="178" width="96" height="4" rx="2"/>'
        '<circle class="ac" cx="306" cy="58" r="11"/><path class="w-f" d="M302.5 52.5v11l9-5.5z"/><circle class="fd dk" cx="200" cy="196" r="2.5"/>'))
    M.append(("mk-hoarding", "Lona de obra", "1000 × 250 cm",
        _cast(40, 360, 262, 30, 10) +
        '<g class="bg-art"><rect class="ln bld" x="68" y="44" width="120" height="110" rx="3"/><path class="ln lo" d="M68 72h120M68 100h120M68 128h120M108 44v110M148 44v110"/>'
        + "".join(f'<rect class="fd win" x="{x}" y="{y}" width="24" height="16" rx="1.5"/>' for x in (76, 116, 156) for y in (50, 78, 106))
        + '<path class="ln crane" d="M292 152V28M240 36h120M292 28l-46 8M330 36v34"/><rect class="fd dk" x="236" y="32" width="20" height="12" rx="2"/><circle class="ln hook" cx="330" cy="74" r="4"/></g>'
        + "".join(f'<rect class="ln post" x="{x}" y="120" width="10" height="144" rx="3"/><rect class="fd dk" x="{x - 8}" y="254" width="26" height="10" rx="2"/>' for x in (44, 195, 346))
        + _ph(40, 136, 320, 80, "1000 × 250 cm")))
    M.append(("mk-social", "Redes sociales", "Post 1080 × 1350 · Story 1080 × 1920",
        _drop(66, 26, 150, 238, 10) + '<rect class="ln paper" x="66" y="26" width="150" height="238" rx="10"/><circle class="ac" cx="88" cy="46" r="8"/><path class="tl b" d="M102 46h56"/>'
        + _ph(78, 62, 126, 156, "1080 × 1350", "Tu post")
        + '<path class="lk" d="M86 232c-4-4-10-1-8 4 1 4 8 8 8 8s7-4 8-8c2-5-4-8-8-4z"/>' + _lines(108, 236, 66, 1, 0, .8)
        + '<rect class="fd dk" x="186" y="228" width="16" height="16" rx="2"/>'
        + _drop(230, 44, 110, 214, 12) + '<rect class="ln paper body" x="230" y="44" width="110" height="214" rx="12"/>' + _ph(238, 52, 94, 198, "1080 × 1920", "Tu story", r=6)
        + '<path class="acl t" d="M250 64h32"/><path class="wl" d="M288 64h32"/><rect class="fd wt" x="248" y="226" width="74" height="16" rx="3"/>'))
    M.append(("mk-brand", "Logo e identidad", "Marca de la promoción",
        _drop(70, 30, 260, 140, 7) + '<rect class="ln paper" x="70" y="30" width="260" height="140" rx="7"/>' + _ph(82, 42, 236, 116, "Logo", "Tu marca aquí")
        + _drop(70, 190, 182, 54, 6, 7, 6)
        + '<rect class="ac" x="70" y="190" width="54" height="54" rx="6"/><rect class="ink" x="134" y="190" width="54" height="54" rx="6"/>'
        '<rect class="ln paper" x="198" y="190" width="54" height="54" rx="6"/><text class="aa" x="264" y="236" font-size="46">Aa</text>'))
    return M


def launch_header():
    """Cabecera propia: logo a la web, secciones de esta página y botón de contacto (sin el menú general)."""
    h = header("", home="index.html")
    links = "".join(f'<a href="#{k}" data-nav="{k}"{" hidden" if k == "para-ti" else ""}>{e(x)}</a>' for k, x in LAUNCH_NAV)
    h = re.sub(r'<nav class="nav-desktop"[^>]*>.*?</nav>', f'<nav class="nav-desktop lz-nav" aria-label="Secciones">{links}</nav>', h, count=1, flags=re.S)
    h = re.sub(r'(<div class="mobile-menu"[^>]*>).*?(<div class="mm-prefs">)', lambda m: m.group(1) + links + m.group(2), h, count=1, flags=re.S)
    h = re.sub(r'(<a class="btn head-cta" href=")[^"]*(")', r'\1#contact\2', h, count=1)
    return h


def launch_footer():
    return f"""<footer class="site-footer lz-foot">
  <div class="wrap lz-foot-in">
    <a class="ft-logo" href="index.html" aria-label="{SITE_NAME}">{logo("")}</a>
    <a class="ulink mono" href="index.html">Ver el portfolio completo →</a>
    <a class="ulink mono" href="{pg('download-portfolio.html')}">Portfolio en PDF ↓</a>
    <a class="mono lz-top" href="#page">Volver arriba ↑</a>
  </div>
</footer>
<a class="sticky-cta" href="#contact" aria-label="Hablemos">Hablemos</a>
<script src="js/main.js" defer></script>
</body>
</html>
"""


def launch_page():
    P = lambda f: next(p for p in DATA if p["folder"] == f)
    def pic(f, n, sizes, alt="", cls="", eager=False):
        return (f'<img{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} src="{img(P(f), n)}"{rs(P(f), n, sizes)} alt="{e(alt)}"'
                f'{"" if eager else " loading=" + chr(34) + "lazy" + chr(34)}>')
    aud = "".join(f"""<article class="lz-aud" data-aud="{k}">
      <div class="aud-img">{pic(im[0], im[1], "(max-width:900px) 100vw, 33vw", n)}<span class="mono aud-tag">{e(n)}</span></div>
      <div class="aud-b">
        <span class="mono aud-ideal">{e(ideal)}</span>
        <h3>{e(h)}</h3>
        <p>{e(p)}</p>
        <ul>{"".join(f"<li>{e(x)}</li>" for x in xs)}</ul>
        <a class="aud-cta mono" href="#contact" data-aud-cta="{k}">Hablemos de tu caso <span aria-hidden="true">→</span></a>
      </div>
    </article>""" for k, n, h, p, xs, im, ideal in LAUNCH_AUD)
    series = "".join(f"""<article class="lz-ser rv" data-ser="{k}">
      <div class="ser-head"><span class="mono label">({e(t)})</span><a class="ulink mono" href="{pg('projects/' + f + '.html')}">{e(P(f)['title'])} <span aria-hidden="true">→</span></a></div>
      <p class="ser-p">{e(d)}</p>
      <div class="ser-g">{"".join(f'<figure class="ser-f{" big" if i == 0 else ""}">' + pic(f, n, "(max-width:900px) 100vw, " + ("66vw" if i == 0 else "33vw"), f"{P(f)['title']} — {t.lower()}") + "</figure>" for i, n in enumerate(ims))}</div>
    </article>""" for k, t, f, ims, d in LAUNCH_SERIES)
    mk = "".join(f"""<figure class="mk {c}"><div class="mk-art"><svg viewBox="0 0 400 300" role="img" aria-label="{e(t)}: espacio para tu proyecto">{svg}</svg></div>
      <figcaption><b>{e(t)}</b><span class="mono">{e(d)}</span></figcaption></figure>""" for c, t, d, svg in launch_mockups())
    phases = "".join(f"""<li class="ph-i">
      <span class="ph-num" aria-hidden="true">{n + 1:02d}</span>
      <span class="ph-node" aria-hidden="true"></span>
      <svg class="ph-ico" viewBox="0 0 48 48" aria-hidden="true">{ico}</svg>
      <b>{e(a)}</b>
      <p>{e(b)}</p>
      <span class="mono ph-r">Recibes</span>
      <ul class="ph-chips">{"".join(f"<li>{e(x)}</li>" for x in xs)}</ul>
    </li>""" for n, (a, b, xs, ico) in enumerate(LAUNCH_PHASES))
    clips = "".join(f'<video class="lzh-v{" on" if i == 1 else ""}" muted playsinline preload="{"auto" if i == 1 else "none"}" poster="assets/lanzamiento/hero-{i}.jpg" data-src="assets/lanzamiento/hero-{i}"></video>' for i in range(1, LAUNCH_CLIPS + 1))
    segs = "".join(f'<i class="lzh-s{" run" if i == 1 else ""}"></i>' for i in range(1, LAUNCH_CLIPS + 1))
    ct_pl = ("No hace falta que tengáis un proyecto ahora. Cuando arranque el siguiente, escribidme y os preparo una propuesta cerrada con calendario. "
             f'Mientras tanto, podéis <a class="ulink" href="{pg("download-portfolio.html")}">descargar el portfolio en PDF</a>.')
    copy_js = json.dumps({"hero": LAUNCH_HERO, "heroPl": LAUNCH_HERO_PL, "client": LAUNCH_CLIENT, "ct": ["Guardad este contacto", ct_pl]}, ensure_ascii=False)
    why = [("Un solo interlocutor", "Imágenes, diseño gráfico y web los hago yo. Nada se pierde entre proveedores."),
           ("Una imagen coherente", "El render, el catálogo, la valla y la web hablan el mismo idioma visual."),
           ("Plazos por fases", "Sabes desde el principio qué llega y cuándo."),
           ("Trabajo con tus planos", "Fiel al proyecto del arquitecto y a la memoria de calidades.")]
    form = quote_form().replace('<div class="q-grid">', '<div class="q-grid"><input type="hidden" name="origen" value="lanzamiento" data-origen>', 1)
    h0, p0 = LAUNCH_HERO[""]
    return (head("Vende antes de construir — archviz·dm",
                 "Infografías, vídeo, marca, catálogo y web para promociones, estudios de arquitectura y reformas.", og="assets/lanzamiento/hero-1.jpg")
            .replace('<meta charset="utf-8">', '<meta charset="utf-8">\n' + NOINDEX.replace("noindex", "noindex, nofollow"), 1)
            .replace("</head>", '<link rel="preload" as="image" href="assets/lanzamiento/hero-1.jpg">\n</head>', 1)
            + launch_header()) + f"""
<main id="main" class="lz">
  <section class="lzh on-img" aria-label="Presentación">
    <div class="lzh-media" data-clips>{clips}</div>
    <span class="hx-shade" aria-hidden="true"></span>
    <div class="lzh-cap">
      <span class="mono lzh-para" data-para hidden></span>
      <h1 class="lzh-h" data-h>{e(h0)}</h1>
      <p class="lzh-p" data-p>{e(p0)}</p>
      <div class="lzh-row">
        <a class="btn" href="#contact">Hablemos <span class="ar" aria-hidden="true">→</span></a>
        <a class="lzh-more mono" href="#trabajos">Ver trabajos <span aria-hidden="true">↓</span></a>
        <span class="lzh-segs" aria-hidden="true">{segs}</span>
      </div>
    </div>
  </section>

  <section id="para-ti" class="lz-client wrap" data-client hidden>
    <div class="cl-grid rv">
      <div class="cl-main">
        <span class="mono label">(Para vosotros)</span>
        <h2 class="display" data-cl-h>Hola</h2>
        <p class="cl-p" data-cl-p></p>
        <a class="btn" href="#contact" data-cl-cta>Contadme vuestro próximo proyecto <span class="ar" aria-hidden="true">→</span></a>
      </div>
      <ol class="cl-list" data-cl-list></ol>
    </div>
  </section>

  <section id="trabajos" class="lz-series wrap">
    <div class="sec-head rv"><div><span class="mono label">(Tres mercados)</span><h2 class="display">Lo que mejor vende cada proyecto</h2></div></div>
    <div data-series>{series}</div>
  </section>

  <section id="para-quien" class="lz-auds wrap">
    <div class="sec-head rv"><div><span class="mono label">(Para quién)</span><h2 class="display">¿Con quién trabajo?</h2></div>
      <p class="sec-sub">Tres puntos de partida distintos, un mismo objetivo: que tu proyecto se entienda y se venda antes de existir.</p></div>
    <div class="lz-aud-grid rv" data-auds>{aud}</div>
  </section>

  <section id="formatos" class="lz-mk wrap">
    <div class="sec-head rv"><div><span class="mono label">(El pack completo)</span><h2 class="display">Tu promoción, en todos los formatos</h2></div>
      <p class="sec-sub">Además de las imágenes, preparo todo lo que tu promoción necesita para salir a la venta: del folleto a la valla, de la pantalla de la oficina a tus redes.</p></div>
    <div class="mk-grid lineal rv">{mk}</div>
  </section>

  <section id="proceso" class="lz-phases wrap">
    <div class="sec-head rv"><div><span class="mono label">(Cómo se entrega)</span><h2 class="display">Del plano a la venta, por fases</h2></div>
      <p class="sec-sub">Sin sorpresas: desde el primer día sabes qué recibes en cada fase y cuándo.</p></div>
    <div class="ph-track rv">
      <span class="mono ph-end ph-start">Tus planos</span>
      <ol class="ph-list">{phases}</ol>
      <span class="mono ph-end ph-fin">Salida a la venta</span>
    </div>
  </section>

  <section class="lz-why wrap">
    <div class="sec-head rv"><div><span class="mono label">(Por qué)</span><h2 class="display">Menos proveedores, mejor resultado</h2></div></div>
    <div class="lz-why-g rv">{"".join(f'<div><b>{e(a)}</b><p>{e(b)}</p></div>' for a, b in why)}</div>
  </section>

  <section id="contact" class="contact lz-contact">
    <div class="wrap">
      <span class="mono label">(Para tu próximo proyecto)</span>
      <h2 class="display rv" data-ct-h>Guarda este contacto</h2>
      <div class="contact-grid rv"><p class="contact-lead" data-ct-p>No hace falta que tengas un proyecto ahora. Cuando arranque el siguiente, escríbeme y te preparo una propuesta cerrada con calendario. Mientras tanto, puedes <a class="ulink" href="{pg('download-portfolio.html')}">descargar el portfolio en PDF</a>.</p></div>
      {form}
    </div>
  </section>
</main>
<script>(function(){{
  var C={copy_js};
  var q=new URLSearchParams(location.search);
  var raw=(q.get("para")||"").trim().slice(0,60), tipo=(q.get("tipo")||"").toLowerCase();
  var nice=raw.replace(/[-_]+/g," ").replace(/\\s+/g," ").replace(/(^|\\s)\\S/g,function(m){{return m.toUpperCase()}});
  if(nice){{var l=document.querySelector("[data-para]");l.textContent="Para "+nice;l.hidden=false;document.title=nice+" · archviz·dm";}}
  if(nice){{
    var cl=document.querySelector("[data-client]"),cc=C.client[tipo]||C.client[""];
    cl.hidden=false;document.querySelector('[data-nav="para-ti"]').hidden=false;
    [].forEach.call(document.querySelectorAll('.mobile-menu [data-nav="para-ti"]'),function(a){{a.hidden=false;}});
    document.querySelector("[data-cl-h]").textContent="Hola, "+nice;
    document.querySelector("[data-cl-p]").textContent=cc[0];
    var ol=document.querySelector("[data-cl-list]");
    cc[1].forEach(function(x,i){{var li=document.createElement("li");var n=document.createElement("span");n.className="mono cl-n";n.textContent="0"+(i+1);li.appendChild(n);li.appendChild(document.createTextNode(x));ol.appendChild(li);}});
    document.querySelector("[data-cl-cta]").addEventListener("click",function(){{var m=document.querySelector('.quote textarea[name="message"]');if(m&&!m.value)m.value="Hola, te escribo de "+nice+". Nuestro próximo proyecto es ";}});
  }}
  [].forEach.call(document.querySelectorAll(".mobile-menu a[href^='#']"),function(a){{a.addEventListener("click",function(){{var mm=document.querySelector(".mobile-menu.open"),mb=document.querySelector(".menu-btn");if(mm&&mb)mb.click();}});}});
  if("IntersectionObserver" in window){{
    var navs=[].slice.call(document.querySelectorAll(".lz-nav a"));
    var spy=new IntersectionObserver(function(es){{es.forEach(function(en){{if(en.isIntersecting)navs.forEach(function(a){{a.classList.toggle("on",a.getAttribute("data-nav")===en.target.id);}});}});}},{{rootMargin:"-45% 0px -50% 0px"}});
    ["para-ti","trabajos","para-quien","formatos","proceso","contact"].forEach(function(id){{var el=document.getElementById(id);if(el)spy.observe(el);}});
  }}
  var H=nice?C.heroPl:C.hero,hk=H[tipo]?tipo:"";
  if(nice||C.hero[tipo]){{document.querySelector("[data-h]").textContent=H[hk][0];document.querySelector("[data-p]").textContent=H[hk][1];}}
  if(nice){{document.querySelector("[data-ct-h]").textContent=C.ct[0];document.querySelector("[data-ct-p]").innerHTML=C.ct[1];}}
  var g=document.querySelector("[data-auds]"),a=g&&g.querySelector('[data-aud="'+tipo+'"]');
  if(a){{a.classList.add("on");g.insertBefore(a,g.firstChild);}}
  if(tipo==="arquitecto"||tipo==="reforma"){{var s=document.querySelector("[data-series]");s.insertBefore(s.querySelector('[data-ser="interiores"]'),s.firstChild);}}
  var o=document.querySelector("[data-origen]");
  function origen(t){{if(o)o.value="lanzamiento"+(t?" · "+t:"")+(nice?" · "+nice:"");}}
  origen(tipo);
  [].forEach.call(document.querySelectorAll("[data-aud-cta]"),function(b){{b.addEventListener("click",function(){{origen(b.getAttribute("data-aud-cta"));}});}});

  // Hero: vídeos en bucle con fundido
  var box=document.querySelector("[data-clips]"); if(!box)return;
  var vs=[].slice.call(box.querySelectorAll("video")), segs=[].slice.call(document.querySelectorAll(".lzh-s"));
  var w=matchMedia("(max-width:900px)").matches?"960":"1600", still=matchMedia("(prefers-reduced-motion:reduce)").matches, cur=0, DUR=5200, t;
  function load(v){{if(!v.src)v.src=v.getAttribute("data-src")+"-"+w+".mp4";}}
  function show(i){{
    var v=vs[i]; load(v); load(vs[(i+1)%vs.length]);
    vs.forEach(function(x,k){{x.classList.toggle("on",k===i);}});
    segs.forEach(function(s,k){{s.classList.remove("run");s.classList.toggle("full",k<i);}});
    void (segs[i]&&segs[i].offsetWidth); if(segs[i])segs[i].classList.add("run");
    try{{v.currentTime=0;var pr=v.play();if(pr&&pr.catch)pr.catch(function(){{}});}}catch(e){{}}
    vs.forEach(function(x,k){{if(k!==i)setTimeout(function(){{if(!x.classList.contains("on"))x.pause();}},1200);}});
    cur=i; clearTimeout(t); t=setTimeout(function(){{show((cur+1)%vs.length);}},DUR);
  }}
  if(still){{segs.forEach(function(s){{s.style.display="none";}});return;}}
  document.addEventListener("visibilitychange",function(){{if(document.hidden){{clearTimeout(t);vs[cur].pause();}}else show(cur);}});
  show(tipo==="arquitecto"||tipo==="reforma"?1:0);
}})();</script>
""" + launch_footer()


def seo_files():
    if not SITE_URL:
        print("  ! SITE_URL is empty: canonical URLs, hreflang, social previews, structured data and sitemap.xml are skipped. Set it in build.py.")
        return
    set_lang("en")
    logical = ["index.html", "projects.html", "services.html", "about.html", "process.html", "contact.html", "3d-rendering-cost.html"] + [L["file"] for L in LANDINGS.values()] + [f"services/{x['slug']}.html" for x in SVCS] + [f"projects/{p['slug']}.html" for p in DATA]
    ent = []
    for pth in logical:
        alts = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{canon(pth, l)}"/>' for l in ("en", "es"))
        ent += [f"  <url><loc>{canon(pth, l)}</loc>{alts}</url>" for l in ("en", "es")]
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(ent) + "\n</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {abs_url('sitemap.xml')}\n", encoding="utf-8")


def main():
    import shutil
    for old in ("es", "projects", "services", "proyectos", "servicios", "en"):  # old layout (EN at root, ES in /es/) and stale pages
        shutil.rmtree(ROOT / old, ignore_errors=True)
    for old in ("projects.html", "services.html", "about.html", "process.html", "contact.html", "index.html") + tuple(ES_PAGES.values()):
        (ROOT / old).unlink(missing_ok=True)
    for lang in ("es", "en"):
        set_lang(lang)
        out = ROOT / "en" if lang == "en" else ROOT
        (ROOT / "print").mkdir(exist_ok=True)
        for d in ("projects", "services") if lang == "en" else ("proyectos", "servicios"):
            (out / d).mkdir(parents=True, exist_ok=True)
        files = {loc("index.html", lang): index_page(), loc("projects.html", lang): projects_page(), loc("process.html", lang): process_page(),
                 loc("about.html", lang): about_page(), loc("services.html", lang): services_page(), loc("contact.html", lang): contact_page(),
                 loc("thanks.html", lang): thanks_page(), loc("3d-rendering-cost.html", lang): cost_page(), loc("download-portfolio.html", lang): download_page()}
        for sv in SVCS:
            files[loc(f"services/{sv['slug']}.html", lang)] = service_page(sv)
        for p in DATA:
            files[loc(f"projects/{p['slug']}.html", lang)] = project_page(p)
        for k, L in LANDINGS.items():
            files[loc(L["file"], lang)] = landing_page(k)
        files[f"print/{lang}.html"] = print_page()
        if lang == "es":
            files["lanzamiento.html"] = launch_page()  # oculta: sin enlaces, sin sitemap, noindex
        for f, content in files.items():
            # section headings on one line: the <br> in "What<br>I do" becomes a space (they still wrap on small screens)
            content = re.sub(r'(<h[12][^>]*class="[^"]*display[^"]*"[^>]*>)(.*?)(</h[12]>)', lambda m: m.group(1) + m.group(2).replace("<br>", " ") + m.group(3), content, flags=re.S)
            (ROOT / f).write_text(content, encoding="utf-8")
        print(f"OK [{lang}]: {len(files)} pages")
    seo_files()
    if MISSING:
        print(f"  ! {len(MISSING)} strings without Spanish translation (data/ui.es.json):")
        for m in sorted(MISSING):
            print("    -", m[:110])


if __name__ == "__main__":
    main()
