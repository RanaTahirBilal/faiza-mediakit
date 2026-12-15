#!/usr/bin/env python3
"""Static site builder for thefaizaglam.com.

Reads content.json and assets/src/, writes every page as plain HTML.
Python 3 standard library plus Pillow (images only).
Usage:  python3 build.py
"""
import json, os, re, sys, html, glob
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)
C = json.load(open("content.json", encoding="utf-8"))
SITE = C["site"]
BASE = SITE["url"]
E = html.escape

def _av(p):
    try:
        import hashlib
        return "?v=" + hashlib.sha1(open(p.lstrip("/"), "rb").read()).hexdigest()[:8]
    except Exception:
        return ""
CSS_V = _av("/assets/css/site.css")
JS_V = _av("/assets/js/site.js")

# ---------------------------------------------------------------- images
IMG_NAMES = ["hero", "about", "beauty", "skincare", "ugc", "still", "texture", "cover",
             "travel-1", "travel-2", "travel-3", "travel-4", "travel-5",
             "travel-6", "travel-7", "travel-8", "travel-9", "reel-1", "reel-2", "reel-3", "street", "cafe",
             "r-DdFpJhTg9VN", "r-DeiTduVgQDT", "r-DglQ5b4ATRf", "r-DgtaNV7AHBf", "r-DftDVW_AfqJ", "r-DdKwc68gBQE", "r-Dc4uOFMgVHo", "r-DeA14jNAuB3", "r-Dc95sCKAfYO", "r-Dd5GaoLABEL", "r-DdsQjc1ADvA", "r-Dd2hvVjxkY7", "r-DboLi1-g6MB", "r-Dg6RpIkALHG", "r-DgytNMfgKDs", "r-DgYgBLRgOEG", "r-DfyOdulgVVI"]
IMGINFO = {}


def build_images():
    from PIL import Image, ImageOps
    os.makedirs("assets/img", exist_ok=True)
    for name in IMG_NAMES:
        src = None
        for ext in ("jpg", "jpeg", "png", "webp"):
            cand = f"assets/src/{name}.{ext}"
            if os.path.exists(cand):
                src = cand
                break
        if src:
            im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        else:  # flat placeholder block
            im = Image.new("RGB", (1200, 1600), "#F3EDE5")
        im.thumbnail((1600, 1600), Image.LANCZOS)
        w, h = im.size
        IMGINFO[name] = {"w": w, "h": h, "small": w > 800}
        im.save(f"assets/img/{name}.jpg", "JPEG", quality=80, optimize=True, progressive=True)
        im.save(f"assets/img/{name}.webp", "WEBP", quality=80, method=6)
        if w > 800 or h > 800:
            sm = im.copy()
            sm.thumbnail((800, 800), Image.LANCZOS)
            sm.save(f"assets/img/{name}-800.jpg", "JPEG", quality=80, optimize=True, progressive=True)
            sm.save(f"assets/img/{name}-800.webp", "WEBP", quality=80, method=6)
            IMGINFO[name]["sw"] = sm.size[0]
            IMGINFO[name]["small"] = True
        else:
            IMGINFO[name]["small"] = False
    # remove stale outputs
    keep = set()
    for n in IMG_NAMES:
        for suf in ("", "-800"):
            for ext in ("jpg", "webp"):
                keep.add(f"{n}{suf}.{ext}")
    for f in os.listdir("assets/img"):
        if f not in keep:
            os.remove(os.path.join("assets/img", f))


def alt(name):
    return C["images"][name]["alt"]


def pic(name, sizes="100vw", cls="", eager=False, alt_text=None):
    i = IMGINFO[name]
    a = E(alt_text if alt_text is not None else alt(name), quote=True)
    if i["small"]:
        ws = f"/assets/img/{name}-800.webp 800w, /assets/img/{name}.webp {i['w']}w"
        wj = f"/assets/img/{name}-800.jpg 800w, /assets/img/{name}.jpg {i['w']}w"
    else:
        ws = f"/assets/img/{name}.webp {i['w']}w"
        wj = f"/assets/img/{name}.jpg {i['w']}w"
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    c = f' class="{cls}"' if cls else ""
    return (f'<picture><source type="image/webp" srcset="{ws}" sizes="{sizes}">'
            f'<img{c} src="/assets/img/{name}.jpg" srcset="{wj}" sizes="{sizes}" '
            f'width="{i["w"]}" height="{i["h"]}" alt="{a}" {load} decoding="async"></picture>')


# ---------------------------------------------------------------- shared bits
def link_btn(d, kind="primary", extra=""):
    return f'<a class="btn btn-{kind}" href="{d["href"]}"{extra}>{E(d["label"])}</a>'


def text_link(d):
    return f'<a class="tlink" href="{d["href"]}">{E(d["label"])}<span aria-hidden="true"> &rarr;</span></a>'


def socials_list(cls="socials"):
    out = f'<ul class="{cls}">'
    for s in C["socials"]:
        out += f'<li><a href="{s["url"]}" rel="me noopener" target="_blank">{s["label"]}</a></li>'
    return out + "</ul>"


def eyebrow(t):
    return f'<p class="eyebrow">{E(t)}</p>'


def breadcrumb_html(trail):
    # trail: list of (label, href or None)
    items = []
    for i, (lab, href) in enumerate(trail):
        if href:
            items.append(f'<li><a href="{href}">{E(lab)}</a></li>')
        else:
            items.append(f'<li aria-current="page">{E(lab)}</li>')
    return '<nav class="crumbs" aria-label="Breadcrumb"><ol>' + "".join(items) + "</ol></nav>"


def breadcrumb_ld(trail, path):
    els = []
    for i, (lab, href) in enumerate(trail):
        url = BASE + (href if href else path)
        els.append({"@type": "ListItem", "position": i + 1, "name": lab, "item": url})
    return {"@type": "BreadcrumbList", "itemListElement": els}


def header(path):
    nav = ""
    for n in C["nav"]:
        cur = ' aria-current="page"' if n["href"] == path else ""
        nav += f'<li><a href="{n["href"]}"{cur}>{n["label"]}</a></li>'
    cta_cur = ' aria-current="page"' if path == "/work-with-me/" else ""
    mnav = ""
    for n in C["nav"] + [{"label": "Work With Me", "href": "/work-with-me/"}]:
        cur = ' aria-current="page"' if n["href"] == path else ""
        mnav += f'<li><a href="{n["href"]}"{cur}>{n["label"]}</a></li>'
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="site-header" id="top">
  <div class="wrap header-row">
    <a class="wordmark" href="/" aria-label="Faiza Nadeem, home">Faiza Nadeem</a>
    <nav class="primary-nav" aria-label="Primary"><ul>{nav}</ul></nav>
    <a class="btn btn-primary btn-sm header-cta" href="/work-with-me/"{cta_cur}>Work With Me</a>
    <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="mobile-menu" aria-label="Open menu"><span class="menu-label">Menu</span></button>
  </div>
  <div class="mobile-menu" id="mobile-menu" role="dialog" aria-modal="true" aria-label="Menu" hidden>
    <div class="mobile-inner">
      <nav aria-label="Mobile"><ul>{mnav}</ul></nav>
      {socials_list("socials mobile-socials")}
      <a class="mail" href="mailto:{SITE["email"]}">{SITE["email"]}</a>
    </div>
  </div>
</header>'''


def footer(path, ai=True):
    fnav = "".join(f'<li><a href="{n["href"]}">{n["label"]}</a></li>' for n in C["nav"])
    fnav += '<li><a href="/work-with-me/">Work With Me</a></li>'
    disc = f'<p class="ai-note">{E(SITE["aiDisclosure"])}</p>' if ai else ""
    return f'''<footer class="site-footer">
  <div class="wrap">
    <div class="foot-grid">
      <div class="foot-brand">
        <a class="wordmark wordmark-lg" href="/">Faiza Nadeem</a>
        <p class="foot-tag">{E(SITE["tagline"])}</p>
      </div>
      <nav aria-label="Footer"><h2 class="foot-h">Explore</h2><ul class="foot-list">{fnav}</ul></nav>
      <div><h2 class="foot-h">Follow</h2>{socials_list("foot-list")}</div>
      <div><h2 class="foot-h">Contact</h2><ul class="foot-list"><li><a class="mail" href="mailto:{SITE["email"]}">{SITE["email"]}</a></li><li><a href="/blog/">Blog</a></li></ul></div>
    </div>
    <div class="foot-base">
      <p>&copy; <span data-year>2026</span> Faiza Nadeem. All rights reserved.</p>
      <ul class="foot-legal"><li><a href="/privacy/">Privacy</a></li><li><a href="/terms/">Terms</a></li></ul>
    </div>
    {disc}
  </div>
</footer>'''


def modal_html():
    return '''<div class="modal" id="modal" role="dialog" aria-modal="true" aria-label="Media viewer" hidden>
  <button class="modal-close" type="button" aria-label="Close">Close</button>
  <button class="modal-nav modal-prev" type="button" aria-label="Previous item"><span aria-hidden="true">&larr;</span></button>
  <button class="modal-nav modal-next" type="button" aria-label="Next item"><span aria-hidden="true">&rarr;</span></button>
  <div class="modal-stage"><div class="modal-media"></div>
    <div class="modal-cap"><p class="modal-title"></p><p class="modal-meta"></p><a class="modal-link tlink" target="_blank" rel="noopener" hidden>Open on Instagram</a></div>
  </div>
</div>'''


def page(path, seo, body, ld=None, ai=True, modal=False, crumbs=None, robots=None, canonical=True):
    t = E(seo["title"], quote=True)
    d = E(seo["description"], quote=True)
    url = BASE + path
    og = BASE + SITE["ogImage"]
    ldj = ""
    if ld:
        ldj = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>"
    rb = f'<meta name="robots" content="{robots}">' if robots else ""
    canon = f'<link rel="canonical" href="{url}">' if canonical else ""
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
{rb}
{canon}
<meta name="theme-color" content="#FAF7F2">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Faiza Nadeem">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<meta name="twitter:image" content="{og}">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
<link rel="icon" type="image/png" sizes="16x16" href="/favicon-16.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="manifest" href="/manifest.json">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500;1,600&family=Manrope:wght@400;500;600&display=swap">
<link rel="stylesheet" href="/assets/css/site.css{CSS_V}">
<script>document.documentElement.className+=' js';</script>
{ldj}
</head>
<body>
{header(path)}
<main id="main">
{body}
</main>
{footer(path, ai)}
{modal_html() if modal else ""}
<script src="/assets/js/site.js{JS_V}" defer></script>
</body>
</html>
'''


def write(path, content):
    d = os.path.join(ROOT, path.strip("/"))
    if path.endswith(".html"):
        fp = os.path.join(ROOT, path.lstrip("/"))
    else:
        os.makedirs(d, exist_ok=True)
        fp = os.path.join(d, "index.html")
    open(fp, "w", encoding="utf-8").write(content)


# ---------------------------------------------------------------- components
def reel_card(r, cls=""):
    cover = r["cover"]
    meta = f'{r["views"]} views on Instagram' if r.get("views") else r.get("date", "Instagram Reel")
    return f'''<li class="work-item {cls}" data-tags="{" ".join(r["tags"])}">
  <button class="work-card reel-card" type="button" data-open data-kind="video" data-id="{r["id"]}"
    data-title="{E(r["title"], quote=True)}" data-meta="{E(r["category"] + " · " + r["format"] + " · " + meta, quote=True)}">
    <span class="work-frame frame-tall">{pic(cover, "(min-width: 900px) 30vw, 90vw", alt_text=r["title"] + ", cover image")}
      <span class="play" aria-hidden="true"><svg viewBox="0 0 24 24" width="22" height="22"><path d="M8 5.5v13l11-6.5z" fill="currentColor"/></svg></span></span>
    <span class="work-cap"><span class="work-title">{E(r["title"])}</span><span class="work-sub">{E(meta)}</span></span>
  </button>
</li>'''


def photo_card(p, cls=""):
    big = f'/assets/img/{p["image"]}.jpg'
    i = IMGINFO[p["image"]]
    return f'''<li class="work-item {cls}" data-tags="{" ".join(p["tags"])}">
  <button class="work-card photo-card" type="button" data-open data-kind="photo" data-src="{big}" data-w="{i["w"]}" data-h="{i["h"]}"
    data-alt="{E(alt(p["image"]), quote=True)}" data-title="{E(p["title"], quote=True)}" data-meta="{E(p["category"] + " · " + p["format"], quote=True)}">
    <span class="work-frame frame-tall">{pic(p["image"], "(min-width: 900px) 30vw, 90vw", alt_text=alt(p["image"]))}</span>
    <span class="work-cap"><span class="work-title">{E(p["title"])}</span><span class="work-sub">{E(p["category"])} · {E(p["format"])}</span></span>
  </button>
</li>'''


def stat_fig(s, big=False):
    return f'<div class="fig"><p class="fig-num">{E(s["value"])}</p><p class="fig-label">{E(s["label"])}</p></div>'


def audience_extras():
    a = C["stats"]["audience"]
    out = ""
    for k, lab in (("age", "Audience age"), ("location", "Audience location"), ("gender", "Audience gender")):
        if a.get(k):
            out += f'<div class="fig"><p class="fig-num fig-num-sm">{E(str(a[k]))}</p><p class="fig-label">{lab}</p></div>'
    return out


def brands_verified():
    return [b for b in C["brands"] if b.get("verified")]


def service_by_key(k):
    return next(s for s in C["services"] if s["key"] == k)


def person_ld():
    return {
        "@type": "Person", "@id": BASE + "/#person",
        "name": SITE["name"], "alternateName": SITE["alternateName"],
        "jobTitle": SITE["jobTitle"],
        "description": "Faiza Nadeem is a beauty, skincare and lifestyle content creator based on Long Island, New York.",
        "url": BASE + "/", "image": BASE + SITE["ogImage"],
        "email": SITE["email"],
        "address": {"@type": "PostalAddress", "addressLocality": "Long Island", "addressRegion": "NY", "addressCountry": "US"},
        "sameAs": [s["url"] for s in C["socials"]],
    }


# ---------------------------------------------------------------- pages
def page_home():
    h = C["home"]
    st = {s["key"]: s for s in C["stats"]["items"]}
    def _mq(hidden=False):
        aria = ' aria-hidden="true"' if hidden else ''
        return "".join(
            f'<li class="mq-item"{aria}><span class="mq-name">{E(x["name"])}</span>'
            f'<span class="mq-label">{E(x["label"])}</span></li>'
            for x in brands_verified())
    brands = _mq() + _mq(True)
    _pick = C["home"].get("homeReels")
    _rs = [next(r for r in C["reels"] if r["id"] == i) for i in _pick] if _pick else C["reels"]
    reels = "".join(reel_card(r, "stagger-" + str(i)) for i, r in enumerate(_rs))
    photos_by = {p["image"]: p for p in C["photos"]}
    photos = "".join(photo_card(photos_by[n], "stagger-" + str(i)) for i, n in enumerate(C["homePhotos"]))
    figs = "".join(stat_fig(st[k]) for k in C["stats"]["home"])
    svc = "".join(
        f'<li><a class="svc-row" href="/services/"><span class="svc-n">{i+1:02d}</span><span class="svc-name">{E(s["name"])}</span><span class="svc-arrow" aria-hidden="true">&rarr;</span></a></li>'
        for i, s in enumerate(C["services"]))
    _mos = C["home"].get("homeMosaic") or C["mosaic"]
    mos = "".join(f'<li class="hm{i+1} reveal">{pic(n, "(min-width: 900px) 24vw, 46vw")}</li>' for i, n in enumerate(_mos))
    body = f'''
<section class="hero hero-split">
  <div class="wrap hero-grid2">
    <div class="hero-col reveal">
      <p class="eyebrow">{E(h["eyebrow"])}</p>
      <h1 class="display-hero">{E(h["h1"])}</h1>
      <p class="lede hero-lede">{E(h["intro"])}</p>
      <div class="btn-row">{link_btn(h["ctaPrimary"], "primary")}{link_btn(h["ctaSecondary"], "ghost")}</div>
      <ul class="socials socials-inline"><li><a href="{C["socials"][0]["url"]}" rel="me noopener" target="_blank">Instagram</a></li><li><a href="{C["socials"][1]["url"]}" rel="me noopener" target="_blank">TikTok</a></li><li><a href="{C["socials"][2]["url"]}" rel="me noopener" target="_blank">YouTube</a></li></ul>
    </div>
    <div class="hero-shot reveal">{pic(h.get("heroImage", "hero"), "(min-width: 900px) 44vw, 92vw", eager=True)}</div>
  </div>
</section>

<section class="brands-strip" aria-labelledby="brands-h">
  <div class="wrap">
    <div class="strip-head"><h2 id="brands-h" class="eyebrow">{E(h["brandsLabel"])}</h2><p class="strip-note">{E(h["brandsIntro"])}</p></div>
  </div>
  <div class="marquee" tabindex="0" role="region" aria-label="Brands Faiza Nadeem has worked with">
    <ul class="mq-track">{brands}</ul>
  </div>
</section>

<section class="section" aria-labelledby="work-h" data-gallery>
  <div class="wrap">
    <div class="section-head reveal">
      <div><p class="eyebrow">{E(h["featuredLabel"])}</p><h2 id="work-h" class="display-lg">{E(h["featuredHeading"])}</h2></div>
      {text_link(h["featuredCta"])}
    </div>
    <ul class="work-grid work-grid-4 reveal">{reels}</ul>
  </div>
</section>

<section class="section section-cream meet" aria-labelledby="meet-h">
  <div class="wrap meet-grid">
    <div class="meet-photo reveal">{pic(C["home"].get("meetImage", "about"), "(min-width: 900px) 40vw, 92vw")}</div>
    <div class="meet-copy reveal">
      <p class="eyebrow">{E(h["meetLabel"])}</p>
      <h2 id="meet-h" class="display-lg">{E(h["meetHeading"])}</h2>
      <p class="lede">{E(h["meetText"])}</p>
      {text_link(h["meetCta"])}
    </div>
  </div>
</section>

<section class="section audience" aria-labelledby="aud-h">
  <div class="wrap audience-grid">
    <div class="audience-copy reveal">
      <p class="eyebrow">{E(h["audienceLabel"])}</p>
      <h2 id="aud-h" class="display-lg">{E(h["audienceHeading"])}</h2>
      <p class="period">{E(C["stats"]["period"])}</p>
      {text_link(h["audienceCta"])}
    </div>
    <div class="figs reveal">{figs}</div>
  </div>
</section>

<section class="section section-cream" aria-labelledby="svc-h">
  <div class="wrap svc-grid">
    <div class="reveal">
      <p class="eyebrow">{E(h["servicesLabel"])}</p>
      <h2 id="svc-h" class="display-lg">{E(h["servicesHeading"])}</h2>
      {text_link(h["servicesCta"])}
    </div>
    <ol class="svc-list reveal">{svc}</ol>
  </div>
</section>

<section class="section" aria-labelledby="life-h">
  <div class="wrap">
    <div class="section-head reveal">
      <div><p class="eyebrow">{E(h["lifestyleLabel"])}</p><h2 id="life-h" class="display-lg">{E(h["lifestyleHeading"])}</h2></div>
    </div>
    <ul class="homestrip">{mos}</ul>
  </div>
</section>

{contact_band(h["contactHeading"], h["contactText"], h["contactCtaPrimary"])}
'''
    ld = {"@context": "https://schema.org", "@graph": [
        person_ld(),
        {"@type": "WebSite", "@id": BASE + "/#website", "url": BASE + "/", "name": SITE["name"],
         "description": C["home"]["seo"]["description"], "inLanguage": "en-US",
         "publisher": {"@id": BASE + "/#person"}},
        {"@type": "ProfilePage", "@id": BASE + "/#profilepage", "url": BASE + "/", "name": C["home"]["seo"]["title"],
         "mainEntity": {"@id": BASE + "/#person"}, "isPartOf": {"@id": BASE + "/#website"}},
    ] + [
        {"@type": "VideoObject", "name": r["title"] + " by Faiza Nadeem",
         "description": f'Instagram Reel by Faiza Nadeem: {r["description"]} {r["views"]} views on Instagram.',
         "embedUrl": f'https://www.instagram.com/reel/{r["id"]}/embed/',
         "thumbnailUrl": BASE + SITE["ogImage"], "author": {"@id": BASE + "/#person"}}
        for r in C["reels"]]}
    write("/", page("/", h["seo"], body, ld=ld, modal=True))


def contact_band(heading, text, cta):
    return f'''<section class="contact-band" aria-labelledby="contact-h">
  <div class="wrap contact-grid">
    <h2 id="contact-h" class="display-lg reveal">{E(heading)}</h2>
    <div class="reveal">
      <p class="lede">{E(text)}</p>
      <div class="btn-row">{link_btn(cta, "light")}<a class="btn btn-ghost-light" href="mailto:{SITE["email"]}">Email Faiza</a></div>
    </div>
  </div>
</section>'''


def inner_head(label, h1, intro=None, crumb=None):
    i = f'<p class="lede page-intro">{E(intro)}</p>' if intro else ""
    return f'''<section class="page-head">
  <div class="wrap">
    {crumb or ""}
    <p class="eyebrow">{E(label)}</p>
    <h1 class="display-xl page-h1">{E(h1)}</h1>
    {i}
  </div>
</section>'''


def inner_ld(path, title, desc, trail, extra=None):
    g = [breadcrumb_ld(trail, path),
         {"@type": "WebPage", "@id": BASE + path + "#webpage", "url": BASE + path, "name": title,
          "description": desc, "isPartOf": {"@id": BASE + "/#website"}, "about": {"@id": BASE + "/#person"}}]
    if extra:
        g += extra
    return {"@context": "https://schema.org", "@graph": g}


def page_about():
    a = C["about"]
    path = "/about/"
    trail = [("Home", "/"), ("About", None)]
    paras = "".join(f"<p>{E(p)}</p>" for p in a["bio"])
    secs = "".join(f'''<div class="about-sec reveal"><h3 class="display-sm">{E(s["heading"])}</h3><p>{E(s["text"])}</p></div>''' for s in a["sections"])
    body = f'''
<section class="page-head about-head">
  <div class="wrap about-grid">
    <div class="about-copy">
      {breadcrumb_html(trail)}
      <p class="eyebrow">{E(a["label"])}</p>
      <h1 class="display-xl page-h1">{E(a["h1"])}</h1>
      <div class="prose lede-prose">{paras}</div>
      <div class="btn-row">{link_btn(a["ctaPrimary"], "primary")}{link_btn(a["ctaSecondary"], "ghost")}</div>
    </div>
    <div class="about-photo"><div class="photo-offset">{pic(C["about"].get("image", "about"), "(min-width: 900px) 48vw, 92vw", eager=True)}</div></div>
  </div>
</section>
<section class="section section-cream">
  <div class="wrap about-secs">{secs}</div>
</section>
{contact_band(C["home"]["contactHeading"], C["home"]["contactText"], C["home"]["contactCtaPrimary"])}
'''
    write(path, page(path, a["seo"], body, ld=inner_ld(path, a["seo"]["title"], a["seo"]["description"], trail)))


def page_portfolio():
    p = C["portfolio"]
    path = "/portfolio/"
    trail = [("Home", "/"), ("Portfolio", None)]
    filt = "".join(
        f'<button type="button" class="chip" data-filter="{f["key"]}" aria-pressed="{"true" if f["key"] == "all" else "false"}">{E(f["label"])}</button>'
        for f in p["filters"])
    g = p["groups"]
    blocks = ""
    for key, label in g.items():
        if key == "lifestyle":
            items = "".join(photo_card(x) for x in C["photos"] if x["group"] == "lifestyle")
        else:
            items = "".join(reel_card(r) for r in C["reels"] if r.get("group") == key)
        if not items:
            continue
        blocks += (f'<div class="pf-group" data-group="{key}"><h2 class="display-sm group-h">{E(label)}</h2>'
                   f'<ul class="work-grid work-grid-4">{items}</ul></div>')
    groups_html = blocks

    body = f'''
{inner_head(p["label"], p["h1"], p["intro"], breadcrumb_html(trail))}
<section class="section tight" data-gallery>
  <div class="wrap">
    <div class="filters" role="group" aria-label="Filter work">{filt}</div>
    <p class="sr-only" id="filter-status" role="status" aria-live="polite"></p>
    {groups_html}
  </div>
</section>
{contact_band(C["home"]["contactHeading"], C["home"]["contactText"], C["home"]["contactCtaPrimary"])}
'''
    write(path, page(path, p["seo"], body, ld=inner_ld(path, p["seo"]["title"], p["seo"]["description"], trail), modal=True))


def page_brands():
    b = C["brandsPage"]
    path = "/brands/"
    trail = [("Home", "/"), ("Brands", None)]
    rows = ""
    for i, x in enumerate(brands_verified()):
        det = f'<p class="brand-detail">{E(x["detail"])}</p>' if x.get("detail") else ""
        rows += f'''<li class="brand-entry reveal"><span class="svc-n">{i+1:02d}</span><p class="brand-big">{E(x["name"])}</p><div><p class="brand-rel">{E(x["label"])}</p>{det}</div></li>'''
    mos = "".join(f'<li class="m{i+1} reveal">{pic(n, "(min-width: 900px) 34vw, 46vw")}<span class="tag">Lifestyle</span></li>' for i, n in enumerate(C["mosaic"]))
    body = f'''
{inner_head(b["label"], b["h1"], b["intro"], breadcrumb_html(trail))}
<section class="section tight">
  <div class="wrap">
    <ul class="brand-list">{rows}</ul>
    <p class="brand-note">{E(b["note"])}</p>
  </div>
</section>
<section class="section section-cream">
  <div class="wrap">
    <div class="section-head reveal"><div><p class="eyebrow">{E(b["experiencesLabel"])}</p><h2 class="display-lg">{E(b["experiencesHeading"])}</h2></div><p class="head-text">{E(b["experiencesText"])}</p></div>
    <ul class="mosaic mosaic-tags">{mos}</ul>
  </div>
</section>
{contact_band(C["home"]["contactHeading"], C["home"]["contactText"], C["home"]["contactCtaPrimary"])}
'''
    write(path, page(path, b["seo"], body, ld=inner_ld(path, b["seo"]["title"], b["seo"]["description"], trail)))


def page_services():
    s = C["servicesPage"]
    path = "/services/"
    trail = [("Home", "/"), ("Services", None)]
    paths = ""
    for k in ("influencer", "ugc"):
        pp = C["servicePaths"][k]
        names = [x["name"] for x in C["services"] if x["path"] == k]
        lis = "".join(f"<li>{E(n)}</li>" for n in names)
        paths += f'''<div class="path reveal"><p class="eyebrow">{E(pp["subtitle"])}</p><h3 class="display-md">{E(pp["title"])}</h3><p>{E(pp["text"])}</p><ul class="path-list">{lis}</ul></div>'''
    rows = ""
    for i, x in enumerate(C["services"]):
        path_t = C["servicePaths"][x["path"]]["title"]
        dl = "".join(f"<li>{E(d)}</li>" for d in x["deliverables"])
        flip = " flip" if i % 2 else ""
        rows += f'''<article class="svc-feature{flip}" id="{x["key"]}">
  <div class="svc-img reveal">{pic(x["image"], "(min-width: 900px) 44vw, 92vw", alt_text=x["name"] + " service image")}</div>
  <div class="svc-text reveal">
    <p class="svc-n">{i+1:02d}</p>
    <p class="eyebrow">{E(path_t)}</p>
    <h3 class="display-md">{E(x["name"])}</h3>
    <p class="lede">{E(x["short"])}</p>
    <ul class="deliver">{dl}</ul>
    <div class="btn-row"><a class="btn btn-primary" href="/work-with-me/?service={x["key"]}">{E(s["enquire"])}</a><a class="text-link" href="/portfolio/#{x.get("exampleGroup","beauty")}">{E(s.get("exampleLabel","See examples"))}</a></div>
  </div>
</article>'''
    body = f'''
{inner_head(s["label"], s["h1"], s["intro"], breadcrumb_html(trail))}
<section class="section tight">
  <div class="wrap">
    <h2 class="sr-only">{E(s["pathsHeading"])}</h2>
    <div class="paths">{paths}</div>
  </div>
</section>
<section class="section tight">
  <div class="wrap svc-features"><h2 class="sr-only">{E(s["servicesHeading"])}</h2>{rows}</div>
</section>
{contact_band(C["home"]["contactHeading"], s["closing"], C["home"]["contactCtaPrimary"])}
'''
    write(path, page(path, s["seo"], body, ld=inner_ld(path, s["seo"]["title"], s["seo"]["description"], trail)))


def page_media_kit():
    m = C["mediaKit"]
    path = "/media-kit/"
    trail = [("Home", "/"), ("Media Kit", None)]
    figs = "".join(stat_fig(x) for x in C["stats"]["items"]) + audience_extras()
    _mk = m.get("reels")
    _rs = [next(r for r in C["reels"] if r["id"] == i) for i in _mk] if _mk else C["reels"]
    reels = "".join(reel_card(r) for r in _rs)
    _top = m.get("top") or []
    _max = max([t["value"] for t in _top], default=1)
    chart = "".join(
        f'<div class="chart-row"><span class="chart-name">{E(t["label"])}</span>'
        f'<span class="chart-bar"><span class="chart-fill" style="width:{round(t["value"]*100/_max,1)}%"></span></span>'
        f'<span class="chart-val">{E(t["display"])}</span></div>' for t in _top)
    chart_block = ("" if not _top else
        f'<div class="kit-chart"><h3 class="display-sm">{E(m.get("topHeading",""))}</h3>'
        f'<div class="chart" role="img" aria-label="Views for the three reels with confirmed figures">{chart}</div>'
        f'<p class="fine">{E(m.get("topNote",""))}</p></div>')
    svc = "".join(f'<li><a class="svc-row" href="/services/#{x["key"]}"><span class="svc-n">{i+1:02d}</span><span class="svc-name">{E(x["name"])}</span><span class="svc-arrow" aria-hidden="true">&rarr;</span></a></li>' for i, x in enumerate(C["services"]))
    paras = "".join(f"<p>{E(p)}</p>" for p in C["about"]["bio"])
    body = f'''
<section class="page-head about-head">
  <div class="wrap about-grid">
    <div class="about-copy">
      {breadcrumb_html(trail)}
      <p class="eyebrow">{E(m["label"])}</p>
      <h1 class="display-xl page-h1">{E(m["h1"])}</h1>
      <p class="lede page-intro">{E(m["intro"])}</p>
      <div class="btn-row"><a class="btn btn-primary" href="{SITE["mediaKitPdf"]}" download>{E(m["download"])}</a><a class="btn btn-ghost" href="/work-with-me/">Work With Me</a></div>
    </div>
    <div class="about-photo"><div class="photo-offset">{pic("travel-2", "(min-width: 900px) 48vw, 92vw", eager=True)}</div></div>
  </div>
</section>
<section class="section section-cream">
  <div class="wrap kit-grid">
    <h2 class="display-md">{E(m["aboutHeading"])}</h2>
    <div class="prose lede-prose">{paras}<p class="kit-meta">{E(SITE["location"])} · {E(SITE["handle"])}</p></div>
  </div>
</section>
<section class="section">
  <div class="wrap">
    <div class="kit-grid">
      <div><h2 class="display-md">{E(m["audienceHeading"])}</h2><p class="period">{E(C["stats"]["period"])}</p></div>
      <div><div class="figs figs-3">{figs}</div><p class="fine">{E(C["stats"]["periodNote"])}</p></div>
    </div>
  </div>
</section>
<section class="section section-cream" data-gallery>
  <div class="wrap">
    <h2 class="display-md group-h">{E(m["workHeading"])}</h2>
    <ul class="work-grid work-grid-3">{reels}</ul>
    {chart_block}
  </div>
</section>
<section class="section">
  <div class="wrap kit-grid">
    <h2 class="display-md">{E(m["servicesHeading"])}</h2>
    <ol class="svc-list">{svc}</ol>
  </div>
</section>
<section class="section section-cream">
  <div class="wrap kit-grid">
    <h2 class="display-md">{E(m["contactHeading"])}</h2>
    <div class="prose">
      <p><a class="mail big-mail" href="mailto:{SITE["email"]}">{SITE["email"]}</a></p>
      {socials_list("socials socials-inline")}
      <div class="btn-row"><a class="btn btn-primary" href="{SITE["mediaKitPdf"]}" download>{E(m["download"])}</a></div>
    </div>
  </div>
</section>
'''
    write(path, page(path, m["seo"], body, ld=inner_ld(path, m["seo"]["title"], m["seo"]["description"], trail), modal=True))


def page_work():
    w = C["workWithMe"]
    path = "/work-with-me/"
    trail = [("Home", "/"), ("Work With Me", None)]

    def opts(lst, ph=None):
        o = f'<option value="">{ph}</option>' if ph else ""
        return o + "".join(f'<option value="{E(x, quote=True)}">{E(x)}</option>' for x in lst)
    sm = json.dumps(w["serviceMap"])
    body = f'''
{inner_head(w["label"], w["h1"], w["intro"], breadcrumb_html(trail))}
<section class="section tight">
  <div class="wrap form-grid">
    <aside class="form-aside reveal">
      <p class="eyebrow">{E(w["emailPrompt"])}</p>
      <p><a class="mail big-mail" href="mailto:{SITE["email"]}">{SITE["email"]}</a></p>
      {socials_list("socials")}
      <p class="fine">Fields marked with an asterisk are required.</p>
    </aside>
    <div class="form-main">
      <form id="collab-form" class="form" novalidate data-endpoint="https://formsubmit.co/ajax/{SITE["email"]}" data-service-map='{E(sm, quote=True)}' data-subject="{E(SITE["formSubject"], quote=True)}" data-email="{SITE["email"]}">
        <div class="field"><label for="f-name">Full name *</label><input id="f-name" name="name" type="text" autocomplete="name" required><p class="err" id="e-name" hidden></p></div>
        <div class="field"><label for="f-brand">Brand or company *</label><input id="f-brand" name="brand" type="text" autocomplete="organization" required><p class="err" id="e-brand" hidden></p></div>
        <div class="field"><label for="f-email">Business email *</label><input id="f-email" name="email" type="email" autocomplete="email" required><p class="err" id="e-email" hidden></p></div>
        <div class="field"><label for="f-url">Website or Instagram URL</label><input id="f-url" name="website" type="text" autocomplete="url" inputmode="url"></div>
        <div class="field"><label for="f-type">Collaboration type *</label><select id="f-type" name="collaboration_type" required>{opts(w["collabTypes"], "Select one")}</select><p class="err" id="e-type" hidden></p></div>
        <div class="field"><label for="f-budget">Budget</label><select id="f-budget" name="budget">{opts(w["budgets"], "Select one")}</select></div>
        <div class="field"><label for="f-date">Campaign date</label><input id="f-date" name="campaign_date" type="date"></div>
        <div class="field"><label for="f-usage">Usage rights needed</label><select id="f-usage" name="usage_rights">{opts(w["usage"], "Select one")}</select></div>
        <div class="field field-wide"><label for="f-msg">Project description *</label><textarea id="f-msg" name="message" rows="6" required></textarea><p class="hint">Share links to briefs or references in the description.</p><p class="err" id="e-msg" hidden></p></div>
        <div class="hp" aria-hidden="true"><label for="f-honey">Leave this field empty</label><input id="f-honey" name="_honey" type="text" tabindex="-1" autocomplete="off"></div>
        <input type="hidden" name="_subject" value="{E(SITE["formSubject"], quote=True)}">
        <input type="hidden" name="_template" value="table">
        <input type="hidden" name="_captcha" value="false">
        <div class="field-wide form-actions"><button class="btn btn-primary" type="submit">Send Enquiry</button><p class="fine">Prefer email? <a class="mail" href="mailto:{SITE["email"]}">{SITE["email"]}</a></p></div>
        <div class="field-wide" id="form-status" role="status" aria-live="polite" tabindex="-1"></div>
      </form>
    </div>
  </div>
</section>
'''
    write(path, page(path, w["seo"], body, ld=inner_ld(path, w["seo"]["title"], w["seo"]["description"], trail), ai=False))


def page_legal(key, path, name):
    d = C[key]
    trail = [("Home", "/"), (name, None)]
    secs = "".join(f"<h2 class=\"display-sm\">{E(s['heading'])}</h2><p>{E(s['text'])}</p>" for s in d["sections"])
    body = f'''
<section class="page-head"><div class="wrap">{breadcrumb_html(trail)}<h1 class="display-xl page-h1">{E(d["h1"])}</h1><p class="fine">Last updated {E(d["updated"])}</p></div></section>
<section class="section tight"><div class="wrap"><div class="prose legal">{secs}</div></div></section>
'''
    write(path, page(path, d["seo"], body, ld=inner_ld(path, d["seo"]["title"], d["seo"]["description"], trail), ai=False))


def page_404():
    n = C["notFound"]
    body = f'''
<section class="page-head"><div class="wrap"><p class="eyebrow">404</p><h1 class="display-xl page-h1">{E(n["h1"])}</h1><p class="lede page-intro">{E(n["text"])}</p>
<div class="btn-row"><a class="btn btn-primary" href="/">Back to Home</a><a class="btn btn-ghost" href="/portfolio/">View Portfolio</a></div></div></section>
'''
    write("/404.html", page("/404.html", {"title": n["title"], "description": "The page you were looking for could not be found."}, body, ai=False, robots="noindex", canonical=False))


def sitemap():
    today = date.today().isoformat()
    urls = [("/", "1.0", "weekly"), ("/about/", "0.8", "monthly"), ("/portfolio/", "0.9", "weekly"),
            ("/brands/", "0.7", "monthly"), ("/services/", "0.9", "monthly"), ("/media-kit/", "0.8", "monthly"),
            ("/work-with-me/", "0.8", "monthly"), ("/privacy/", "0.3", "yearly"), ("/terms/", "0.3", "yearly")]
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">']
    for u, pr, cf in urls:
        out.append(f"  <url>\n    <loc>{BASE}{u}</loc>\n    <lastmod>{today}</lastmod>\n    <changefreq>{cf}</changefreq>\n    <priority>{pr}</priority>")
        if u == "/":
            out.append(f"    <image:image>\n      <image:loc>{BASE}{SITE['ogImage']}</image:loc>\n      <image:title>Faiza Nadeem, beauty and lifestyle creator, Long Island NY</image:title>\n    </image:image>")
            for r in C["reels"]:
                out.append(f"""    <video:video>
      <video:thumbnail_loc>{BASE}{SITE['ogImage']}</video:thumbnail_loc>
      <video:title>{E(r['title'])} by Faiza Nadeem @thefaizaglam</video:title>
      <video:description>Instagram Reel by Faiza Nadeem: {E(r['description'])} {r['views']} views on Instagram.</video:description>
      <video:content_loc>https://www.instagram.com/thefaizaglam/reel/{r['id']}/</video:content_loc>
      <video:player_loc>https://www.instagram.com/reel/{r['id']}/embed/</video:player_loc>
      <video:family_friendly>yes</video:family_friendly>
    </video:video>""")
        out.append("  </url>")
    blog = ["/blog/"] + sorted("/blog/" + d + "/" for d in os.listdir("blog") if os.path.isdir(os.path.join("blog", d)))
    for u in blog:
        out.append(f"  <url><loc>{BASE}{u}</loc><lastmod>{today}</lastmod><changefreq>{'weekly' if u == '/blog/' else 'monthly'}</changefreq><priority>{'0.9' if u == '/blog/' else '0.8'}</priority></url>")
    out.append("</urlset>\n")
    open("sitemap.xml", "w", encoding="utf-8").write("\n".join(out))


def lint():
    bad = []
    pat = re.compile("[–—‒―]")
    for root, dirs, files in os.walk("."):
        if root.startswith("./blog") or "/.git" in root:
            continue
        for f in files:
            if f.endswith((".html", ".json", ".css", ".js", ".xml", ".md")) and f != "manifest.json":
                fp = os.path.join(root, f)
                t = open(fp, encoding="utf-8").read()
                if pat.search(t):
                    bad.append(fp)
                if "tahirbilal16" in t:
                    bad.append(fp + " (forbidden email)")
                if re.search(r"[$€£]\s?\d", t):
                    bad.append(fp + " (price-like)")
    return bad


def main():
    build_images()
    page_home(); page_about(); page_portfolio(); page_brands(); page_services()
    page_media_kit(); page_work()
    page_legal("privacy", "/privacy/", "Privacy"); page_legal("terms", "/terms/", "Terms")
    page_404(); sitemap()
    bad = lint()
    if bad:
        print("LINT FAILURES:", *bad, sep="\n  ")
        sys.exit(1)
    print("Build OK. Lint clean (no em or en dashes, no prices, no forbidden email).")


if __name__ == "__main__":
    main()
