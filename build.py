#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generates the Enperfeitas static site into dist/."""
import os
import re
import json
import html
import urllib.parse

# Output folder. Set ENPERFEITAS_DIST to build somewhere else (for example a scratch folder, to compare first).
DIST = os.environ.get("ENPERFEITAS_DIST") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "dist")
os.makedirs(DIST, exist_ok=True)

# ---------------------------------------------------------------- STRUCTURED DATA
# Small blocks of JSON-LD that tell Google what the pages are (the business, the
# shop products with their prices, the membership options). They are written into
# the <head> of the home, shop and studio-membership pages by page(..., jsonld=...).
# Every price here must match the price people see on the page.
SITE_URL = "https://enperfeitas.com"
SELLER = {"@type": "Organization", "name": "Enperfeitas Studio", "url": SITE_URL + "/"}
BRAND = {"@type": "Brand", "name": "Enperfeitas"}

def _amount(text):
    """'2,100 SEK' -> 2100, 'From 75 kr' -> 75, '550 kr' -> 550"""
    m = re.search(r"\d[\d,]*(?:\.\d+)?", text)
    value = float(m.group(0).replace(",", ""))
    return int(value) if value == int(value) else value

HOME_JSONLD = {
    "@context": "https://schema.org",
    "@type": "LocalBusiness",
    "@id": SITE_URL + "/#business",
    "name": "Enperfeitas Studio",
    "url": SITE_URL + "/",
    "logo": SITE_URL + "/images/logo.webp",
    "image": SITE_URL + "/images/hero-home.webp",
    "description": "Handbound books, albums and boxes made by hand in Stockholm, plus bookbinding and marbling workshops, studio membership and a workshop space to rent.",
    "email": "info@enperfeitas.com",
    "address": {
        "@type": "PostalAddress",
        "streetAddress": "Gudmundrågatan 10",
        "addressLocality": "Vällingby",
        "addressRegion": "Stockholm",
        "addressCountry": "SE",
    },
    "knowsLanguage": ["sv", "en", "pt"],
    "sameAs": ["https://www.instagram.com/enperfeitas", "https://www.facebook.com/enperfeitas"],
}

# Seven items, grouped by what a visitor wants: something made for them
# (Made for You, the hub that leads to albums, boxes and notebooks), to learn
# (Workshops, The Studio), to buy (Shop), or to look around (Latest Work, About).
# The logo goes home. Free Tools lives in the footer and on the home page.
NAV = [
    ("collectibles.html", "Made for You"),
    ("workshops.html", "Workshops"),
    ("studio.html", "The Studio"),
    ("shop.html", "Shop"),
    ("latest-work.html", "Latest Work"),
    ("about.html", "About"),
    ("contact.html", "Contact"),
]

# Pages temporarily switched off the main menu without deleting them or
# breaking their web address. A hidden page keeps working normally for
# anyone who already has its link, finds it through Google, or reaches it
# from another page's own text/buttons -- it just disappears from the
# navigation bar at the top of every page (the same menu on every page,
# so hiding one page rebuilds and re-delivers the whole site, not just
# that page). Bring a page back by removing its line below and rebuilding
# -- nothing else needs to change.
#
# Example -- to hide The Studio page:
#   HIDDEN_FROM_NAV = ["studio.html"]
HIDDEN_FROM_NAV = [
    # "studio.html",
]

FOOTER_COLS = {
    "Studio": [
        ("studio.html", "The Studio"),
        ("workshops.html", "Workshops"),
        ("book-workshop-space.html", "Book Workshop Space"),
        ("studio-membership.html", "Studio Membership"),
    ],
    "Art Editions": [
        ("bespoke-binding.html", "Bespoke Binding"),
        ("bespoke-boxes.html", "Bespoke Boxes"),
        ("latest-work.html", "Latest Work"),
        ("collectibles.html", "Made for You"),
        ("shop.html", "Shop"),
    ],
    "Studio Info": [
        ("about.html", "About"),
        ("onboarding.html", "How a Commission Works"),
        ("newsletter.html", "Newsletter"),
        ("links.html", "All Links"),
        ("contact.html", "Contact"),
    ],
}

LEGAL_LINKS = [
    ("shipping-info.html", "Shipping Info"),
    ("refund-policy.html", "Refunds and Returns"),
    ("privacy-policy.html", "Privacy Policy"),
    ("cookie-policy.html", "Cookies"),
    ("terms-of-service.html", "Terms of Service"),
    ("accessibility.html", "Accessibility"),
    ("links.html", "All Links"),
]


IMAGE_MANIFEST = []  # (filename, label, page, source_url), for the README
IMAGE_MANIFEST.append((
    "logo.webp", "Enperfeitas script logo (header)", "Header (all pages)",
    "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/dd8323fb-820d-4abe-8184-e6039e0260ef/2022_Black__Enperfeitas+Logo+_+web.png?format=1500w",
))

def _short_label(label, limit=90):
    """Trim a long alt-text description down to something that fits inside a
    small placeholder box without being clipped mid-sentence by overflow:hidden.
    The full text is always kept as the <img alt> for accessibility/SEO."""
    if len(label) <= limit:
        return label
    truncated = label[:limit].rsplit(" ", 1)[0]
    return truncated.rstrip(",.;: ") + "…"


def img_block(label, filename, page="", small=False, source="", extra_class=""):
    IMAGE_MANIFEST.append((filename, label, page, source))
    cls = "img-wrap small" if small else "img-wrap"
    if extra_class:
        cls += f" {extra_class}"
    display_label = _short_label(label, 70 if small else 140)
    alt_html = html.escape(label, quote=True)
    span_html = html.escape(display_label, quote=False)
    # opacity:0 (not display:none) on the initial state: native loading="lazy"
    # decides when to fetch an image by its layout geometry, and a
    # display:none element has no box for it to measure -- the browser would
    # simply defer the fetch forever and the image would never appear.
    # opacity:0 keeps the image's box in the layout (so lazy-loading can see
    # it and fire onload/onerror normally) while staying invisible under the
    # label until it's ready.
    return (
        f'<div class="{cls}">'
        f'<img src="images/{filename}" alt="{alt_html}" style="opacity:0;" '
        f'loading="lazy" decoding="async" '
        f'onload="this.style.opacity=\'1\';this.nextElementSibling.style.display=\'none\';" '
        f'onerror="this.style.display=\'none\';">'
        f'<span class="ph-label">{span_html}</span>'
        f'</div>'
    )


def doodle_icon(label, filename, page="", source="", large=False):
    IMAGE_MANIFEST.append((filename, label, page, source))
    cls = "doodle-icon large" if large else "doodle-icon"
    return (
        f'<div class="{cls}">'
        f'<img src="images/{filename}" alt="{label}" style="opacity:0;" '
        f'loading="lazy" decoding="async" '
        f'onload="this.style.opacity=\'1\';this.nextElementSibling.style.display=\'none\';" '
        f'onerror="this.style.display=\'none\';">'
        f'<span class="ph-label">{label}</span>'
        f'</div>'
    )


def accordion(items, open_first=False):
    """items: list of (title, body_html) tuples. Native <details>/<summary>: 
    no JS, matches the live site's expandable Description/Pricing/Benefits rows."""
    parts = []
    for i, (title, body) in enumerate(items):
        open_attr = " open" if (open_first and i == 0) else ""
        parts.append(
            f'<details{open_attr}><summary>{title}</summary><div>{body}</div></details>'
        )
    return "".join(parts)


def testimonial_card(title, quote, name, filename, source=""):
    """filename=None matches a live-site review that has no photo of its own
    (confirmed on enperfeitas.com: this specific review's <img> has no src at
    all) -- so we skip the photo block entirely instead of showing an empty
    placeholder box the live site doesn't have."""
    if filename:
        IMAGE_MANIFEST.append((filename, f"Testimonial photo, {title}", "Home", source))
        photo_html = f"""
      <div class="testimonial-photo">
        <img src="images/{filename}" alt="{title}" style="opacity:0;"
             loading="lazy" decoding="async"
             onload="this.style.opacity='1';this.nextElementSibling.style.display='none';"
             onerror="this.style.display='none';">
        <span class="ph-label">{title}</span>
      </div>"""
    else:
        photo_html = ""
    return f"""
    <div class="testimonial">{photo_html}
      <span class="who">{title}</span>
      <p>&ldquo;{quote}&rdquo;</p>
      <cite>{name}</cite>
    </div>
    """


def page_intro(heading, subtext, subtext2=None):
    """A plain page opener (no photo): a centred black title, then the description
    left-aligned in a reading column. Used by Workshops, Bespoke Binding and Bespoke Boxes."""
    # with a second paragraph, the first is a short bold tagline; on its own it is a normal paragraph
    sub2_html = f'\n    <p>{subtext2}</p>' if subtext2 else ""
    lead_cls = ' class="intro-lead"' if subtext2 else ""
    return f"""
<section class="page-intro">
  <div class="wrap intro-col">
    <h1>{heading}</h1>
    <p{lead_cls}>{subtext}</p>{sub2_html}
  </div>
</section>
"""


def hero_cover(filename, heading, subtext, label, page="", source="", cta_label=None, cta_href=None, subtext2=None):
    """Full-bleed background-image banner with white text overlaid, matching
    the live site's page-header treatment (Home, Workshops, Bespoke Binding,
    Bespoke Boxes). Pass cta_label/cta_href to add an optional button (used
    on the homepage hero). Pass subtext2 for a second, regular-weight
    paragraph below the (bold) tagline in subtext, used where the live site
    has a short kicker line followed by a longer, plainly-weighted paragraph."""
    IMAGE_MANIFEST.append((filename, label, page, source))
    cta_html = ""
    if cta_label and cta_href:
        cta_html = f'<a class="btn hero-cta" href="{cta_href}">{cta_label}</a>'
    sub2_html = f'<p class="sub regular">{subtext2}</p>' if subtext2 else ""
    return f"""
<section class="hero-cover">
  <img class="hero-cover-img" src="images/{filename}" alt="{label}"
       onerror="this.style.display='none';this.closest('.hero-cover').classList.add('img-missing');">
  <div class="hero-cover-scrim"></div>
  <div class="wrap hero-cover-content">
    <h1>{heading}</h1>
    <p class="sub">{subtext}</p>
    {sub2_html}
    {cta_html}
  </div>
</section>
"""


def _mark_new_tab_links(html_text):
    """Tell screen-reader users when a link opens a new tab (WCAG 3.2.5 / G201):
    an aria-label gets ' (opens in a new tab)' added; other links get the same
    words as visually hidden text before </a>."""
    def fix(m):
        tag, inner = m.group(1), m.group(2)
        if "new tab" in (tag + inner).lower():
            return m.group(0)
        if "aria-label=" in tag:
            tag = re.sub(r'aria-label="([^"]*)"', lambda a: f'aria-label="{a.group(1)} (opens in a new tab)"', tag, count=1)
            return tag + inner + "</a>"
        return tag + inner + '<span class="sr-only"> (opens in a new tab)</span></a>'
    return re.sub(r'(<a\b[^>]*target="_blank"[^>]*>)(.*?)</a>', fix, html_text, flags=re.S)


WIDE_PAGES = {"index.html", "latest-work.html", "shop.html", "tools.html"}


def page(filename, title, description, body, active=None, robots=None, extra_css=None, extra_head="",
         body_class="", pre_header="", footer_html=None, extra_js="", jsonld=None):
    # body_class, pre_header, footer_html and extra_js are only used by the home page:
    # a class on <body>, a bar above the header, its own footer, and one extra script.
    nav_items = ""
    for href, label in NAV:
        if href in HIDDEN_FROM_NAV:
            continue
        cls = ' class="active"' if href == active else ""
        nav_items += f'<li><a href="{href}"{cls}>{label}</a></li>\n'

    legal = " &middot; ".join(f'<a href="{href}">{label}</a>' for href, label in LEGAL_LINKS)
    robots_tag = f'<meta name="robots" content="{robots}">\n' if robots else ""
    extra_css_tag = f'<link rel="stylesheet" href="css/{extra_css}">\n' if extra_css else ""
    # Dec 2026: only these pages use the wide (1440px) layout for photos and cards.
    # Every other page keeps the original 1140px width with 32px side spacing.
    if filename in WIDE_PAGES:
        body_class = (body_class + " page-wide").strip()
    body_attr = f' class="{body_class}"' if body_class else ""
    # structured data for Google: one or more JSON-LD blocks, written into the <head>
    jsonld_tag = ""
    if jsonld:
        for _block in (jsonld if isinstance(jsonld, list) else [jsonld]):
            jsonld_tag += '<script type="application/ld+json">' + chr(10) + json.dumps(_block, ensure_ascii=False, indent=2).replace('</', '<\\/') + chr(10) + '</script>' + chr(10)
    extra_js_tag = f'<script src="js/{extra_js}" defer></script>\n' if extra_js else ""
    # every page gets the four-group footer (HOME_FOOTER, defined below the page function)
    footer_block = footer_html if footer_html else HOME_FOOTER
    # One <main id="main"> per page, so the skip link and screen readers can jump
    # straight to the content. The bidding and join-round pages bring their own.
    main_body = body if "<main" in body else f'<main id="main">\n{body}\n</main>'

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
{robots_tag}<link rel="icon" href="favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="preload" href="fonts/Roboto-latin-variable.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="fonts/RobotoSlab-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="css/style.css">
{extra_css_tag}{extra_head}{jsonld_tag}</head>
<body{body_attr}>
<a class="skip-link" href="#main">Skip to content</a>
{pre_header}<header class="site">
  <div class="wrap nav-row">
    <div class="header-utility">
      <a href="mailto:info@enperfeitas.com" aria-label="Email">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="2.5" y="4.5" width="19" height="15" rx="2"/><path d="M3 6l9 7 9-7"/></svg>
      </a>
      <a href="https://www.instagram.com/enperfeitas" target="_blank" rel="noopener" aria-label="Instagram">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4.2"/><circle cx="17.3" cy="6.7" r="1.1" fill="currentColor" stroke="none"/></svg>
      </a>
      <a href="https://www.facebook.com/enperfeitas" target="_blank" rel="noopener" aria-label="Facebook">
        <svg viewBox="0 0 24 24" fill="currentColor"><path d="M14 8.5h2.5V5.2C16.1 5.1 15 5 13.7 5c-2.7 0-4.5 1.7-4.5 4.7v2.3H6.5v3.6h2.7V22h3.7v-6.4h2.7l.5-3.6h-3.2V10c0-1 .3-1.5 1.6-1.5z"/></svg>
      </a>
    </div>
    <a class="logo" href="index.html">
      <img src="images/logo.webp" alt="Enperfeitas" class="logo-img" style="display:none;"
           onload="this.style.display='block';this.nextElementSibling.style.display='none';"
           onerror="this.style.display='none';">
      <span class="logo-text">Enperfeitas</span>
    </a>
    <button class="nav-toggle" type="button" aria-label="Toggle navigation menu" aria-expanded="false">
      <span class="nav-toggle-bar"></span>
      <span class="nav-toggle-bar"></span>
      <span class="nav-toggle-bar"></span>
    </button>
    <nav class="primary"><ul>
      {nav_items}
    </ul></nav>
  </div>
</header>

{main_body}

{footer_block}
<script src="js/nav.js"></script>
{extra_js_tag}</body>
</html>
"""
    html = _mark_new_tab_links(html)
    with open(os.path.join(DIST, filename), "w", encoding="utf-8") as f:
        f.write(html)


# ---------------------------------------------------------------- HOME
# A full-screen photo hero with the header floating over it, one statement, four
# price tiles, a row of tools, recent work, a row of reviews you scroll sideways,
# and a newsletter card. The styles live in css/home.css and the behaviour (the
# header turning white when you scroll, the review arrows) in js/home.js.
# The thin bar above the header and the four-group footer are used on this page only.
HOME_TOPBAR = '''<div class="topbar"><ul><li>Handbound in Stockholm</li><li><a href="workshops.html">Workshops open for booking</a></li><li><a href="studio-membership.html">Studio membership from 450 SEK</a></li></ul></div>
'''
HOME_FOOTER = '''<footer class="hv-footer">
  <div class="wrap">
    <div class="hv-footer-grid">
      <div class="hv-brand">
        <p><strong>Enperfeitas</strong></p>
        <p>Enperfeitas Studio, Stockholm.<br>Making things that last.</p>
      </div>
      <div><h2>Learn</h2><ul>
        <li><a href="workshops.html">Workshops</a></li>
        <li><a href="studio-membership.html">Studio membership</a></li>
        <li><a href="studio.html">The Studio</a></li>
        <li><a href="tools.html">Free tools</a></li>
      </ul></div>
      <div><h2>Made for You</h2><ul>
        <li><a href="collectibles.html">Begin a commission</a></li>
        <li><a href="bespoke-binding.html">Bespoke Binding</a></li>
        <li><a href="bespoke-boxes.html">Bespoke Boxes</a></li>
        <li><a href="latest-work.html">Latest work</a></li>
      </ul></div>
      <div><h2>Shop</h2><ul>
        <li><a href="shop.html">Tools and tutorials</a></li>
        <li><a href="shipping-info.html">Shipping info</a></li>
        <li><a href="refund-policy.html">Refunds and returns</a></li>
      </ul></div>
      <div><h2>Studio</h2><ul>
        <li><a href="about.html">About</a></li>
        <li><a href="contact.html">Contact</a></li>
        <li><a href="newsletter.html">Newsletter</a></li>
        <li><a href="https://www.instagram.com/enperfeitas" target="_blank" rel="noopener">Instagram</a></li>
      </ul></div>
    </div>
    <div class="hv-footer-bottom">
      <div>&copy; 2026 Enperfeitas Studio</div>
      <div><a href="privacy-policy.html">Privacy Policy</a> &middot; <a href="cookie-policy.html">Cookies</a> &middot; <a href="terms-of-service.html">Terms of Service</a> &middot; <a href="accessibility.html">Accessibility</a> &middot; <a href="links.html">All Links</a></div>
    </div>
    <p class="footer-company">Enperfeitas Studio &middot; Gudmundr&aring;gatan 10, 162 43 V&auml;llingby, Sweden &middot; VAT no. SE920423738301 &middot; <a href="mailto:info@enperfeitas.com">info@enperfeitas.com</a></p>
  </div>
</footer>'''
body = r'''<section class="hv-hero" id="top">
  <img class="hv-hero-img" src="images/hero-home.webp" srcset="images/hero-home-1200.webp 1200w, images/hero-home.webp 2400w" sizes="100vw" width="2400" height="1600" alt="Hands holding a handbound book with a green cloth spine, surrounded by notebooks in cork, marbled paper and green cloth" fetchpriority="high">
  <div class="hv-hero-scrim"></div>
  <div class="hv-hero-text">
    <h1><span>Some things</span> <span>deserve <i class="mb"></i>to last</span></h1>
  </div>
</section>

<section class="hv-intro" id="intro">
  <div class="wrap">
    <div class="hv-intro-inner">
      <p class="hv-label">Enperfeitas Studio, Stockholm</p>
      <p class="hv-statement">I make books, albums and boxes by hand in Stockholm, and I teach you to make your own. Come to a <a href="workshops.html">workshop</a>, join the <a href="studio.html">studio</a>, or <a href="collectibles.html">have something made</a> that will still matter in thirty years.</p>
    </div>
  </div>
</section>
<section class="hv-section" id="start">
  <div class="wrap wide">
    <div class="hv-head">
      <div>
        <h2>Where would you like to start?</h2>
        <p>Learn the craft, join the studio, equip your own bench, or have something made for you.</p>
      </div>
    </div>
    <div class="hv-tiles">
      <article class="hv-tile">
        <div class="hv-tile-img"><img src="images/workshop-single-section.webp" alt="Hands folding paper for a concertina and single-section book" loading="lazy"></div>
        <div class="hv-tile-body">
          <p class="hv-label">Learn</p>
          <h3>Workshops</h3>
          <p class="hv-tag">Bookbinding and marbling, hands on, in the studio in V&auml;llingby.</p>
          <p class="hv-from"><span>See dates and prices</span></p>
          <a class="btn" href="workshops.html">See the workshops</a>
        </div>
      </article>
      <article class="hv-tile">
        <div class="hv-tile-img"><img src="images/workshops-hero.webp" alt="The studio: work tables, a plan chest and the Enperfeitas sign" loading="lazy" style="object-position:50% 70%;"></div>
        <div class="hv-tile-body">
          <p class="hv-label">Make</p>
          <h3>Studio membership</h3>
          <p class="hv-tag">Your creative sanctuary in Stockholm.</p>
          <p class="hv-from">From 450 SEK</p>
          <a class="btn" href="studio-membership.html">See membership options</a>
        </div>
      </article>
      <article class="hv-tile">
        <div class="hv-tile-img"><img src="images/shop-spacers.webp" alt="Hands holding acrylic bookbinding spacers over a cutting mat" loading="lazy" style="object-position:50% 40%;"></div>
        <div class="hv-tile-body">
          <p class="hv-label">Shop</p>
          <h3>Tools and tutorials</h3>
          <p class="hv-tag">Tools made for the bench, and step-by-step guides.</p>
          <p class="hv-from">From 75 kr</p>
          <a class="btn" href="shop.html">Shop now</a>
        </div>
      </article>
      <article class="hv-tile">
        <div class="hv-tile-img"><img src="images/home-books-portfolio.webp" alt="A row of orange and patterned notebooks on a shelf" loading="lazy"></div>
        <div class="hv-tile-body">
          <p class="hv-label">Commission</p>
          <h3>Made for you</h3>
          <p class="hv-tag">Crafted to last generations. A guest book, a family history, a portfolio.</p>
          <p class="hv-from">Starting from 1,600 kr <span>&middot; quoted for each project</span></p>
          <a class="btn" href="collectibles.html" aria-label="See what I can make for you">See what I can make</a>
        </div>
      </article>
    </div>
  </div>
</section>


<section class="hv-section">
  <div class="wrap wide">
    <div class="hv-head">
      <h2>Start with the tools</h2>
      <a class="btn secondary" href="shop.html">See the whole shop</a>
    </div>
    <div class="hv-products">
      <article class="hv-card">
        <div class="hv-card-img"><img src="images/shop-punching-cradle.webp" alt="Punching cradle" loading="lazy"></div>
        <div class="hv-card-body">
          <h3>Punching Cradle</h3>
          <p class="hv-tag">Aligned holes, every time.</p>
          <ul class="hv-specs">
            <li><svg viewBox="0 0 24 24"><path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/></svg>Durable, high-quality MDF</li>
            <li><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/></svg>Even holes across your signatures</li>
          </ul>
          <a class="btn" href="shop.html">View <span>&middot;</span> 550 kr</a>
        </div>
      </article>
      <article class="hv-card">
        <div class="hv-card-img"><img src="images/shop-spacers.webp" alt="Acrylic bookbinding spacers" loading="lazy" style="object-position:50% 40%;"></div>
        <div class="hv-card-body">
          <h3>Bookbinding Spacers</h3>
          <p class="hv-tag">Even cover edges.</p>
          <ul class="hv-specs">
            <li><svg viewBox="0 0 24 24"><path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/></svg>Acrylic, 25 cm long</li>
            <li><svg viewBox="0 0 24 24"><path d="M4 12h16"/><path d="M7 9l-3 3 3 3"/><path d="M17 9l3 3-3 3"/></svg>7 to 25 mm, an L-shape, or a set of 6</li>
          </ul>
          <a class="btn" href="shop.html">View <span>&middot;</span> from 75 kr</a>
        </div>
      </article>
      <article class="hv-card">
        <div class="hv-card-img"><img src="images/shop-corner-jig.webp" alt="Corner cutting jig" loading="lazy"></div>
        <div class="hv-card-body">
          <h3>Corner Cutting Jig</h3>
          <p class="hv-tag">Clean mitred corners.</p>
          <ul class="hv-specs">
            <li><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/></svg>Precise 45&deg; cuts on cover turn-ins</li>
            <li><svg viewBox="0 0 24 24"><path d="M4 12h16"/><path d="M7 9l-3 3 3 3"/><path d="M17 9l3 3-3 3"/></svg>2, 2.5 or 3 mm, or all three</li>
          </ul>
          <a class="btn" href="shop.html">View <span>&middot;</span> from 90 kr</a>
        </div>
      </article>
      <article class="hv-card">
        <div class="hv-card-img"><img src="images/shop-tutorial-bookcloth.webp" alt="Bookcloth tutorial" loading="lazy"></div>
        <div class="hv-card-body">
          <h3>Bookcloth Tutorial</h3>
          <p class="hv-tag">Make your own bookcloth.</p>
          <ul class="hv-specs">
            <li><svg viewBox="0 0 24 24"><path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/></svg>PDF guide, instant download</li>
            <li><svg viewBox="0 0 24 24"><path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/></svg>Clear, illustrated steps</li>
          </ul>
          <a class="btn" href="shop.html">View <span>&middot;</span> 90 kr</a>
        </div>
      </article>
    </div>
  </div>
</section>

<section class="recent-work">
  <div class="wrap wide">
    <div class="hv-head">
      <h2>Recently on the bench</h2>
      <a class="btn secondary" href="latest-work.html">See all latest work</a>
    </div>
    <div class="recent-grid">
<a class="recent-tile" href="latest-work.html" aria-label="Marbled notebooks in yellow and red, see more on Latest Work"><div class="img-wrap"><img src="images/work-81-marbled-notebooks-yellow-red.webp" alt="Marbled notebooks in yellow and red" style="opacity:0;" loading="lazy" decoding="async" onload="this.style.opacity='1';this.nextElementSibling.style.display='none';" onerror="this.style.display='none';"><span class="ph-label">Marbled notebooks in yellow and red</span></div></a>
<a class="recent-tile" href="latest-work.html" aria-label="Thick book with a decorative cover, see more on Latest Work"><div class="img-wrap"><img src="images/work-54-thick-book-decorative-cover.webp" alt="Thick book with a decorative cover" style="opacity:0;" loading="lazy" decoding="async" onload="this.style.opacity='1';this.nextElementSibling.style.display='none';" onerror="this.style.display='none';"><span class="ph-label">Thick book with a decorative cover</span></div></a>
<a class="recent-tile" href="latest-work.html" aria-label="Red gift box with a matching book, see more on Latest Work"><div class="img-wrap"><img src="images/work-55-red-gift-box-matching.webp" alt="Red gift box with a matching book" style="opacity:0;" loading="lazy" decoding="async" onload="this.style.opacity='1';this.nextElementSibling.style.display='none';" onerror="this.style.display='none';"><span class="ph-label">Red gift box with a matching book</span></div></a>
<a class="recent-tile" href="latest-work.html" aria-label="Open book with marbled paper, see more on Latest Work"><div class="img-wrap"><img src="images/work-17-open-book-marbled-paper.webp" alt="Open book with marbled paper" style="opacity:0;" loading="lazy" decoding="async" onload="this.style.opacity='1';this.nextElementSibling.style.display='none';" onerror="this.style.display='none';"><span class="ph-label">Open book with marbled paper</span></div></a>
    </div>
  </div>
</section>

<section class="hv-section">
  <div class="wrap wide">
    <div class="hv-head">
      <h2>What people say after holding it in their hands</h2>
      <div class="hv-arrows" aria-hidden="false">
        <button type="button" class="hv-arrow" id="rev-prev" aria-label="Previous reviews" disabled><svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7"/></svg></button>
        <button type="button" class="hv-arrow" id="rev-next" aria-label="Next reviews"><svg viewBox="0 0 24 24"><path d="M9 5l7 7-7 7"/></svg></button>
      </div>
    </div>
    <div class="hv-reviews" id="reviews" role="region" aria-label="Customer reviews, scroll sideways for more" tabindex="0">
<div class="testimonial">
      <div class="testimonial-photo">
        <img src="images/review-marbling.webp" alt="Marbling Workshop" style="opacity:0;"
             loading="lazy" decoding="async"
             onload="this.style.opacity='1';this.nextElementSibling.style.display='none';"
             onerror="this.style.display='none';">
        <span class="ph-label">Marbling Workshop</span>
      </div>
      <span class="who">Marbling Workshop</span>
      <p>&ldquo;We absolutely loved our experience with Marble &amp; Sip and created so many beautiful marbled sheets. Absolutely recommend as a couple's event, a ladies' night, or for a special occasion.&rdquo;</p>
      <cite>Jonathan Ferland</cite>
    </div>
<div class="testimonial">
      <div class="testimonial-photo">
        <img src="images/review-notebooks.webp" alt="Marbled Notebooks: Swirls" style="opacity:0;"
             loading="lazy" decoding="async"
             onload="this.style.opacity='1';this.nextElementSibling.style.display='none';"
             onerror="this.style.display='none';">
        <span class="ph-label">Marbled Notebooks: Swirls</span>
      </div>
      <span class="who">Marbled Notebooks: Swirls</span>
      <p>&ldquo;Very high quality work! Price was very fair, and I love the hand made look and feel of the product. Delivery was fast and excellent. It recently made the perfect gift to a loved one.&rdquo;</p>
      <cite>Gustav Sj&ouml;</cite>
    </div>
<div class="testimonial">
      <div class="testimonial-photo">
        <img src="images/review-exposed-spine.webp" alt="Bookbinding Workshop: Exposed Spine" style="opacity:0;"
             loading="lazy" decoding="async"
             onload="this.style.opacity='1';this.nextElementSibling.style.display='none';"
             onerror="this.style.display='none';">
        <span class="ph-label">Bookbinding Workshop: Exposed Spine</span>
      </div>
      <span class="who">Bookbinding Workshop: Exposed Spine</span>
      <p>&ldquo;I had a lot of fun making my first book ever, warmly encouraged and mentored by Suzete! I will come back!!!&rdquo;</p>
      <cite>Anna Pehrsson</cite>
    </div>
<div class="testimonial">
      <div class="testimonial-photo">
        <img src="images/review-curved-spine.webp" alt="Bookbinding Workshop: Curved Spine" style="opacity:0;"
             loading="lazy" decoding="async"
             onload="this.style.opacity='1';this.nextElementSibling.style.display='none';"
             onerror="this.style.display='none';">
        <span class="ph-label">Bookbinding Workshop: Curved Spine</span>
      </div>
      <span class="who">Bookbinding Workshop: Curved Spine</span>
      <p>&ldquo;Otroligt mysigt hantverk med trevligt s&auml;llskap och en pedagogisk kursledare. Bra uppl&auml;gg och niv&aring;. Tiden bara rann iv&auml;g, och r&auml;ckte n&auml;stan inte till! Men vi gick alla d&auml;rifr&aring;n med riktigt fina b&ouml;cker.&rdquo;</p>
      <cite>Tobias Jensen</cite>
    </div>
<div class="testimonial">
      <div class="testimonial-photo">
        <img src="images/review-tools.webp" alt="Bookbinding Tools" style="opacity:0;"
             loading="lazy" decoding="async"
             onload="this.style.opacity='1';this.nextElementSibling.style.display='none';"
             onerror="this.style.display='none';">
        <span class="ph-label">Bookbinding Tools</span>
      </div>
      <span class="who">Bookbinding Tools</span>
      <p>&ldquo;A lovely complete set of tools with great quality, just what you need to start your new bookbinding. Have fun, I did, I can't stop.&rdquo;</p>
      <cite>Malin Chapo</cite>
    </div>
<div class="testimonial">
      <div class="testimonial-photo">
        <img src="images/review-punching-cradle.webp" alt="Punching Cradle" style="opacity:0;"
             loading="lazy" decoding="async"
             onload="this.style.opacity='1';this.nextElementSibling.style.display='none';"
             onerror="this.style.display='none';">
        <span class="ph-label">Punching Cradle</span>
      </div>
      <span class="who">Punching Cradle</span>
      <p>&ldquo;Det ska bli sp&auml;nnande att anv&auml;nda &rdquo;vaggan&rdquo;.&rdquo;</p>
      <cite>Inger Larsson</cite>
    </div>
<div class="testimonial">
      <div class="testimonial-photo">
        <img src="images/review-cradle-tutorial.webp" alt="Punching Cradle Tutorial (DIY)" style="opacity:0;"
             loading="lazy" decoding="async"
             onload="this.style.opacity='1';this.nextElementSibling.style.display='none';"
             onerror="this.style.display='none';">
        <span class="ph-label">Punching Cradle Tutorial (DIY)</span>
      </div>
      <span class="who">Punching Cradle Tutorial (DIY)</span>
      <p>&ldquo;S&aring; pedagogisk f&ouml;rklaring f&ouml;r att bygga en punching cradle &#10084;&#65039;&rdquo;</p>
      <cite>Ankie Glas</cite>
    </div>
    </div>
  </div>
</section>

<section class="hv-section" style="padding-top:8px;">
  <div class="wrap wide">
    <div class="hv-news">
      <div class="hv-news-card tint">
        <h3>Follow the work</h3>
        <p>Studio news, slow process, and the occasional surprise, straight to your inbox.</p>
        <a class="btn" href="newsletter.html">Sign up for the newsletter</a>
      </div>
      <div class="hv-news-card line">
        <h3>Free tools for bookbinders</h3>
        <p>A booklet imposition tool and a box maker, built for my own bench and free for yours.</p>
        <a class="btn secondary" href="tools.html">Explore the free tools</a>
      </div>
    </div>
  </div>
</section>
'''
page("index.html", "Enperfeitas | Handbound Books, Bookbinding Workshops & Studio in Stockholm",
     "Handmade books, bespoke albums, and bookbinding workshops in Stockholm. Made to last. Made by hand.",
     body, active="index.html", extra_css="home.css", body_class="hv-home",
     pre_header=HOME_TOPBAR,extra_js="home.js", jsonld=HOME_JSONLD,
     extra_head='<link rel="preload" as="image" href="images/hero-home-1200.webp" imagesrcset="images/hero-home-1200.webp 1200w, images/hero-home.webp 2400w" imagesizes="100vw" fetchpriority="high">\n')
# ---------------------------------------------------------------- ABOUT
body = f"""
<section class="page-header wrap">
  <h1>Meet the artisan behind Enperfeitas:</h1>
</section>

<section>
  <div class="wrap grid-2">
    <div>
      <p class="kicker">Crafting with Passion and Precision</p>
      <p>As an <strong>architect</strong> and <strong>illustrator</strong>, Suzete blends creativity and meticulous craftsmanship to design handmade books, boxes, and portfolios that are truly <strong>one-of-a-kind</strong>. Each piece is crafted using the finest sustainable materials and traditional bookbinding techniques, ensuring durability, functionality, and timeless beauty.</p>
      <p>Based in <strong>Stockholm, Sweden</strong>, Enperfeitas Studio is dedicated to creating <strong>bespoke journals</strong>, <strong>wedding albums</strong>, <strong>guest books</strong>, and <strong>portfolio cases</strong> tailored to your vision. Now accepting commissions for personalized, handcrafted creations that stand out and tell your story.</p>
    </div>
    <div>
      {img_block("A woman with short hair and glasses sitting in an office, smiling, with a chocolate Labrador Retriever next to her. The office has white shelves with storage boxes and various supplies.", "about-suzete.webp", "About", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/eb080efe-43a5-41c8-a49e-3034fb99113c/IMG_8774-3.jpg?format=1500w")}
    </div>
  </div>
</section>

<section>
  <div class="wrap" style="max-width:720px;">
    <blockquote>
      <p>&ldquo;Bookbinding is more than just a craft to me. It's a way to connect people and ideas, preserve stories and create lasting memories.</p>
      <p>Whether you want to share a personal journey, design a bespoke bookbinding piece, or showcase a professional portfolio, my handmade bookbinding services in Stockholm can bring your vision to life!&rdquo;</p>
    </blockquote>
    <p style="font-weight:700;">/Suzete</p>
  </div>
</section>

<section class="alt">
  <div class="wrap" style="text-align:center;">
    <h2>Follow along</h2>
    <p>Bookbinding techniques, corner jigs, workshop announcements, spine details, and handmade book examples, on Instagram <a href="https://www.instagram.com/enperfeitas" target="_blank" rel="noopener">@enperfeitas</a>.</p>
    <a class="btn secondary" href="https://www.instagram.com/enperfeitas" target="_blank" rel="noopener">View on Instagram</a>
  </div>
</section>

<section id="newsletter">
  <div class="wrap" style="max-width:520px;text-align:center;">
    <h2>Enperfeitas Newsletter</h2>
    <p>Sign up to hear about workshops, new books, exclusive offers, and special events, plus fun, quirky insights about life as a bookbinder and the occasional simple-book tutorial.</p>
    <a class="btn" href="newsletter.html" aria-label="Sign up for the newsletter">Sign up</a>
    <p style="margin-top:14px;color:var(--muted);font-size:var(--fs-p2);">We respect your privacy.</p>
  </div>
</section>
"""
page("about.html", "About | Enperfeitas Studio",
     "Meet Suzete, the architect and illustrator behind Enperfeitas Studio in Stockholm.",
     body, active="about.html")

# ---------------------------------------------------------------- THE STUDIO
membership_accordion = accordion([
    ("What it is", "<p>Regular access to the studio, with bookbinding tools and a workspace of your own. Support is there when you need it, but sessions are built for independent work: you arrive, settle in, and make. Places are limited so the studio stays calm and unhurried.</p>"),
    ("Options and pricing", "<ul><li>Single session: 450 SEK</li><li>5-Session Pass: 2,100 SEK, valid 2 months</li><li>Basic: 1,400 SEK / month, up to 8 sessions</li><li>Premium: 2,400 SEK / month, up to 12 sessions, plus up to two 1-on-1 sessions with Suzete each month</li></ul><p>If you book a single session and decide to join within 48 hours, the 450 SEK is credited toward your pass or first month.</p>"),
    ("Hours", "<p>All sessions run 17:00 to 20:00.</p><ul><li>Basic, single sessions and passes: Tuesdays and Thursdays</li><li>Premium: Tuesdays, Thursdays and Wednesdays</li></ul><p>The studio is closed on public holidays and may occasionally close for special events.</p>"),
    ("Benefits", "<ul><li>A dedicated workspace and all bookbinding, printing and finishing equipment</li><li>A complimentary introduction session</li><li>15% off all workshops</li><li>15% off materials from the Enperfeitas shop</li><li>Invitations to special events at the studio</li></ul>"),
    ("Who is this for?", "<p>Casual and serious hobbyists, busy creatives, aspiring professionals, and collectors or restoration enthusiasts, anyone who prefers a quiet, flexible environment to structured lessons.</p><p>New members need to have attended at least one Enperfeitas workshop (or a comparable course), or show prior knowledge of basic bookbinding. Not sure? Get in touch and we will help you find the next step.</p>"),
])
workshop_accordion = accordion([
    ("Description", "<p>Enperfeitas Studio offers a beautifully designed, fully-equipped workspace for like-minded creators to run their workshops. Our inspiring environment is ideal for small groups (up to 6&ndash;8 people), and offers everything you need to deliver a memorable experience, whether you're teaching bookbinding, art, or any other craft.</p>"),
    ("Pricing", "<ul><li>Half-day rental (4 hours): 1,500 SEK</li><li>Full-day rental (8 hours): 2,250 SEK</li></ul><p>Prices exclude VAT. Dates available can be checked in advance by reaching us via email.</p>"),
    ("Additional fees (optional)", "<ul><li>Cleaning fee: 500 SEK</li><li>Snacks and refreshments (fika, fruit, juices, coffee, tea): 100 SEK per participant</li><li>Damage or repair fees, based on any repairs needed after your workshop</li></ul>"),
    ("Benefits", "<ul><li>Fully equipped space: access to tools and equipment to host a professional, seamless workshop</li><li>A serene atmosphere, free from big-city distractions. Students can focus fully</li><li>Easy-to-access studio, convenient for you and your attendees</li><li>Become part of a community of like-minded creatives</li></ul>"),
    ("Who is this for?", "<p>Artists, crafters, and designers looking for a well-lit, fully-equipped space to teach specialized skills: watercolor painting, ceramics (if portable), calligraphy, or design tutorials. Bookbinders or craft instructors who don't have a dedicated venue but want a cosy environment that matches the handcrafted aesthetic of their lessons. Local hobby groups and instructors just testing ideas are welcome too.</p>"),
])

events_accordion = accordion([
    ("Description", "<p>A series of free, collaborative sessions designed to bring creatives together in a safe and supportive environment. These events are all about sharing knowledge, exchanging ideas, and fostering creativity across different fields. Whether you're a writer, designer, or crafter, these sessions provide a platform to learn from others, showcase your work, and connect with a vibrant community of like-minded individuals.</p>"),
    ("How it works?", "<p>No fees, just passion: these events are free to attend, and all we ask is that you come ready to share your creative journey, tips, or even challenges. To ensure a smooth experience, we'll have a sign-up list. Choose whether you want to share something (a project, technique, or experience) or simply join and learn.</p>"),
    ("Event structure", "<p>Each session focuses on one or two creative topics, guided by participants who sign up to share their expertise. Everyone is encouraged to participate, either by sharing or contributing to discussions.</p>"),
    ("How to join", "<p>Sign up by reserving your (free) spot, indicating if you'd like to share or attend. Bring something to share: a work-in-progress, a technique, or just an idea. There's no pressure, just a supportive environment.</p>"),
])

body = f"""
<section class="page-header wrap">
  <h1>What's New at<br>Enperfeitas Studio?</h1>
</section>

<section>
  <div class="wrap grid-2">
    <div>
      <p>The mission is to build a thriving community where skills, ideas, and inspiration come together. Whether you're an instructor seeking the perfect workshop venue or a creator eager to explore a new craft, the studio provides the tools, space, and support to turn your passion into something extraordinary.</p>
      <p>Here&rsquo;s what you&rsquo;ll find at the studio:</p>
      <ul>
        <li><strong>Membership access:</strong> join as a studio member and enjoy access to tools, resources, and a collaborative workspace.</li>
        <li><strong>Workshop space:</strong> ideal for creators to host workshops and share their skills.</li>
        <li><strong>Creative events:</strong> participate in unique events designed to inspire, connect, and celebrate creativity.</li>
      </ul>
      <a class="btn secondary" href="#offerings">See what's right for you &darr;</a>
    </div>
    <div class="v-center-cell">
      {doodle_icon("A doodle with an interrogation mark", "studio-question-mark.webp", "The Studio", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/e5eb8326-7b34-401e-acb9-92430fe7bf97/New+at+the+studio?format=1500w", large=True)}
    </div>
  </div>
</section>

<section class="alt" id="offerings">
  <div class="wrap grid-3">
    <div class="accordion-card featured">
      <span class="badge">Most popular</span>
      {doodle_icon("A doodle illustrating a membership pass", "studio-workshop-space.webp", "The Studio", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/83395405-0582-4828-9297-49d68080f45a/Enperfeitas+doodles?format=1000w")}
      <h3>Membership Pass</h3>
      <div class="price">From 450 SEK</div>
      {membership_accordion}
      <a class="btn" href="studio-membership.html" aria-label="See studio membership options and pricing">See membership options</a>
    </div>
    <div class="accordion-card">
      {doodle_icon("A doodle illustrating collaboration and brainstorming", "studio-creative-events.webp", "The Studio", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/42cb4145-027a-46fe-ad67-f4b778afd604/Enperfeitas+doodles?format=1000w")}
      <h3>Workshop Space</h3>
      <div class="price">From 1,500 SEK</div>
      {workshop_accordion}
      <a class="btn" href="mailto:info@enperfeitas.com?subject=Workshop%20Space" aria-label="Email me about renting the workshop space">Email me about it</a>
    </div>
    <div class="accordion-card">
      {doodle_icon("A doodle illustrating creatives hanging out", "studio-hangout.webp", "The Studio", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/bde8fd72-9d96-4980-9a29-cf177dc2b5d8/Enperfeitas+doodles?format=1000w")}
      <h3>Creative Events</h3>
      <div class="price">Free</div>
      {events_accordion}
      <span class="btn secondary disabled">Coming soon</span>
    </div>
  </div>
</section>

<section class="section-tight">
  <div class="wrap" style="text-align:center;">
    <h2>Want to give it a try first?</h2>
    <p style="max-width:520px;margin:0 auto 24px;color:var(--muted);">A no-pressure way to see if the studio is right for you, before committing to a membership.</p>
    <ul style="max-width:640px;margin:0 auto 28px;text-align:left;">
      <li><strong>Explore</strong> the space, use the tools and materials, and see how the calm, creative atmosphere works for you.</li>
      <li><strong>Limited</strong> spots available each day to ensure comfort and focus. Book early to secure yours.</li>
      <li>If you decide to <strong>join within 48 hours</strong>, your trial fee will be deducted from your first month&rsquo;s membership.</li>
    </ul>
    <a class="btn secondary" href="studio-membership.html">See membership plans</a>
  </div>
</section>

<section class="alt">
  <div class="wrap grid-2">
    <div>
      <h2>Curious about Enperfeitas Studio?</h2>
      <p>Join me for the <strong>Open Studio</strong> events, where you can explore the space, meet fellow creatives, and get a glimpse of what we offer. It's the perfect opportunity to tour the studio, connect with the community, and learn about upcoming workshops and events.</p>
      <p>Stay updated on event dates by subscribing to our newsletter. Don&rsquo;t miss out. Join today and be the first to know about everything happening at Enperfeitas Studio!</p>
      <a class="btn" href="newsletter.html" aria-label="Sign up for the newsletter">Sign up</a>
    </div>
    <div>
      {img_block("Enperfeitas studio interior", "studio-hero.webp", "The Studio", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/c36072cd-a769-4cd4-afb1-45247360fb1a/Enperfeitas+studio?format=1000w")}
    </div>
  </div>
</section>
"""
page("studio.html", "The Studio | Enperfeitas",
     "Studio membership, workshop space rental, and creative events at Enperfeitas Studio, Stockholm.",
     body, active="studio.html")

# ---------------------------------------------------------------- STUDIO MEMBERSHIP
# Stripe payment links for the four options. Paste each link between the
# quotes. While a link is empty, that card's button falls back to an email
# so nobody lands on a dead button.
MEMBERSHIP_STRIPE = {
    "single": "https://buy.stripe.com/9B66oH7VYbvY4YI7yV1440k",
    "pass": "https://buy.stripe.com/bJe3cvgsueIa3UEf1n1440l",
    "basic": "https://buy.stripe.com/eVq14n902dE6dve06t1440m",
    "premium": "https://buy.stripe.com/dRmbJ1cce0Rkezi9H31440n",
}

def membership_card(key, title, price, per, photo_label, photo_filename, desc, facts, cta, featured=False):
    link = MEMBERSHIP_STRIPE.get(key, "")
    if link:
        href = f'href="{link}" target="_blank" rel="noopener"'
    else:
        href = f'href="mailto:info@enperfeitas.com?subject=Studio%20Membership%20-%20{title.replace(" ", "%20")}"'
    cls = "accordion-card featured" if featured else "accordion-card"
    badge = '<span class="badge">Most popular</span>' if featured else ""
    per_html = f' <span class="price-per">{per}</span>' if per else ""
    facts_html = "".join(f"<li>{f}</li>" for f in facts)
    return f"""
    <div class="{cls}">
      {badge}
      {doodle_icon(photo_label, photo_filename, "Studio Membership")}
      <h3>{title}</h3>
      <div class="price">{price}{per_html}</div>
      <p class="membership-desc">{desc}</p>
      <ul class="offer-list">{facts_html}</ul>
      <a class="btn" {href} aria-label="{cta} - {title}">{cta}</a>
    </div>
    """

body = f"""
<section class="page-header wrap">
  <h1>Studio Membership</h1>
  <p>Regular access to the studio, with bookbinding tools and a workspace of your own. Support is there when you need it, but sessions are built for independent work. Places are limited so the studio stays calm and unhurried.</p>
</section>

<section>
  <div class="wrap">
    <div class="grid-4 cards-row membership-cards">
      {membership_card("single", "Single session", "450 SEK", "",
        "A single folded sheet with a short sewn line", "membership-single.svg",
        "One evening in the studio, a gentle way to see if it suits you. If you decide to join within 48 hours, the 450 SEK is credited toward your pass or first month.",
        ["1 session", "Tuesday or Thursday"], "Book a session")}
      {membership_card("pass", "5-Session Pass", "2,100 SEK", "valid 2 months",
        "Five circles in a row, the first one filled", "membership-pass.svg",
        "Not ready for a monthly rhythm? Five sessions to use whenever suits you over two months.",
        ["5 sessions", "Tuesday or Thursday"], "Buy the pass")}
      {membership_card("basic", "Basic membership", "1,400 SEK", "/ month",
        "A closed book with a sewn spine", "membership-basic.svg",
        "Regular, flexible access to the studio and its tools, billed monthly. Unused sessions do not carry over.",
        ["Up to 8 sessions per month", "Tuesday and Thursday"], "Join Basic", featured=True)}
      {membership_card("premium", "Premium membership", "2,400 SEK", "/ month",
        "A closed book with a ribbon and a small star", "membership-premium.svg",
        "Everything in Basic, with more sessions and up to two 1-on-1 sessions with Suzete each month, for feedback on what you are making.",
        ["Up to 12 sessions per month", "Tuesday, Wednesday and Thursday"], "Join Premium")}
    </div>
    <p class="membership-hours">All sessions run 17:00 to 20:00. The studio is closed on public holidays and may occasionally close for special events. You will be told about planned closures as early as possible.</p>
  </div>
</section>

<section class="alt">
  <div class="wrap grid-2">
    <div>
      <h2>Benefits</h2>
      <ul>
        <li>A dedicated workspace and access to all bookbinding, printing and finishing equipment</li>
        <li>A complimentary introduction session to get to know the equipment</li>
        <li>15% off all workshops</li>
        <li>15% off materials from the Enperfeitas shop</li>
        <li>Invitations to special events at the studio</li>
        <li><strong>Premium also includes</strong> up to two 1-on-1 sessions with Suzete each month, for feedback on what you are making, and the extra Wednesday session day</li>
      </ul>
    </div>
    <div>
      <h2>Who this is for</h2>
      <p>People who want a professional studio to make in, without a set lesson. Casual and serious hobbyists, busy creatives, aspiring professionals, and collectors or restoration enthusiasts. It suits anyone who prefers a quiet, flexible environment to structured teaching, and who uses making as a way to slow down.</p>
      <p style="color:var(--muted);font-size:var(--fs-p2);"><strong>Before you join.</strong> To keep the studio safe and efficient for everyone, new members need to have attended at least one Enperfeitas workshop (or a comparable bookbinding course), or show prior knowledge of basic bookbinding techniques and tool use. Not sure if you qualify? <a href="mailto:info@enperfeitas.com?subject=Studio%20Membership">Get in touch</a> and we will help you find the best next step.</p>
    </div>
  </div>
</section>
"""
# Structured data for the membership options. The prices are the ones on the cards above.
def _membership_jsonld():
    options = [
        # name, price, monthly?, short description
        ("Single session", 450, False, "One evening in the studio, 17:00 to 20:00, on a Tuesday or Thursday. If you join within 48 hours, the 450 SEK is credited toward a pass or your first month."),
        ("5-Session Pass", 2100, False, "Five studio sessions to use over two months, on Tuesdays or Thursdays, 17:00 to 20:00."),
        ("Basic membership", 1400, True, "Up to 8 studio sessions per month, on Tuesdays and Thursdays, 17:00 to 20:00. Billed monthly."),
        ("Premium membership", 2400, True, "Up to 12 studio sessions per month on Tuesdays, Wednesdays and Thursdays, plus up to two 1-on-1 sessions with Suzete each month. Billed monthly."),
    ]
    elements = []
    for position, (name, amount, monthly, description) in enumerate(options, 1):
        offer = {"@type": "Offer", "price": amount, "priceCurrency": "SEK",
                 "availability": "https://schema.org/InStock", "url": SITE_URL + "/studio-membership.html", "seller": SELLER}
        if monthly:
            offer["priceSpecification"] = {
                "@type": "UnitPriceSpecification", "price": amount, "priceCurrency": "SEK",
                "referenceQuantity": {"@type": "QuantitativeValue", "value": 1, "unitCode": "MON"},
            }
        elements.append({
            "@type": "ListItem", "position": position,
            # A membership is a service, not goods: no shipping and no returns, so it is not listed as a Product.
            "item": {"@type": "Service", "name": name, "description": description, "brand": BRAND, "offers": offer},
        })
    return {"@context": "https://schema.org", "@type": "ItemList", "name": "Studio membership options at Enperfeitas Studio", "itemListElement": elements}

page("studio-membership.html", "Studio Membership | Enperfeitas",
     "Single sessions, a 5-session pass, and Basic and Premium monthly studio membership at Enperfeitas Studio, Stockholm.",
     body, active="studio.html", jsonld=_membership_jsonld())

# ---------------------------------------------------------------- BOOK WORKSHOP SPACE
body = f"""
<section class="page-header wrap">
  <h1>Rent Enperfeitas Workshop Space</h1>
  <p>Looking to host your own class or creative event?</p>
</section>

<section>
  <div class="wrap grid-2">
    <div>
      <p>Enperfeitas Studio occasionally opens its doors to other creatives, artists, and small collectives who wish to use the workshop space for aligned activities, from intimate art sessions to mindful creative gatherings.</p>
      <p>Because the studio is an active bookbinding atelier, we review all applications carefully to ensure that each activity fits the atmosphere of the space: calm, thoughtful, and rooted in craft and creativity.</p>
      <p>If you&rsquo;d like to host your event, project, or creative day here, please submit an Application for Studio Use below.</p>
    </div>
    <div>
      {img_block("A sidewalk with fallen autumn leaves outside the Enperfeitas building", "workshop-space-exterior.webp", "Book Workshop Space", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/2777cd2c-e628-4837-9401-3590116b77d7/Enperfeitas+Studio+Images-02.jpg?format=1000w")}
    </div>
  </div>
</section>

<section class="alt">
  <div class="wrap">
    <h2>What you get</h2>
    <div class="grid-2">
      <ul>
        <li><strong>Fully-equipped workshop area:</strong> tables, chairs, and select craft tools suitable for up to 6&ndash;8 participants.</li>
        <li><strong>Flexible booking options:</strong> half-day or full-day rentals at transparent rates.</li>
        <li><strong>Inviting atmosphere:</strong> artful decor, ample lighting, and a cosy vibe that encourages creativity.</li>
        <li><strong>Optional add-ons:</strong> cleaning service, snacks/refreshments, and more.</li>
        <li><strong>Shared facilities:</strong> kitchen (coffee/tea available), WC, and lounge area.</li>
        <li><strong>Tools &amp; equipment:</strong> specialised tools, including cutting mats, paper folders, craft knives, metal rulers, paper pressers, and two guillotines (heavy-duty &amp; bookbinding).</li>
      </ul>
      <div class="grid-2" style="gap:16px;">
        {img_block("Enperfeitas main room", "workshop-space-main-room-1.webp", "Book Workshop Space", small=True, source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/2285783b-a1c2-4ed8-8d70-360ba39c323f/IMG_1184.jpeg?format=750w")}
        {img_block("Enperfeitas main room", "workshop-space-main-room-2.webp", "Book Workshop Space", small=True, source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/c12f7977-403f-4491-8d4c-aab380a14edd/IMG_1183.jpeg?format=750w")}
        {img_block("Enperfeitas living room", "workshop-space-living-room.webp", "Book Workshop Space", small=True, source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/9bbfb37b-ea7c-4a32-82ec-b113450ad092/IMG_1378+3.jpeg?format=750w")}
        {img_block("Indoor room with wooden floor, work tables and a bookshelf", "workshop-space-common-area.webp", "Book Workshop Space", small=True, source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/a73f345a-1a9d-4dcd-8d81-8eeddf18283b/Enperfeitas+Studio+Images-10.jpg?format=750w")}
      </div>
    </div>
  </div>
</section>

<section>
  <div class="wrap grid-2">
    <div>
      <h2>Pricing &amp; add-ons</h2>
      <ul>
        <li>Half-day (4 hours): <strong>1,500 SEK</strong></li>
        <li>Full day (8 hours): <strong>2,250 SEK</strong></li>
        <li>Cleaning fee (optional): +500 SEK</li>
        <li>Snacks &amp; refreshments (optional): +100 SEK per participant</li>
      </ul>
      <p style="color:var(--muted);font-size:var(--fs-p2);">Prices exclude VAT.</p>
    </div>
    <div>
      <h2>Cancellation policy</h2>
      <ul>
        <li>More than 4 weeks before: 100% refund.</li>
        <li>2&ndash;4 weeks before: 50% refund.</li>
        <li>Less than 2 weeks before: no refund.</li>
        <li>Rescheduling is possible if requested at least 2 weeks in advance (subject to availability).</li>
      </ul>
    </div>
  </div>
</section>

<section class="alt">
  <div class="wrap">
    <h2>Additional information</h2>
    <ul>
      <li>Address: Gudmundr&aring;gatan 10, R&aring;cksta&ndash;V&auml;llingby, Stockholm.</li>
      <li>If needed, a key will be provided upon arrival.</li>
      <li>The space should be returned to its original condition.</li>
      <li>Please remove all personal belongings and dispose of any trash.</li>
      <li>If using shared facilities (kitchen, WC), ensure they are left tidy.</li>
    </ul>
  </div>
</section>

<section>
  <div class="wrap">
    <h2>How to apply</h2>
    <p><strong>1. Read before applying.</strong> The studio is designed for small-scale, creative, and respectful use. Ideal activities include:</p>
    <ul>
      <li>Art or craft workshops</li>
      <li>Creative meet-ups or co-creation sessions</li>
      <li>Photography or content creation with a focus on craftsmanship</li>
      <li>Artist-led classes, intimate talks, or creative wellness sessions</li>
    </ul>
    <p style="color:var(--muted);">We do not host loud events, parties, or commercial product launches.</p>
    <p><strong>2. Submit your application.</strong> Applications go by email (see below). You&rsquo;ll be asked to share:</p>
    <ul>
      <li>A short description of your activity</li>
      <li>Estimated number of participants (max 6)</li>
      <li>Preferred date(s) and duration</li>
      <li>Set up or equipment you&rsquo;ll need</li>
      <li>How your session aligns with the spirit of Enperfeitas Studio</li>
    </ul>
    <p><strong>3. Review process.</strong> Each request is personally reviewed by Suzete. If the proposal fits the studio&rsquo;s creative vision, you&rsquo;ll receive a follow-up email with availability, pricing, and next steps.</p>
    <p><strong>4. Confirmation.</strong> Only after approval will the booking be finalised. Payment is required to secure your date.</p>
  </div>
</section>

<section class="alt" style="text-align:center;">
  <div class="wrap" style="max-width:720px;">
    <h2>Application for Studio Use</h2>
    <a class="btn" href="mailto:info@enperfeitas.com?subject=Studio%20Space%20Application" aria-label="Apply for studio use by email">Apply by email</a>
    <p class="construction-note" style="margin-left:auto;margin-right:auto;">Include your activity, group size, and preferred date(s). See the details above.</p>
  </div>
</section>
"""
page("book-workshop-space.html", "Book Workshop Space | Enperfeitas",
     "Rent the Enperfeitas studio space in Stockholm for your own workshop or creative event.",
     body, active="studio.html")

# ---------------------------------------------------------------- WORKSHOPS
# Cancellation policy is identical, verbatim, on every workshop card on the
# live site (bookbinding and marbling alike), kept as one constant so it
# stays in sync everywhere instead of drifting between copies.
WORKSHOP_CANCELLATION = (
    "<p>A full refund is possible if the course is cancelled up to 4 weeks before the starting date. "
    "After that, a refund of 50% is possible, or rebooking to a later workshop, if available. "
    "In the case of cancellation within less than 14 days before the start of the course, unfortunately, "
    "a refund isn't possible anymore and the reservation will be lost.</p>"
    "<p>I reserve the right to cancel the workshop in case of illness or too few participants. "
    "In that case, the full amount will then be refunded.</p>"
)

def workshop_card(title, photo_label, photo_filename, photo_source, items, book_url, book_label, featured=False):
    """A workshop offering: photo, title, an accordion of details (Description /
    What you'll learn / Cancellation policy, plus whatever extra items that
    particular workshop has on the live site), and a booking button. Reuses
    the .accordion-card component built for the Studio page.

    book_label can be "Reserve your seat - <Workshop Name>" to disambiguate
    which button is which for a screen-reader user tabbing through the page
    (that context is otherwise carried only by the h3 sitting above it).
    Repeating the workshop name in the *visible* label, though, is what was
    pushing these buttons onto two lines inside a narrow card. So the visible
    text is trimmed to the short, generic action ("Reserve your seat") and
    the full, disambiguated text is kept for assistive tech via aria-label."""
    cls = "accordion-card featured" if featured else "accordion-card"
    display_label = book_label.split(" - ")[0] if " - " in book_label else book_label
    return f"""
    <div class="{cls}">
      {img_block(photo_label, photo_filename, "Workshops", source=photo_source)}
      <h3>{title}</h3>
      {accordion(items)}
      <a class="btn" href="{book_url}" target="_blank" rel="noopener" aria-label="{book_label}">{display_label}</a>
    </div>
    """

body = f"""
{page_intro("Bookbinding &amp; Creative Workshops in Stockholm",
            "Learn with me for a day.",
            subtext2="From personalized journals to marbling techniques and artist&rsquo;s books, my workshops in Stockholm provide a hands-on, meditative space to learn, create, and connect. Perfect for beginners and experienced crafters alike, each session is designed to inspire and empower your creativity.")}

<section>
  <div class="wrap grid-2 match-height">
    <div>
      <p>Each workshop is thoughtfully designed to <strong>reduce stress</strong> and <strong>celebrate the joy of creativity</strong>. Here, the focus isn&rsquo;t on rushing but on embracing the process, learning at your pace, sharing ideas, and crafting something truly unique with your own hands.</p>
      <p>Participants will have access to premium materials, traditional bookbinding tools, and a curated library of resources for inspiration in the studio.</p>
      <p>Workshops are conducted in <strong>Swedish, English, or Portuguese</strong>, ensuring an inclusive and comfortable experience for all skill levels and backgrounds.</p>
      <div class="faq-list">
        {accordion([
          ("Where is the bookbinding studio located?",
           "<p>The studio is located in Stockholm, Sweden, with an address in Gudmundr&aring;gatan 10, V&auml;llingby, R&aring;cksta. It takes about 8 min to walk from R&aring;cksta metro station.</p>"),
          ("What to expect?",
           "<ul>"
           "<li><strong>Warm welcome &amp; orientation:</strong> Begin the day with a brief history of bookbinding traditions. Meet fellow creatives over a cup of coffee or tea, and get a sense of the day&rsquo;s flow.</li>"
           "<li><strong>Step-by-step instruction:</strong> You&rsquo;ll learn to prepare signatures (the sets of pages), properly fold and stitch using classic techniques, and secure your cover with premium fabrics or leathers. Throughout the workshop, we&rsquo;ll discuss the &ldquo;why&rdquo; behind each step, so you leave understanding both the craft and the heritage.</li>"
           "<li><strong>High-quality materials:</strong> All supplies are provided: papers, threads, covers, and professional-grade adhesives. Carefully curated for durability and a refined finish.</li>"
           "<li><strong>Small group, personalized attention:</strong> We keep the workshop cozy (no large classes!), ensuring you get hands-on help whenever needed. Feel free to ask questions at every step.</li>"
           "<li><strong>A finished book to take home:</strong> By the end, you&rsquo;ll have a finished book of your own, be it a journal, sketchbook, or memory keeper. It&rsquo;s the perfect gift for yourself or a loved one.</li>"
           "</ul>"),
          ("Who It&rsquo;s for?",
           "<ul>"
           "<li><strong>Beginners:</strong> No experience? No problem. We&rsquo;ll guide you through every step with patience.</li>"
           "<li><strong>Craft enthusiasts:</strong> Enhance your skill set with a new medium and elevate your DIY projects.</li>"
           "<li><strong>Gift seekers:</strong> Walk away with a thoughtful, one-of-a-kind present for weddings, birthdays, or special milestones.</li>"
           "</ul>"),
          ("Can I book a group workshop for friends or colleagues?",
           "<p>If you are looking for a one-time session for a group of friends or a team, there are more dates available to book, so please contact me for more details at <a href='mailto:info@enperfeitas.com'>info@enperfeitas.com</a>.</p>"),
        ])}
      </div>
    </div>
    <div>
      {img_block("The interior of the bookbinding studio", "workshops-hero.webp", "Workshops", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/cb5ce03a-2c35-42b2-97f5-cf61fc0b10c5/Enperfeitas+Studio+Interior?format=1000w")}
    </div>
  </div>
</section>

<section class="alt">
  <div class="wrap">
    <h2>Bookbinding Workshops</h2>
  </div>
  <div class="wrap">
    <div class="grid-3 cards-row" style="margin-top:28px;">
      {workshop_card("Concertina and Single Section",
        "Hands folding paper for a concertina and single-section book", "workshop-single-section.webp",
        "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/a2df02db-2cac-4075-b01f-8521377d037c/IMG_9343.jpg?format=1000w",
        [
          ("Description",
           "<p>In this workshop, I will teach you how to make a Concertina and a Single Section binding this time. "
           "Both are great beginner techniques to learn and are great to be used as sketchbooks, mini albums or journals. "
           "Together, we will be indulging in a focused, hands-on creation to remember. At the end of this workshop, "
           "you will have your own handmade books, skills and knowledge to make your own books at home.</p>"),
          ("What you will learn",
           "<ul><li>Basics in how to work paper</li><li>How to fold paper</li><li>How to prepare for sewing</li>"
           "<li>How to make book covers</li><li>How to assemble different book structures</li></ul>"),
          ("Cancellation policy", WORKSHOP_CANCELLATION),
        ],
        "https://enperfeitas.understory.io/experience/51e87999-2d00-4418-a890-9d921a166ef6", "Reserve your seat - Single Section")}
      {workshop_card("Curved Spine",
        "Hands shaping the curved spine of a Bradel binding", "workshop-curved-spine.webp",
        "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/d68ae535-7f67-46a4-8eb8-4d2317f96f7a/Enperfeitas+Portfolio-12.jpg?format=1000w",
        [
          ("Description",
           "<p>This time I will be teaching you how to make a Bradel binding. This is a twist on the classic Perfect "
           "Spine book, where the spine is curved for a more distinct look. I have to confess that this one is my "
           "favourite. At the end of this workshop, you will have your handmade books, skills and knowledge to make "
           "your books at home.</p>"),
          ("What you will learn",
           "<ul><li>Basics in how to work paper</li><li>How to fold paper</li><li>How to prepare for sewing</li>"
           "<li>How to sew a whole book block</li><li>How to curve the spine</li><li>How to make book covers</li>"
           "<li>How to assemble the book</li></ul>"),
          ("Cancellation policy", WORKSHOP_CANCELLATION),
        ],
        "https://enperfeitas.understory.io/experience/4e0d697b-0aa1-4414-9ed6-8ad5b1ccf499", "Reserve your seat - Curved Spine")}
      {workshop_card("Exposed Spine",
        "A finished exposed-spine binding showing the sewn spine and bands", "workshop-exposed-spine.webp",
        "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/4afb904c-0865-4e87-887a-d0af2f3a377e/Enperfeitas+Portfolio-29.jpg?format=1000w",
        [
          ("Description",
           "<p>This time, I will be teaching you how to make an Exposed binding. This is one of my follower&rsquo;s "
           "favourites. Where the beauty of the sewn spine gets to shine with the help of bands and cords. Here I "
           "will show you how to achieve a gorgeous look without having to use a sewing frame.</p>"),
          ("What you will learn",
           "<ul><li>Basics in how to work paper</li><li>How to fold paper</li><li>How to prepare for sewing</li>"
           "<li>How to sew a whole book block without a sewing frame</li><li>How to make book covers</li>"
           "<li>How to assemble the book</li></ul>"),
          ("Cancellation policy", WORKSHOP_CANCELLATION),
        ],
        "https://enperfeitas.understory.io/experience/8a10f73d-dd3c-4c9e-86cb-1cd06bf21a4e", "Reserve your seat - Exposed Spine")}
    </div>
  </div>
</section>

<section>
  <div class="wrap">
    <h2>Marbling Workshops</h2>
  </div>
  <div class="wrap">
    <div class="grid-2 cards-row" style="margin-top:28px;">
      {workshop_card("Marble &amp; Sip",
        "A hand marbling paper with orange, yellow, and blue inks in a shallow bath", "workshops-marbling.webp",
        "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/f1317dff-6574-4b3c-b0dd-56abbb38d324/DSCF7991.jpg?format=1000w",
        [
          ("Description",
           "<p>Indulge in a unique blend of creativity and relaxation with our Marble and Sip workshop in V&auml;llingby. "
           "This hands-on event lets you unwind and create in a sophisticated setting, whether you&rsquo;re celebrating "
           "a special occasion or simply treating yourself to a memorable night out.</p>"),
          ("Highlights",
           "<ul>"
           "<li><strong>Marbling magic:</strong> Create intricate, one-of-a-kind marbled designs on paper and personal items, guided by expert tips on blending colours and experimenting with patterns.</li>"
           "<li><strong>Relaxed atmosphere:</strong> Enjoy a seasonal drink and curated music as you unwind, focus, and explore your creativity.</li>"
           "<li><strong>Take-home art:</strong> Leave with unique sheets of marbled paper, perfect for projects or display. Upgrade to a custom-bound book with your marbled paper for a special keepsake.</li>"
           "<li><strong>For all levels:</strong> Whether you're new or experienced, this workshop offers a welcoming space to learn, experiment, and enjoy.</li>"
           "</ul>"),
          ("Important details",
           "<ul>"
           "<li><strong>Languages available:</strong> The workshop can be conducted in Swedish, English, or Portuguese, ensuring you feel comfortable and connected.</li>"
           "<li><strong>Materials provided:</strong> All materials needed are included in the workshop price, so you can fully focus on the experience.</li>"
           "<li><strong>Personal touch:</strong> This workshop emphasizes free-form creation over strict technique, allowing you to play with designs and enjoy the process.</li>"
           "<li><strong>Pick-Up for marbled items:</strong> Marbled paper requires drying time. You&rsquo;ll be notified when your creations are ready for pick-up.</li>"
           "</ul>"),
          ("Cancellation policy", WORKSHOP_CANCELLATION),
          ("Private Event?",
           "<p>Want a more intimate and exclusive experience? Book a private Marble &amp; Sip session tailored just for "
           "you! Enjoy full creative freedom, schedule flexibility, and an enhanced experience for up to 10 people. "
           "Private sessions come with an additional fee to cover exclusive studio use, customized planning, and "
           "personal guidance. Get in touch to craft your perfect creative event: "
           "<a href='mailto:info@enperfeitas.com?subject=Private%20marbling%20session'>info@enperfeitas.com</a></p>"),
        ],
        "https://enperfeitas.understory.io/experience/e903162e-8758-4038-b3d6-74c5fe12bfbe", "Reserve your seat - Marble and Sip", featured=True)}
      {workshop_card("Marbling Lab (Advanced)",
        "Marbling inks and brushes laid out ready to use in the studio", "workshop-marbling-lab.webp",
        "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/251ba560-421c-4763-915f-b4588cf0b465/IMG_4682.jpeg?format=1000w",
        [
          ("Description",
           "<p>A Creative Session for Experienced Marblers. Already familiar with the magic of marbling and want to dive "
           "straight into creating? This session is designed for those who have marbled before and want access to a "
           "fully prepared studio space, hands-on creating.</p>"),
          ("What to expect",
           "<ul><li>A ready-to-use marbling bath and all essential materials are provided.</li>"
           "<li>3 hours of uninterrupted time to explore your colours, patterns, and ideas.</li>"
           "<li>A supportive studio environment with everything set up for you.</li></ul>"),
          ("Cancellation policy", WORKSHOP_CANCELLATION),
          ("Important to know",
           "<ul><li>This session skips the theory and demonstrations. Basic marbling experience is required.</li>"
           "<li>Your papers will require drying time. You&rsquo;ll need to consider some last-minute drying time or decide on an alternative pickup time.</li></ul>"),
        ],
        "https://enperfeitas.as.me/marblinglab", "Reserve your seat - Marbling Lab")}
    </div>
  </div>
</section>

<section class="alt">
  <div class="wrap grid-2">
    <div>
      <h2>Seasoned Crafter?</h2>
      <p>Already have some experience with bookbinding and just need a personal bookbinding oasis when you have access to tools and just create? No rush, no pressure. Have a look at the memberships the studio has to offer to you.</p>
      <a class="btn" href="studio-membership.html" aria-label="Become a studio member">Become a member</a>
    </div>
    <div>
      {img_block("A group working on a crafting project together at a table", "workshops-team-building.webp", "Workshops", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/4aeb087a-f6a7-4015-a4f2-1fc1811936bb/Enperfeitas+Workshop+Creations-59.jpg?format=1000w")}
    </div>
  </div>
</section>

<section>
  <div class="wrap grid-2">
    <div>
      <h2>Team-Building Bookbinding Workshops</h2>
      <p>Strengthen your team&rsquo;s bond while exploring the creative art of bookbinding. These tailored sessions offer a collaborative, stress-free environment where your team can learn, create, and connect.</p>
      <p>Whether your group consists of beginners or has a mix of crafting skills, our workshops are designed to cater to all levels. Together, you&rsquo;ll enjoy the journey of crafting something beautiful while celebrating each team member&rsquo;s unique contribution.</p>
      <div class="faq-list">
        {accordion([
          ("Good to know:",
           "<p>The final cost is adjusted according to the number of participants and travel costs to your working space.</p>"),
          ("Workshop details:",
           "<ul><li><strong>Location:</strong> Your workplace or chosen venue</li>"
           "<li><strong>Duration:</strong> 4 hours of hands-on bookbinding</li>"
           "<li><strong>Participants:</strong> Up to 10 people per session</li>"
           "<li><strong>Materials:</strong> All tools and materials are provided</li></ul>"),
          ("What you'll learn",
           "<p>During the session, participants will learn foundational bookbinding techniques, including:</p>"
           "<ul><li><strong>Paper preparation:</strong> Folding, trimming, and handling</li>"
           "<li><strong>Cover design:</strong> Preparing and customizing covers</li>"
           "<li><strong>Assembly:</strong> Constructing books using the Single-Section Case Binding method</li></ul>"
           "<p>By the end of the workshop, your team will walk away with more than handcrafted books. They&rsquo;ll "
           "gain a shared sense of accomplishment, stronger interpersonal connections, and memories of a unique creative experience.</p>"),
        ])}
      </div>
    </div>
    <div>
      {img_block("Hands holding a finished handmade book", "workshop-team-building-detail.webp", "Workshops", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/cefdc5a9-4d20-4ee5-85f0-89cd37fd687b/IMG_4445.jpg?format=1000w")}
      <h3 style="margin-top:20px;">Get an offer for your team-building session</h3>
      <p>Ready to book a session for your team? Fill out some info and we will be in touch shortly. I am looking forward to crafting stories together!</p>
      <a class="btn secondary" href="mailto:info@enperfeitas.com?subject=Team-building%20workshop">Request a quote</a>
    </div>
  </div>
</section>
"""
page("workshops.html", "Workshops | Enperfeitas Studio",
     "Bookbinding and marbling workshops in Stockholm: single section, curved spine, exposed spine, Marble & Sip, and more.",
     body, active="workshops.html")

# ---------------------------------------------------------------- BESPOKE BINDING
body = f"""
{page_intro("The Book That Holds It",
            "Custom bindings for weddings, family histories, cherished editions, and objects that carry too much meaning for a standard cover.",
            subtext2="Most things wear out. A well-made binding doesn&rsquo;t. Every project in this category is treated as a legacy piece, designed with you, made by hand, and built to be passed on.")}

<section>
  <div class="wrap grid-2 offer-row match-height">
    <div class="text-col">
      <h2>Heritage Editions: Wedding and Family Albums</h2>
      <p class="kicker">For the day people will talk about for the rest of their lives.</p>
      <p>A Heritage Edition is sewn by hand and bound to be kept, so it can stay on the shelf for years and keep telling the story of that day.</p>
      <p>This is for <strong>couples</strong> who have thought carefully about every other detail of their wedding, and want the physical objects from that day to reflect the same care.</p>
      <p>It&rsquo;s also for <strong>families</strong>. The person who has spent years tracing their lineage through Swedish parish records, building something no one else has, and wants it bound in a way that honours the work and survives them.</p>
      <p><strong>What to expect?</strong></p>
      <ul class="offer-list">
        <li>A consultation to understand your vision and the story behind it.</li>
        <li>Material and design choices made together.</li>
        <li>Hand-sewn binding with acid-free paper and board.</li>
        <li>Optional clamshell box or slipcase for complete protection.</li>
      </ul>
      <div class="price"><em>Starting from 3,300 kr.</em><br><em>Each project is quoted individually based on scope and materials.</em></div>
      <a class="btn secondary" href="mailto:info@enperfeitas.com?subject=Heritage%20Editions%20inquiry" aria-label="Inquire about Heritage Editions">Inquire about this</a>
    </div>
    <div class="img-col">
      {img_block("A stack of four notebooks tied with a black ribbon", "binding-heritage.webp", "Bespoke Binding", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/a41b2357-0279-45a1-96ab-2a25614263f9/IMG_8988.jpg?format=1000w")}
    </div>
  </div>
</section>

<section class="alt">
  <div class="wrap grid-2 offer-row match-height">
    <div class="img-col">
      {img_block("A hand lifting a small fabric-covered notebook from a gift box", "binding-rebinding.webp", "Bespoke Binding", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/240300f5-721a-4667-980c-899ca312e357/Enperfeitas_Image-03.png?format=1000w")}
    </div>
    <div class="text-col">
      <h2>Fine Bindings: Exclusive Editions</h2>
      <p class="kicker">For the book that already means something, and deserves a cover that shows it.</p>
      <p>Some books aren&rsquo;t read. They&rsquo;re kept. A first edition, a volume that belonged to someone gone, a collection that represents years of obsession. Fine binding gives these objects a cover worthy of what they carry.</p>
      <p><strong>What to expect?</strong></p>
      <ul class="offer-list">
        <li>Consultation about the book&rsquo;s history and your vision for it.</li>
        <li>Material and design selection.</li>
        <li>Hand-sewn binding with acid-free materials and finishing by hand.</li>
        <li>Optional clamshell box or slipcase.</li>
      </ul>
      <div class="price"><em>Starting from 4,300 kr.</em><br><em>Each project is quoted individually based on scope and materials.</em></div>
      <a class="btn secondary" href="mailto:info@enperfeitas.com?subject=Fine%20Bindings%20inquiry" aria-label="Inquire about Fine Bindings">Inquire about this</a>
    </div>
  </div>
</section>

<section>
  <div class="wrap grid-2 offer-row match-height">
    <div class="text-col">
      <h2>Contemporary Rebinding: Cover Replacement</h2>
      <p class="kicker">The story was always worth keeping. The cover just needs to catch up.</p>
      <p>Mass-market bindings are made to a budget, not to last. If a book matters to you, a favourite novel read to pieces, a technical reference you&rsquo;ve used for years. It deserves a cover made with the same intention you&rsquo;ve brought to reading it.</p>
      <p><strong>What to expect?</strong></p>
      <ul class="offer-list">
        <li>Cover replacement in cloth or leather.</li>
        <li>Optional foil stamping or embossed details.</li>
        <li>Finished by hand.</li>
      </ul>
      <div class="price"><em>Starting from 3,000 kr.</em><br><em>Each project is quoted individually based on scope and materials.</em></div>
      <a class="btn secondary" href="mailto:info@enperfeitas.com?subject=Contemporary%20Rebinding%20inquiry" aria-label="Inquire about Contemporary Rebinding">Inquire about this</a>
    </div>
    <div class="img-col">
      {img_block("A closed leather-bound journal with a tan cover", "binding-fine.webp", "Bespoke Binding", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/c50df721-979b-470e-aa49-52706a3ea1f3/IMG_8923.jpg?format=1000w")}
    </div>
  </div>
</section>

<section class="alt">
  <div class="wrap grid-2 offer-row match-height">
    <div class="img-col">
      {img_block("Close-up of the edge of a brown book with visible pages", "binding-restorations.webp", "Bespoke Binding", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/ecd6cd2f-e673-4491-bdc0-6082f92f10d1/Enperfeitas+.jpg?format=1000w")}
    </div>
    <div class="text-col">
      <h2>Restorations: Preservation of Antique Books</h2>
      <p class="kicker">Old books carry history. Restoration makes sure they keep carrying it.</p>
      <p>If it belonged to someone before you, it has already survived things. Restoration work uses conservation-grade materials to repair, stabilise, and protect, without erasing what the years have left behind.</p>
      <p><strong>What to expect?</strong></p>
      <ul class="offer-list">
        <li>Spine, page, and cover repair.</li>
        <li>Cleaning and reinforcement with acid-free materials.</li>
        <li>The book&rsquo;s character stays intact.</li>
      </ul>
      <div class="price"><em>Pricing on consultation.</em></div>
      <a class="btn secondary" href="mailto:info@enperfeitas.com?subject=Restorations%20inquiry" aria-label="Inquire about Restorations">Inquire about this</a>
    </div>
  </div>
</section>

<section>
  <div class="wrap">
    <h2>How a bespoke project works</h2>
    <p>Every project starts with a <strong>conversation</strong> about what you&rsquo;re making, why it matters, and what you want it to look like in twenty years. From there, I prepare a <strong>tailored proposal</strong> with materials, timeline, and exact <strong>pricing</strong> before any work begins.</p>
    <p>I work on one-of-a-kind commissions and small editions up to 50 copies. Most projects take a minimum of three months. Good binding can&rsquo;t be rushed, and I won&rsquo;t pretend otherwise. A <strong>50% deposit</strong> begins the work; the balance is <strong>due on completion</strong>.</p>
    <a class="btn" href="onboarding.html">See the full process</a>
  </div>
</section>

<section class="alt" style="text-align:center;">
  <div class="wrap">
    <h2>Start a project</h2>
    <p>Share a short description of your project, your rough budget, and your timeframe.<br>That&rsquo;s enough for me to come back to you with a clear proposal.</p>
    <a class="btn" href="mailto:info@enperfeitas.com?subject=Bespoke%20Binding%20project">info@enperfeitas.com</a>
  </div>
</section>
"""
page("bespoke-binding.html", "Bespoke Binding | Enperfeitas Studio",
     "Custom hand-sewn bindings, heritage wedding and family albums, fine bindings, rebinding, and restorations in Stockholm.",
     body, active="collectibles.html")

# ---------------------------------------------------------------- BESPOKE BOXES
body = f"""
{page_intro("What You Put It In Says as Much as What's Inside",
            "Handcrafted boxes, slipcases, and portfolios for art, photography, rare books, and anything else that deserves proper protection. A box isn't just storage. It's a statement that the object inside matters.")}

<section>
  <div class="wrap grid-2 offer-row match-height">
    <div class="text-col">
      <h2>Portfolios</h2>
      <p class="kicker">Your work, presented as seriously as it deserves.</p>
      <p>A handbound portfolio made for your body of work, not adapted from a generic format. Tailored sizing, material, and finish. For artists and photographers who understand that how work is presented changes how it&rsquo;s received.</p>
      <p><em>Available in linen, cloth, or leather. Ribbon closures, lined interiors, custom sizing.</em></p>
      <div class="price"><em>Starting from 1,600 kr.</em><br><em>Each project is quoted individually based on scope and materials.</em></div>
      <a class="btn secondary" href="mailto:info@enperfeitas.com?subject=Portfolio%20inquiry" aria-label="Inquire about Portfolios">Inquire about this</a>
    </div>
    <div class="img-col">
      {img_block("A person wrapping a gift with beige patterned paper and satin ribbons", "boxes-portfolios.webp", "Bespoke Boxes", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/71d3eeed-4c4c-4cab-8ee5-b6b5c5ca0069/IMG_9040.jpg?format=1000w")}
    </div>
  </div>
</section>

<section class="alt">
  <div class="wrap grid-2 offer-row match-height">
    <div class="img-col">
      {img_block("Hands holding a stack of bound books tied with cord, resting in an open rust-orange box", "boxes-slipcases-detail.webp", "Bespoke Boxes", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1723469696225-SC325CJ7I0HXPXESG2DS/IMG_9014.jpg?format=1000w")}
    </div>
    <div class="text-col">
      <h2>Slipcases</h2>
      <p class="kicker">Elegant protection. Immediate access.</p>
      <p>A slipcase keeps your book shielded from light, dust, and handling, without hiding it. Precisely fitted, finished in cloth or leather, with optional foil or embossed details.</p>
      <p><em>For books and editions that deserve more than a shelf.</em></p>
      <div class="price"><em>Starting from 2,300 kr.</em><br><em>Each project is quoted individually based on scope and materials.</em></div>
      <a class="btn secondary" href="mailto:info@enperfeitas.com?subject=Slipcase%20inquiry" aria-label="Inquire about Slipcases">Inquire about this</a>
    </div>
  </div>
</section>

<section>
  <div class="wrap grid-2 offer-row match-height">
    <div class="text-col">
      <h2>Clamshell Boxes</h2>
      <p class="kicker">Built to protect. For things that need to last.</p>
      <p>The clamshell is the standard of serious preservation, used by archives, collectors, and institutions. Fully hinged, built from acid-free board, with a cloth or leather exterior. Options for decorative linings, compartments, foil stamping, and fitted supports.</p>
      <p><em>For rare books, family documents, photographic prints, and collections built over a lifetime.</em></p>
      <div class="price"><em>Starting from 2,800 kr.</em><br><em>Each project is quoted individually based on scope and materials.</em></div>
      <a class="btn secondary" href="mailto:info@enperfeitas.com?subject=Clamshell%20Box%20inquiry" aria-label="Inquire about Clamshell Boxes">Inquire about this</a>
    </div>
    <div class="img-col">
      {img_block("A lime green box with a marbled interior holding a spiral-bound book", "boxes-clamshell.webp", "Bespoke Boxes", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/82a9fe4f-972a-4243-9f99-bdc77395b4bc/IMG_9328.jpg?format=1000w")}
    </div>
  </div>
</section>

<section class="alt" style="text-align:center;">
  <div class="wrap">
    <h2>How to order</h2>
    <p>Tell me what you&rsquo;re protecting and why it matters. That&rsquo;s the best starting point.<br>Reach me with a description, your rough budget, and your timeframe.</p>
    <p style="color:var(--muted);">Most bespoke boxes and portfolios take 6&ndash;8 weeks.</p>
    <a class="btn" href="mailto:info@enperfeitas.com?subject=Bespoke%20Box%20project">info@enperfeitas.com</a>
  </div>
</section>
"""
page("bespoke-boxes.html", "Bespoke Boxes | Enperfeitas Studio",
     "Handcrafted portfolios, slipcases, and clamshell boxes for art, photography, and rare books, made in Stockholm.",
     body, active="collectibles.html")

# ---------------------------------------------------------------- COLLECTIBLES
# The live page (squarespace slug /unique-collectibles) has four offerings:
# Artisan Edition, Bespoke Binding, Bespoke Boxes & Portfolios, and The Store.
# Artisan Edition's live "pay first, then fill in a personalisation form" flow
# is adapted to a mailto (this static site has no checkout backend), following
# the same pattern already used for other commission CTAs. The Store card is
# deliberately omitted here per Suzete's request -- the shop is already one
# click away from every page via the main nav, so this page stays focused on
# the three bespoke/custom offerings.
#
# Dec 2026: reworked into "Made for You", the one entrance for commissions
# (first in the main menu). It keeps the collectibles.html address so the old
# Squarespace redirects and existing links still land here. Three doors
# (notebooks, albums, boxes) each open the personalise.html journey with the
# piece already chosen; albums and boxes also link to their detail pages.
# Rebinding and restoration are no longer offered, so they are not mentioned.
def mfy_door(title, desc, filename, alt, make, more_href=None, more_label=None, source=""):
    more = (f'<a class="mfy-more" href="{more_href}">{more_label}</a>' if more_href else "")
    return f"""
    <div class="card shop-card mfy-door">
      {img_block(alt, filename, "Made for You", source=source)}
      <div class="shop-card-body">
        <h3>{title}</h3>
        <p class="desc">{desc}</p>
        <div class="mfy-actions">
          <a class="btn" href="personalise.html?make={make}">Begin with {'an' if make == 'album' else 'a'} {make}</a>
          {more}
        </div>
      </div>
    </div>"""


body = f"""
{page_intro("Made for You",
            "Notebooks, albums and boxes, made by hand in Stockholm for one person and one story.",
            subtext2="Every piece is designed together with you and made by my own hands, from the first fold to the last stitch. Not a product, a decision to treat something as the heirloom it already is.")}

<section class="mfy-begin">
  <div class="wrap intro-col">
    <a class="btn" href="personalise.html">Begin your commission</a>
    <p class="mfy-begin-note">A few gentle questions, about five minutes. Nothing is booked or charged.</p>
  </div>
</section>

<section>
  <div class="wrap grid-3">
    {mfy_door("Notebooks and journals",
              "A notebook sized, papered and covered for the way you write, sketch or remember. With your name, your colours, even endpapers I marble just for you.",
              "work-09-notebooks-flatlay.webp", "Two hand-bound notebooks held in a hand", "notebook",
              source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1681115714668-LEMN4KP4RUSKI0CHAQ6H/Colors+-78.jpg?format=1000w")}
    {mfy_door("Albums and guest books",
              "For a wedding, a family, a first year. Designed together and bound by hand to be kept. From 3,300 kr.",
              "binding-heritage.webp", "A stack of four notebooks tied with a black ribbon", "album",
              "bespoke-binding.html", "See albums and bindings",
              source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/a41b2357-0279-45a1-96ab-2a25614263f9/IMG_8988.jpg?format=1000w")}
    {mfy_door("Boxes and portfolios",
              "Clamshells, slipcases and portfolios for art, photographs, letters and keepsakes. What protects something also says what it is worth. From 1,600 kr.",
              "boxes-clamshell.webp", "A lime green box with a marbled interior holding a spiral-bound book", "box",
              "bespoke-boxes.html", "See boxes and portfolios",
              source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/82a9fe4f-972a-4243-9f99-bdc77395b4bc/IMG_9328.jpg?format=1000w")}
  </div>
</section>

<section class="alt" id="how-it-works">
  <div class="wrap intro-col">
    <h2>How it works</h2>
    <ol class="steps mfy-steps">
      <li><strong>Tell me about it.</strong> Answer a few questions about the piece, the moment and the person it&rsquo;s for. They arrive with me as a letter.</li>
      <li><strong>We meet.</strong> In the studio in V&auml;llingby or by video, so you can see and touch the papers, cloths and leathers.</li>
      <li><strong>Your proposal.</strong> A design and an exact price, before anything is cut. A 50% deposit begins the work.</li>
      <li><strong>I make it by hand.</strong> You&rsquo;ll get photographs along the way.</li>
      <li><strong>It comes home to you.</strong> Wrapped and ready to be kept. The balance is due on completion.</li>
    </ol>
    <a class="btn" href="personalise.html">Begin your commission</a>
  </div>
</section>

<section>
  <div class="wrap grid-2 offer-row match-height">
    <div class="img-col">
      {img_block("Three stacked fabric-covered notebooks with colorful floral and plaid patterns on a grey surface", "work-61-three-stacked-fabric-covered.webp", "Made for You")}
    </div>
    <div class="text-col">
      <h2>Artisan Editions</h2>
      <p>Now and then I make a notebook that is not for anyone yet. It is made once and offered in a small private round. Sign up to be invited to the next one, and you can place your bid when it opens.</p>
      <a class="btn secondary" href="https://forms.gle/yuBu5Nujt8dvXUzZA" target="_blank" rel="noopener" aria-label="Sign up for the next Artisan Edition bidding round">Sign up for the next round</a>
    </div>
  </div>
</section>

<section class="mfy-write">
  <div class="wrap intro-col">
    <p>Prefer to write in your own words? <a href="mailto:info@enperfeitas.com?subject=A%20commission">info@enperfeitas.com</a></p>
  </div>
</section>
"""
page("collectibles.html", "Made for You | Handbound Notebooks, Albums and Boxes | Enperfeitas Studio",
     "Commission a handbound notebook, wedding or family album, or box made only for you, by hand in Stockholm.",
     body, active="collectibles.html", extra_css="personalise.css")

# ---------------------------------------------------------------- DESIGN YOUR OWN BOOK
# A standalone customisation page for the "Artisan Edition" offer (not a shop
# picker -- Suzete asked for "a unique customisation page" of its own,
# separate from shop.html). No live per-combination product preview: unlike
# a paid 3D-configurator SaaS, this is a spec-builder -- pick size, paper and
# cover colour, jot any extra requests, and one button turns the whole thing
# into a pre-filled email to the studio. Every book is still bespoke and
# individually quoted (see bespoke-binding.html / bespoke-boxes.html for the
# same pattern), so no price figure is invented here -- only the timeline
# already stated on shipping-info.html ("Custom orders: 3 weeks to 2 months")
# is reused.
COVER_SWATCHES = [
    ("Rust", "#954a1e"),
    ("Charcoal", "#2b2b2b"),
    ("Sand", "#d8c7a1"),
    ("Forest", "#3f5c46"),
    ("Indigo", "#33415c"),
    ("Blush", "#d98a86"),
    ("Ochre", "#c98f2b"),
]
swatch_inputs = ""
for i, (label, hexval) in enumerate(COVER_SWATCHES):
    swatch_id = f"colour-{label.lower()}"
    checked = " checked" if i == 0 else ""
    swatch_inputs += f"""
            <input type="radio" name="colour" id="{swatch_id}" value="{label}" class="sr-only chip-input"{checked}>
            <label class="swatch" for="{swatch_id}">
              <span class="swatch-dot" style="background:{hexval};"></span>
              <span class="swatch-name">{label}</span>
            </label>"""

inspiration_gallery = "".join([
    img_block("A person holding a beige patterned notebook with yellow and brown binding on a white background.",
               "work-21-beige-patterned-notebook-yellow.webp", "Design Your Own Book",
               source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/b72e3372-6327-4a98-9b2b-7dc7286228d6/Enperfeitas+Products+Images+Nov+24-083.jpg"),
    img_block("A person holding a closed, light green hardcover notebook with a green and white striped elastic band and a light green fabric cover against a plain white background.",
               "work-27-closed-light-green-hardcover.webp", "Design Your Own Book",
               source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/759af381-57b6-4b60-97ff-85d9bdf55e09/Enperfeitas+Products+Images+Nov+24-062.jpg"),
    img_block("Hand holding a yellow hardcover notebook with an orange elastic strap on a white surface.",
               "work-34-yellow-hardcover-notebook-orange.webp", "Design Your Own Book",
               source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/5896b93e-3793-45e5-99be-038b9bab8d84/Enperfeitas+Products+Images+Nov+24-038.jpg"),
])

body = f"""
{hero_cover("work-09-notebooks-flatlay.webp", "Design Your Own Book",
            "A handbound notebook, journal, or sketchbook, built around your choices, not picked off a shelf.",
            "Close-up of a hand holding two watercolor-designed personalised notebooks, with options for blank, dotted, or lined pages",
            "Design Your Own Book",
            source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1681115714668-LEMN4KP4RUSKI0CHAQ6H/Colors+-78.jpg?format=1000w")}

<section>
  <div class="wrap">
    <ol class="steps" style="max-width:640px;margin:0 auto;">
      <li><strong>Build your design.</strong> Pick a size, paper, and cover colour below. Add any extra requests in the notes.</li>
      <li><strong>Send it to the studio.</strong> One button turns your choices into an email, already written for you.</li>
      <li><strong>Get your quote.</strong> Suzete confirms materials, price, and timeline before anything is cut.</li>
    </ol>
  </div>
</section>

<section class="alt">
  <div class="wrap">
    <div class="builder-grid" id="book-builder">
      <div class="builder-options">

        <div class="option-group">
          <h3>Size &amp; format</h3>
          <p class="option-hint">Pocket-sized for a bag, A5 for a daily journal, or A4 for a sketchbook or guest book.</p>
          <div class="chip-row" role="radiogroup" aria-label="Size and format">
            <input type="radio" name="size" id="size-a6" value="Pocket (A6)" class="sr-only chip-input">
            <label class="chip" for="size-a6">Pocket (A6)</label>
            <input type="radio" name="size" id="size-a5" value="A5" class="sr-only chip-input">
            <label class="chip" for="size-a5">A5</label>
            <input type="radio" name="size" id="size-a4" value="A4" class="sr-only chip-input">
            <label class="chip" for="size-a4">A4</label>
            <input type="radio" name="size" id="size-other" value="Something else -- I'll describe it in the notes" class="sr-only chip-input">
            <label class="chip" for="size-other">Something else</label>
          </div>
        </div>

        <div class="option-group">
          <h3>Paper &amp; layout</h3>
          <p class="option-hint">What the inside pages should do.</p>
          <div class="chip-row" role="radiogroup" aria-label="Paper and layout">
            <input type="radio" name="paper" id="paper-blank" value="Blank" class="sr-only chip-input">
            <label class="chip" for="paper-blank">Blank</label>
            <input type="radio" name="paper" id="paper-ruled" value="Ruled" class="sr-only chip-input">
            <label class="chip" for="paper-ruled">Ruled</label>
            <input type="radio" name="paper" id="paper-dotted" value="Dotted" class="sr-only chip-input">
            <label class="chip" for="paper-dotted">Dotted</label>
            <input type="radio" name="paper" id="paper-squared" value="Squared" class="sr-only chip-input">
            <label class="chip" for="paper-squared">Squared</label>
            <input type="radio" name="paper" id="paper-mixed" value="Mixed / custom" class="sr-only chip-input">
            <label class="chip" for="paper-mixed">Mixed / custom</label>
          </div>
        </div>

        <div class="option-group">
          <h3>Cover colour</h3>
          <p class="option-hint">Shown as a guide. The exact leather, bookcloth, or paper is confirmed with you before anything is cut.</p>
          <div class="swatch-row" role="radiogroup" aria-label="Cover colour">{swatch_inputs}
          </div>
        </div>

        <div class="option-group">
          <label for="design-notes" class="option-hint" style="display:block;margin-bottom:8px;">Anything else? <span style="color:var(--muted);">Embossing, ribbons, a closure, a special occasion. All optional.</span></label>
          <textarea id="design-notes" class="design-notes" rows="3" placeholder="e.g. add my initials embossed on the cover, a red ribbon marker, it's a wedding gift..."></textarea>
        </div>

      </div>

      <aside class="builder-summary">
        <h3>Your design so far</h3>
        <dl class="summary-list">
          <div><dt>Size</dt><dd id="summary-size">Not chosen yet</dd></div>
          <div><dt>Paper</dt><dd id="summary-paper">Not chosen yet</dd></div>
          <div><dt>Cover colour</dt><dd id="summary-colour">Rust</dd></div>
        </dl>
        <p class="price"><em>Every book is quoted individually, based on size, materials, and any personalisation.</em><br><em>You'll see the full price before anything is made.</em></p>
        <a class="btn disabled" id="request-design-btn" href="mailto:info@enperfeitas.com?subject=Artisan%20Edition%20-%20Custom%20Book%20Design" aria-label="Request this design">Choose a size and paper first</a>
        <p class="form-note">This sends your choices to the studio by email. Nothing is booked or charged yet.</p>
        <p class="form-privacy">Your email address and choices are only used to answer you and quote for the book. <a href="privacy-policy.html">Privacy Policy</a></p>
      </aside>
    </div>
  </div>
</section>

<section>
  <div class="wrap">
    <h2 style="text-align:center;">For inspiration</h2>
    <p style="text-align:center;color:var(--muted);margin-top:-8px;">A few recent pieces from the studio. See more on <a href="latest-work.html">Latest Work</a>.</p>
    <div class="grid-3" style="margin-top:24px;">
      {inspiration_gallery}
    </div>
  </div>
</section>

<section class="alt">
  <div class="wrap" style="max-width:720px;">
    <h2 style="text-align:center;">Good to know</h2>
    <div class="faq-list">
      {accordion([
          ("How is pricing worked out?",
           "<p>Every book is quoted individually, based on size, materials, and any personalisation you've asked for. There's no fixed price list. You'll always see the full price before any work begins.</p>"),
          ("How long does it take?",
           "<p>Custom orders typically take 3 weeks to 2 months for creation and shipment, depending on complexity and the studio's schedule at the time.</p>"),
          ("What if I'm not sure about everything yet?",
           "<p>That's completely fine. Choose what you know and describe the rest in the notes. Suzete will talk it through with you before anything is finalised.</p>"),
          ("Can I see more examples first?",
           '<p>Browse recent pieces on <a href="latest-work.html">Latest Work</a>, or just <a href="mailto:info@enperfeitas.com">get in touch</a> and describe what you have in mind.</p>'),
      ])}
    </div>
  </div>
</section>

<script>
(function () {{
  var wrap = document.getElementById("book-builder");
  var btn = document.getElementById("request-design-btn");
  var notes = document.getElementById("design-notes");
  var summarySize = document.getElementById("summary-size");
  var summaryPaper = document.getElementById("summary-paper");
  var summaryColour = document.getElementById("summary-colour");
  var baseHref = "mailto:info@enperfeitas.com?subject=Artisan%20Edition%20-%20Custom%20Book%20Design";

  function selected(name) {{
    var el = wrap.querySelector('input[name="' + name + '"]:checked');
    return el ? el.value : "";
  }}

  function update() {{
    var size = selected("size");
    var paper = selected("paper");
    var colour = selected("colour");
    summarySize.textContent = size || "Not chosen yet";
    summaryPaper.textContent = paper || "Not chosen yet";
    summaryColour.textContent = colour || "Not chosen yet";

    if (size && paper && colour) {{
      var lines = [
        "Hi! I'd love to have this book made:",
        "",
        "Size/format: " + size,
        "Paper: " + paper,
        "Cover colour: " + colour
      ];
      if (notes.value.trim()) {{
        lines.push("Notes: " + notes.value.trim());
      }}
      lines.push("", "");
      btn.href = baseHref + "&body=" + encodeURIComponent(lines.join("\\n"));
      btn.textContent = "Send this design to the studio";
      btn.classList.remove("disabled");
    }} else {{
      btn.href = baseHref;
      btn.textContent = "Choose a size and paper first";
      btn.classList.add("disabled");
    }}
  }}

  wrap.addEventListener("change", update);
  notes.addEventListener("input", update);
  update();
}})();
</script>
"""
page("design-your-book.html", "Design Your Own Book | Enperfeitas Studio",
     "Build your own handbound notebook, journal, or sketchbook with Enperfeitas Studio -- choose a size, paper, and cover colour, then send your design straight to the studio for a personal quote.",
     body, active=None, robots="noindex, nofollow", body_class="hv-float", extra_css="home.css", extra_js="home.js")

# ---------------------------------------------------------------- PERSONALISE (onboarding journey)
# A guided, one-question-at-a-time journey for clients who want something made
# only for them: a notebook, an album or a box. It ends in a written brief,
# shown as a letter to Suzete, that is sent by email (this static site has no
# backend, same pattern as design-your-book.html and the contact form).
# Answers are kept in the visitor's own browser (localStorage) so they can
# come back and finish later. The page is noindex and not in the menu until
# Suzete is ready to link it.
#
# Ready for the wedding project: a link can open the journey with answers
# already chosen, e.g. personalise.html?make=album&moment=wedding&from=wedding
# ("from" is written into the brief so Suzete sees where the client came from).
#
# The "starting from" figures in PJ_GUIDE must match PRICES.md and the
# Bespoke Binding / Bespoke Boxes pages.
PJ_GUIDE = {
    "notebook": "Every notebook is quoted individually, based on size, materials and personal touches.",
    "album": "Wedding and family albums start from 3,300 kr. Each one is quoted individually.",
    "box": "Portfolios start from 1,600 kr, slipcases from 2,300 kr and clamshell boxes from 2,800 kr. Each one is quoted individually.",
}


def pj_chips(name, options, multi=False, hint=None):
    """A row of pill choices. options: list of labels (the label is also the value)."""
    kind = "checkbox" if multi else "radio"
    out = []
    for i, label in enumerate(options):
        oid = f"pj-{name}-{i}"
        # labels may contain entities (&rsquo;): the value is plain text, the label is shown as written
        out.append(f'<input type="{kind}" name="{name}" id="{oid}" value="{html.escape(html.unescape(label))}" class="sr-only chip-input">'
                   f'<label class="chip" for="{oid}">{label}</label>')
    hint_html = f'<p class="option-hint">{hint}</p>' if hint else ""
    return hint_html + '<div class="chip-row">' + "".join(out) + "</div>"


def pj_step(key, chapter, question, intro, inner, cls=""):
    intro_html = f'<p class="pj-intro">{intro}</p>' if intro else ""
    return f"""
    <div class="pj-step {cls}" data-step="{key}" data-chapter="{chapter}" hidden>
      <h2 class="pj-q" tabindex="-1">{question}</h2>
      {intro_html}
      {inner}
    </div>"""


def pj_make_card(value, title, desc, filename, alt):
    IMAGE_MANIFEST.append((filename, alt, "Personalise", ""))
    return f"""
        <input type="radio" name="make" id="pj-make-{value}" value="{value}" class="sr-only chip-input">
        <label class="pj-make" for="pj-make-{value}">
          <span class="pj-make-img"><img src="images/{filename}" alt="{alt}" loading="lazy"
                onerror="this.style.display='none';"></span>
          <span class="pj-make-body">
            <span class="pj-make-title">{title}</span>
            <span class="pj-make-desc">{desc}</span>
          </span>
        </label>"""


PJ_TOUCHES = [
    # (value, title, description, optional text field placeholder or None)
    ("Name or initials on the cover", "Name or initials on the cover",
     "Blind or foil stamped, small and quiet or proudly centred.", "Which name or initials?"),
    ("A meaningful date", "A meaningful date",
     "A wedding day, a birth, the year a story began.", "Which date?"),
    ("Endpapers marbled by hand", "Endpapers marbled by hand, just for this piece",
     "I marble a set of papers in your colours. No one else will have the same pattern.", None),
    ("Something of yours bound in", "Something of yours, bound in",
     "Fabric from a dress or a shirt, a letter, a pressed flower, a map.", "What would you like to include?"),
    ("A dedication page", "A dedication page",
     "A few words on the first page, for the person who opens it.", "The words, or an idea of them"),
    ("A ribbon or a closure", "A ribbon marker or a closure",
     "A ribbon to keep the place, a tie or a wrap to hold it closed.", None),
    ("Wrapped as a gift", "Wrapped as a gift, with a handwritten card",
     "Ready to give, nothing left for you to do.", "What should the card say?"),
]


def pj_touch(i, value, title, desc, placeholder):
    field = ""
    if placeholder:
        field = (f'<input type="text" class="pj-touch-field" name="touch-note-{i}" '
                 f'data-for="pj-touch-{i}" placeholder="{html.escape(placeholder)}" aria-label="{html.escape(placeholder)}">')
    return f"""
        <div class="pj-touch">
          <input type="checkbox" name="touches" id="pj-touch-{i}" value="{html.escape(value)}" class="sr-only chip-input">
          <label for="pj-touch-{i}">
            <span class="pj-tick" aria-hidden="true"></span>
            <span><span class="pj-touch-title">{title}</span><span class="pj-touch-desc">{desc}</span></span>
          </label>
          {field}
        </div>"""


pj_colours = ""
for i, (label, hexval) in enumerate(COVER_SWATCHES + [("Ivory", "#efe9dc"), ("Deep red", "#7a1f22")]):
    pj_colours += f"""
            <input type="checkbox" name="colours" id="pj-colour-{i}" value="{label}" class="sr-only chip-input">
            <label class="swatch" for="pj-colour-{i}">
              <span class="swatch-dot" style="background:{hexval};"></span>
              <span class="swatch-name">{label}</span>
            </label>"""

IMAGE_MANIFEST.append(("work-71-open-journal-colorful-marbled.webp", "Open journal with a marbled page and the words 'This journal belongs'", "Personalise", ""))

pj_steps = "".join([
    # ---- welcome
    f"""
    <div class="pj-step pj-welcome" data-step="welcome" data-chapter="" >
      <div class="pj-welcome-grid">
        <div class="pj-welcome-img">
          <img src="images/work-71-open-journal-colorful-marbled.webp" alt="Open journal with a marbled page and the words 'This journal belongs'"
               onerror="this.style.display='none';">
        </div>
        <div>
          <p class="pj-kicker">A personal commission</p>
          <h1 class="pj-title" tabindex="-1">Something made only for you</h1>
          <p>Every piece I make begins with a person: the one who will hold it, the moment it keeps, the hands it will one day be passed to.</p>
          <p>These few questions help me understand yours before we meet. There are no wrong answers, and anything you&rsquo;re not sure about yet, you can skip. We&rsquo;ll find it together.</p>
          <p class="pj-signature">Suzete</p>
          <ul class="pj-meta">
            <li>About five minutes</li>
            <li>Your answers stay on this device until you send them</li>
            <li>Nothing is booked or charged</li>
          </ul>
          <div class="pj-resume" id="pj-resume" hidden>
            <p>Welcome back. Your answers are still here.</p>
            <button type="button" class="btn" data-action="resume">Continue where I left off</button>
            <button type="button" class="pj-link" data-action="restart">Start again</button>
          </div>
          <button type="button" class="btn" id="pj-begin" data-action="next">Begin</button>
        </div>
      </div>
    </div>""",

    # ---- 1 what
    pj_step("make", "1 &middot; The piece", "What shall we make?",
            "Choose the one closest to what you imagine. You can tell me more in a moment.",
            '<div class="pj-make-grid">'
            + pj_make_card("notebook", "A notebook or journal",
                           "For writing, sketching, planning, remembering. Sized and papered for the way you work.",
                           "work-09-notebooks-flatlay.webp", "Two hand-bound notebooks held in a hand")
            + pj_make_card("album", "An album or guest book",
                           "For a wedding, a family, a first year, a journey. Made to hold photographs and words.",
                           "binding-heritage.webp", "A stack of four hand-bound books tied with a black ribbon")
            + pj_make_card("box", "A box or portfolio",
                           "For artwork, letters, keepsakes or a book that deserves a home of its own.",
                           "work-48-open-box-green-exterior.webp", "An open green box with a marbled lining, holding white books")
            + "</div>"),

    # ---- 2 moment
    pj_step("moment", "2 &middot; The moment", "Who is it for, and what does it mark?",
            None,
            '<div class="option-group"><h3>It&rsquo;s for</h3>'
            + pj_chips("for", ["Myself", "Someone I love", "The two of us", "My family", "My work"])
            + '</div><div class="option-group"><h3>The occasion</h3>'
            + pj_chips("moment", ["A wedding", "An anniversary", "A new baby", "A birthday", "In memory of someone",
                                  "A journey", "A new beginning", "Simply everyday life"])
            + '</div><div class="option-group"><label class="pj-label" for="pj-recipient">If it&rsquo;s a gift, who will receive it? <span class="pj-optional">Optional</span></label>'
            + '<input type="text" id="pj-recipient" name="recipient" class="pj-input" placeholder="e.g. my grandmother, Ana"></div>'),

    # ---- 3 story
    pj_step("story", "3 &middot; Your story", "Tell me about it",
            "The small details are often what make a piece. A favourite colour, a place, a phrase you always say, the feeling you want when it&rsquo;s first opened.",
            '<label class="sr-only" for="pj-story">Your story</label>'
            '<textarea id="pj-story" name="story" class="pj-input pj-story" rows="7" '
            'placeholder="Write as much or as little as you like."></textarea>'
            '<p class="pj-prompts" id="pj-prompts"></p>'),

    # ---- 4 shape (one block per piece; the script shows the right one)
    pj_step("shape", "4 &middot; Its shape", "The practical side",
            "Rough answers are perfect. I&rsquo;ll measure and suggest when we meet.",
            '<div class="pj-for" data-for="notebook">'
            + '<div class="option-group"><h3>What will it be used for?</h3>'
            + pj_chips("nb-use", ["Journal", "Sketchbook", "Planner", "Recipes", "Travel", "Notes for work", "A gift to be written in"], multi=True) + "</div>"
            + '<div class="option-group"><h3>Size</h3>'
            + pj_chips("nb-size", ["Pocket (A6)", "A5", "B5", "A4", "Square", "Not sure yet"]) + "</div>"
            + '<div class="option-group"><h3>Pages</h3>'
            + pj_chips("nb-paper", ["Blank", "Lined", "Dotted", "Grid", "Watercolour", "A mix"], multi=True) + "</div>"
            + '<div class="option-group"><h3>Binding</h3>'
            + pj_chips("nb-binding", ["Stitching visible on the spine", "Classic hardcover", "Soft and flexible", "Please suggest"]) + "</div>"
            + "</div>"
            + '<div class="pj-for" data-for="album">'
            + '<div class="option-group"><h3>What kind of album?</h3>'
            + pj_chips("al-kind", ["Wedding album", "Guest book", "Family album", "Baby&rsquo;s first year", "Travel memories", "Prints or artwork"]) + "</div>"
            + '<div class="option-group"><h3>How many photographs, roughly?</h3>'
            + pj_chips("al-photos", ["Fewer than 50", "50 to 150", "More than 150", "None, it&rsquo;s for writing", "Not sure yet"]) + "</div>"
            + '<div class="option-group"><h3>Who fills the pages?</h3>'
            + pj_chips("al-fill", ["I&rsquo;d like you to mount the photographs", "I&rsquo;ll add them myself", "Guests will write in it"]) + "</div>"
            + '<div class="option-group"><h3>Size</h3>'
            + pj_chips("al-size", ["Small, about 20 cm", "Medium, about 30 cm", "Large, 35 cm or more", "Not sure yet"]) + "</div>"
            + "</div>"
            + '<div class="pj-for" data-for="box">'
            + '<div class="option-group"><h3>What will it hold?</h3>'
            + pj_chips("bx-holds", ["Artwork or prints", "Photographs", "A book or a set of books", "Letters and keepsakes", "Wedding memories", "Something else"], multi=True) + "</div>"
            + '<div class="option-group"><h3>What kind of box?</h3>'
            + pj_chips("bx-kind", ["Portfolio", "Slipcase", "Clamshell box", "Keepsake box with a lid", "Please suggest"]) + "</div>"
            + '<div class="option-group"><h3>The size of what goes inside</h3><p class="option-hint">In centimetres, if you know it.</p>'
            + '<div class="pj-dims">'
            + '<label>Width<input type="number" min="0" step="0.5" name="bx-w" class="pj-input" inputmode="decimal"></label>'
            + '<label>Height<input type="number" min="0" step="0.5" name="bx-h" class="pj-input" inputmode="decimal"></label>'
            + '<label>Depth<input type="number" min="0" step="0.5" name="bx-d" class="pj-input" inputmode="decimal"></label>'
            + "</div></div></div>"),

    # ---- 5 feel
    pj_step("feel", "5 &middot; Its feel", "How should it feel in your hands?",
            None,
            '<div class="option-group"><h3>Choose up to two words</h3>'
            + pj_chips("mood", ["Quiet and timeless", "Warm and earthy", "Bright and joyful", "Soft and romantic", "Bold and graphic", "Natural and raw"], multi=True)
            + '</div><div class="option-group"><h3>Materials you&rsquo;re drawn to</h3>'
            + pj_chips("materials", ["Bookcloth", "Leather", "Linen and textiles", "Hand-marbled paper", "Fabric of my own", "I trust you to choose"], multi=True,
                       hint="I&rsquo;ll bring samples for you to touch before anything is decided.")
            + '</div><div class="option-group"><h3>Colours you love</h3><p class="option-hint">Pick any that feel right. They&rsquo;re a starting point, not a decision.</p>'
            + f'<div class="swatch-row">{pj_colours}</div>'
            + '<label class="pj-label" for="pj-avoid" style="margin-top:22px;">Any colour you&rsquo;d rather avoid? <span class="pj-optional">Optional</span></label>'
            + '<input type="text" id="pj-avoid" name="avoid" class="pj-input"></div>'),

    # ---- 6 touches
    pj_step("touches", "6 &middot; Personal touches", "The details that make it yours",
            "Choose as many as you like, or none at all.",
            '<div class="pj-touches">' + "".join(pj_touch(i, *t) for i, t in enumerate(PJ_TOUCHES)) + "</div>"),

    # ---- 7 timing
    pj_step("timing", "7 &middot; Time and care", "When would you like to hold it?",
            "A commission usually takes three weeks to two months, depending on the piece and the studio&rsquo;s calendar.",
            '<div class="option-group"><label class="pj-label" for="pj-date">The date it&rsquo;s needed by</label>'
            '<input type="date" id="pj-date" name="date" class="pj-input pj-date">'
            '<p class="pj-note" id="pj-date-note" hidden>That&rsquo;s soon. Tell me anyway, and I&rsquo;ll let you know honestly what&rsquo;s possible.</p>'
            + pj_chips("nodate", ["No fixed date, take the time it needs"], multi=True)
            + '</div><div class="option-group"><h3>Do you have a budget in mind?</h3>'
            + pj_chips("budget", ["Up to 2,000 kr", "2,000 to 4,000 kr", "4,000 to 7,000 kr", "Above 7,000 kr", "I&rsquo;d like your guidance"],
                       hint="It helps me suggest the right materials. It stays between us.")
            + '</div><div class="option-group"><h3>How would you like to meet?</h3>'
            + pj_chips("meet", ["In the studio in V&auml;llingby", "By video call", "By email is fine"])
            + '</div><div class="option-group"><h3>In which language?</h3>'
            + pj_chips("lang", ["English", "Svenska", "Portugu&ecirc;s"]) + "</div>"),

    # ---- 8 you
    pj_step("you", "8 &middot; About you", "And finally, who are you?",
            "So I can write back to you personally.",
            '<div class="pj-fields">'
            '<label class="pj-label">First name <span class="req">(required)</span><input type="text" name="first" class="pj-input" autocomplete="given-name" required></label>'
            '<label class="pj-label">Last name<input type="text" name="last" class="pj-input" autocomplete="family-name"></label>'
            '<label class="pj-label pj-wide">Email <span class="req">(required)</span><input type="email" name="email" class="pj-input" autocomplete="email" required></label>'
            '<label class="pj-label pj-wide">Phone <span class="pj-optional">Optional</span><input type="tel" name="phone" class="pj-input" autocomplete="tel"></label>'
            '<label class="pj-label pj-wide">How did you find the studio? <span class="pj-optional">Optional</span><input type="text" name="found" class="pj-input"></label>'
            "</div>"
            '<p class="form-privacy">I only use these details to answer you and plan your piece. Nothing is sent until you send the email yourself on the next step. <a href="privacy-policy.html">Privacy Policy</a></p>'
            '<p class="pj-note" id="pj-you-note" hidden>Please add your first name and an email address I can reply to.</p>'),

    # ---- brief
    f"""
    <div class="pj-step" data-step="brief" data-chapter="Your brief" hidden>
      <h2 class="pj-q" tabindex="-1">Here is what you&rsquo;ve told me</h2>
      <p class="pj-intro">Read it through, change anything with the Back button, and send it when it feels right.</p>
      <article class="pj-letter" id="pj-letter" aria-live="polite"></article>
      <p class="pj-guide" id="pj-guide"></p>
      <div class="pj-send">
        <a class="btn pj-primary" id="pj-send" href="mailto:info@enperfeitas.com">Send my brief to Suzete</a>
        <button type="button" class="pj-link" id="pj-copy">Copy the text instead</button>
      </div>
      <p class="form-note pj-small">This opens your own email with the brief already written. If nothing opens, copy the text and send it to <a href="mailto:info@enperfeitas.com">info@enperfeitas.com</a>.</p>

      <div class="pj-next">
        <h3>What happens next</h3>
        <ol class="pj-next-list">
          <li><strong>I read your brief myself</strong> and write back to you personally.</li>
          <li><strong>We meet</strong>, in the studio or by video, and you get to touch the papers, cloths and leathers.</li>
          <li><strong>A design proposal and a quote</strong>, with nothing decided until you&rsquo;re happy. A 50% deposit begins the work.</li>
          <li><strong>I make it by hand</strong>, and send you photographs along the way.</li>
          <li><strong>It comes home to you</strong>, wrapped and ready to be kept.</li>
        </ol>
        <p class="pj-small">More about commissions on <a href="collectibles.html">Made for You</a>.</p>
      </div>
    </div>""",
])

body = f"""
<section class="pj-section">
  <div class="wrap pj-wrap">
    <div class="pj-progress" id="pj-progress" hidden>
      <span class="pj-progress-label" id="pj-progress-label"></span>
      <span class="pj-progress-track"><span class="pj-progress-bar" id="pj-progress-bar"></span></span>
    </div>
    <form id="pj" class="pj" novalidate data-guide='{html.escape(json.dumps(PJ_GUIDE), quote=True)}'>
      {pj_steps}
      <div class="pj-nav" id="pj-nav" hidden>
        <button type="button" class="pj-link pj-back" data-action="back">&larr; Back</button>
        <span class="pj-nav-right">
          <button type="button" class="pj-link" data-action="skip" id="pj-skip">Skip for now</button>
          <button type="button" class="btn" data-action="next" id="pj-next">Continue</button>
        </span>
      </div>
    </form>
  </div>
</section>
"""
page("personalise.html", "Personalise | A Commission Made for You | Enperfeitas Studio",
     "Begin a personal commission with Enperfeitas Studio: a handbound notebook, album or box made only for you, in Stockholm.",
     body, active="collectibles.html", robots="noindex, nofollow", extra_css="personalise.css", extra_js="personalise.js")

# ---------------------------------------------------------------- LATEST WORK
gallery_labels = [
    ("Close-up of a traditional woven backgammon set with white game pieces, red and brown decorative elements, and a yellow border.", "work-13-close-traditional-woven-backgammon.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/e46c4b9c-861d-470c-8b77-fe694b1de18f/Enperfeitas+Products+Images+Nov+24-114.jpg"),
    ("Close-up of a book with a yellow cover and stick-on tabs marking several pages.", "work-14-close-book-yellow-cover.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/cc83dba1-3625-4058-acfb-2de3472f1415/Enperfeitas+Products+Images+Nov+24-115.jpg"),
    ("Close-up of a pink book with a leather spine and a decorative leather strap on the spine.", "work-15-close-pink-book-leather.webp", ""),
    ("A hand holding an open book with marbled paper pages featuring colorful, swirling patterns in pastel shades of yellow, blue, green, pink, and white.", "work-01-marbled-pages.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/4227a600-b32b-4323-a750-bae60c1ad38c/Enperfeitas+Products+Images+Nov+24-110.jpg?format=1000w"),
    ("Close-up of the top corner of a blue hardcover book, showing the book's spine and cover with a blue fabric cover and a black tape reinforcement on the inner corner.", "work-16-close-top-corner-blue.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/d79e17f4-6b83-41fd-b960-f7f164e1a99b/Enperfeitas+Products+Images+Nov+24-103.jpg"),
    ("Open book with marbled paper pattern pages, held by person with dark skin, against a white background.", "work-17-open-book-marbled-paper.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/6db40472-d295-4f5b-bb88-63be612ef121/Enperfeitas+Products+Images+Nov+24-104.jpg"),
    ("Open book with marbled green and orange pages held by a person's hand, against a white background.", "work-18-open-book-marbled-green.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/8c88d450-a9b9-442f-a6c3-25f6f918bfb3/Enperfeitas+Products+Images+Nov+24-098.jpg"),
    ("Person holding a book with a yellow cover, showing the spine and edges of the pages.", "work-19-book-yellow-cover-showing.webp", ""),
    ("A person holding a hardcover yellow notebook with a textured cover and two brown loops on the spine.", "work-20-hardcover-yellow-notebook-textured.webp", ""),
    ("A person holding a beige patterned notebook with yellow and brown binding on a white background.", "work-21-beige-patterned-notebook-yellow.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/b72e3372-6327-4a98-9b2b-7dc7286228d6/Enperfeitas+Products+Images+Nov+24-083.jpg"),
    ("A person holding an open book with marbled paper inside, displaying swirling patterns of pastel colors including pink, yellow, blue, and white.", "work-22-open-book-marbled-paper.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/d8d4df8c-7c44-477c-a5b6-e5dbce93d070/Enperfeitas+Products+Images+Nov+24-089.jpg"),
    ("Close-up of a corner of a beige fabric-covered chair with a leather and wood decorative top edge in yellow and brown.", "work-23-close-corner-beige-fabric.webp", ""),
    ("Person holding a patterned book with a yellow, brown, and striped spine against a plain white background.", "work-24-patterned-book-yellow-brown.webp", ""),
    ("A hand holding a hardcover book with a fabric cover featuring a botanical design and an embroidered oval shape on the front.", "work-25-hardcover-book-fabric-cover.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/6268785e-bfb0-4aa3-8146-b8d680308a43/Enperfeitas+Products+Images+Nov+24-074.jpg"),
    ("Hand holding a fabric-covered book with embroidered abstract art on the cover, white pages, and a textured spine.", "work-26-fabric-covered-book-embroidered.webp", ""),
    ("A person holding a closed, light green hardcover notebook with a green and white striped elastic band and a light green fabric cover against a plain white background.", "work-27-closed-light-green-hardcover.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/759af381-57b6-4b60-97ff-85d9bdf55e09/Enperfeitas+Products+Images+Nov+24-062.jpg"),
    ("A person holding an open notebook with marbled paper pages in shades of green, yellow, and white.", "work-28-open-notebook-marbled-paper.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/7f4b67ca-3d55-4992-98b4-4978b4a036f1/Enperfeitas+Products+Images+Nov+24-063.jpg"),
    ("A person holding a light green notebook with a green and white elastic strap, on a white background.", "work-29-light-green-notebook-green.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/e8341d4e-a03c-4874-af9d-5874fa764703/Enperfeitas+Products+Images+Nov+24-067.jpg"),
    ("Hands holding a closed notebook with a brown cover, wrapped with a braided yellow and black cord, on a white surface.", "work-02-braided-cord-notebook.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/f4a1d3d6-e4bc-472d-8168-f0849aa54048/Enperfeitas+Products+Images+Nov+24-060.jpg?format=1000w"),
    ("Hands wrapping a red hardcover book with a colorful braided bookmark on a white surface.", "work-30-wrapping-red-hardcover-book.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/402a7b96-a8ac-49e7-bf26-ab531675ac9e/Enperfeitas+Products+Images+Nov+24-052.jpg"),
    ("A closed pink hardcover book with a braided red and green ribbon bookmark on a white background.", "work-31-closed-pink-hardcover-book.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/8622d519-b982-49b3-8bc9-ecd982dc2471/Enperfeitas+Products+Images+Nov+24-050.jpg"),
    ("Open book with marbled paper pages and a red cover, being held by a hand, against a white background.", "work-32-open-book-marbled-paper.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/4a8263cd-f158-4905-98f5-c9606d205b82/Enperfeitas+Products+Images+Nov+24-048.jpg"),
    ("Hands holding a closed red journal with a colorful elastic band wrapped around it, on a white background.", "work-33-closed-red-journal-colorful.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/527c826d-0e13-4cb7-92d8-70ad14731b1a/Enperfeitas+Products+Images+Nov+24-051.jpg"),
    ("A hand holding a brown cork-covered notebook or journal with a yellow and white bookmark ribbon.", "work-03-cork-notebook.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/b96cf808-df75-4d9e-8a15-f4bdb16c1fce/Enperfeitas+Products+Images+Nov+24-041.jpg?format=1000w"),
    ("Hand holding a yellow hardcover notebook with an orange elastic strap on a white surface.", "work-34-yellow-hardcover-notebook-orange.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/5896b93e-3793-45e5-99be-038b9bab8d84/Enperfeitas+Products+Images+Nov+24-038.jpg"),
    ("Person holding an open book with marbled green and pink pages against a white background.", "work-35-open-book-marbled-green.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1db61359-9841-43e0-b421-aedf7a1cd812/Enperfeitas+Products+Images+Nov+24-036.jpg"),
    ("A closed gray fabric-textured notebook with a red, gray, and white striped elastic band and matching bookmark on a white background.", "work-36-closed-gray-fabric-textured.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/9b80630d-329c-4ea1-8740-cf9702daa23c/Enperfeitas+Products+Images+Nov+24-025.jpg"),
    ("A yellow hardcover book with a white and yellow braided string attached, resting on a white surface.", "work-37-yellow-hardcover-book-white.webp", ""),
    ("A person holding an open notebook with a marbled paper cover featuring yellow, purple, and white swirls and splashes.", "work-38-open-notebook-marbled-paper.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/03d7fd27-1597-4063-8233-c856912ec8b0/Enperfeitas+Products+Images+Nov+24-028.jpg"),
    ("A pair of hands tying a yellow and white braided cord around an orange notebook with a yellow cover on a white surface.", "work-39-pair-tying-yellow-white.webp", ""),
    ("Close-up of a yellow fabric notebook with a yellow and white braided bookmark resting on it, on a white surface.", "work-40-close-yellow-fabric-notebook.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/46357b3b-3458-4feb-b454-904a91ee7d6b/Enperfeitas+Products+Images+Nov+24-031.jpg"),
    ("Close-up of a blue hardcover notebook with the embossed word 'Notes' on the cover, held in a person's hand with a braided strap visible on the right side.", "work-41-close-blue-hardcover-notebook.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/f0ddecf8-e0cb-4007-87f0-312c76dfb7c7/Enperfeitas+Products+Images+Nov+24-016.jpg"),
    ("Person holding a gray fabric wallet with a red and black seam on a plain white background.", "work-42-gray-fabric-wallet-red.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/315370fa-e1ed-40c0-a04b-a01abb5bea61/Enperfeitas+Products+Images+Nov+24-006.jpg"),
    ("Person holding a gray fabric-covered notebook with a braided elastic closure.", "work-43-gray-fabric-covered-notebook.webp", ""),
    ("Person holding a box of several fabric swatches or sample strips.", "boxes-slipcases-detail.webp", ""),
    ("Person holding colorful marbled paper samples at a desk.", "work-44-colorful-marbled-paper-samples.webp", ""),
    ("Brown hardcover book with cream pages on a table, with stacked books in the background.", "binding-fine.webp", ""),
    ("Stack of wrapped gifts and notebooks on a beige table with a person in the background.", "binding-heritage.webp", ""),
    ("Fabric bag with floral print and tie closure", "work-45-fabric-bag-floral-print.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/58fa4030-80dc-45b2-a5b6-8d185a7ee6d0/IMG_9338.jpg"),
    ("Open blank notebook with white pages on a white surface, someone turning the page with their right hand.", "work-46-open-blank-notebook-white.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/4cf69e7d-3af1-4908-aea5-1d4f40bdbf1d/IMG_9350.jpg"),
    ("A person's hand with a wedding ring reaching out from behind an orange gift box on a beige surface.", "work-47-persons-wedding-ring-reaching.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/4a704878-b851-4d3c-a081-46a5769e85c7/IMG_9098.jpg"),
    ("An open box with a green exterior and marbled interior, containing a pile of white books with gold edges. A person's hands are seen closing the box.", "work-48-open-box-green-exterior.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/d070daa4-35c6-48cb-b66f-88800b8dee60/IMG_8939.jpg"),
    ("Open desk organizer with a red notepad, a brown notebook, and a black ribbon on a beige table.", "work-05-desk-organizer.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/65fd3ca3-dc1c-4d9d-b238-f5f7fabfa795/IMG_9106.jpg?format=1000w"),
    ("Person with dark skin wearing a mustard-colored shirt, holding a cardboard band, placing it on a closed book or notebook on a table.", "work-49-dark-skin-wearing-mustard.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/c57c1cfd-ea55-424a-96ec-bb504a6a61b9/IMG_9062.jpg"),
    ("A person's hand with rings on fingers resting on a table among several notebooks and books.", "work-50-persons-rings-fingers-resting.webp", ""),
    ("Open green fabric box with a marble-patterned interior and white books with gold ribbons inside.", "work-51-open-green-fabric-box.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/963cc4da-bb27-4001-8c40-eb9447bb5f37/IMG_9325.jpg"),
    ("Close-up of a colorful, abstract-patterned fabric folder with a green paper pocket and a brown fabric strap on a white background.", "work-52-close-colorful-abstract-patterned.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/86881393-d419-48d1-a837-64e5dda57fe4/IMG_9360.jpg"),
    ("Close-up of a fabric-covered object with floral pattern and a vertical strip with decorative elements, including threads, beads, and small fabric pieces.", "work-08-embroidered-cover.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/7a817581-27aa-4d7e-bb02-8f24c10fd8a0/Enperfeitas++Portfolio-27.jpg?format=1000w"),
    ("Close-up of a brown fabric-bound notebook with a white page corner visible, on a white surface.", "work-53-close-brown-fabric-bound.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/0a40c041-20eb-4843-af66-e3b9c20784a8/IMG_9347.jpg"),
    ("A person holding a thick book with a decorative cover and embedded built-in white sticks with colorful ties along the side.", "work-54-thick-book-decorative-cover.webp", ""),
    ("Red gift box with a matching notebook and an empty red square frame inside it.", "work-55-red-gift-box-matching.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/610f8460-18f9-4921-87d2-78afeaa25335/IMG_9397.jpg"),
    ("A red fabric notebook with a green ribbon tied in a bow on the upper right corner, placed on a white surface.", "work-56-red-fabric-notebook-green.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/358a2090-a45c-4b1a-a8af-be90741acbbe/IMG_9357.jpg"),
    ("Close-up of a table with a marble-like top in pink, orange, and mint green swirl pattern and a light green fabric border.", "work-57-close-table-marble-like.webp", ""),
    ("Open empty green box with textured exterior and marbled interior design.", "work-04-gift-box.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/99a102ac-3308-4f8a-b4aa-d48f5872409f/IMG_9331.jpg?format=1000w"),
    ("A stack of three books with decorative covers, placed on a green surface.", "work-11-book-stack.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/5021885d-6634-4ade-88b9-db7192f8d280/Enperfeitas++Portfolio-25.jpg?format=1000w"),
    ("Closed light green fabric-covered notebook with gold binding on a white background.", "work-58-closed-light-green-fabric.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/a2ae7af0-690b-4220-b376-70b4b12f4ddb/IMG_9342.jpg"),
    ("Close-up of a box spring with a zipper revealing neatly organized bed slats and decorative ropes inside.", "work-59-close-box-spring-zipper.webp", ""),
    ("Stacked books with plaid fabric covers on a blue background.", "work-60-stacked-books-plaid-fabric.webp", ""),
    ("Three stacked fabric-covered notebooks with colorful floral and plaid patterns on a grey surface.", "work-61-three-stacked-fabric-covered.webp", ""),
    ("Open book with marbled green and purple pages, held by a person's hand.", "work-62-open-book-marbled-green.webp", ""),
    ("A collection of Japanese folding fans with different designs and colors in a box, with craft tools and materials on the table in front.", "work-06-folding-fans.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/0b75b620-ab1b-44ee-8137-945011f0f1ae/Enperfeitas++Portfolio-18.jpg?format=1000w"),
    ("A person holding an open marbled paper book with colorful swirling patterns of green, orange, and white on a plain white background.", "work-63-open-marbled-paper-book.webp", ""),
    ("A row of orange and patterned notebooks on a shelf.", "work-12-notebook-shelf.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/60d2a1a0-3233-4204-9f1d-502c739571e4/Enperfeitas++Portfolio-17.jpg?format=1000w"),
    ("Close-up of a decorative floral fabric-covered book with embroidered details visible on the spine.", "work-64-close-decorative-floral-fabric.webp", ""),
    ("Hand holding a blank, textured, brown cork-covered book or notebook against a plain white background.", "work-65-blank-textured-brown-cork.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1720587996696-VLT6EZKA1NP7ULPXXHH4/IMG_9234.jpg"),
    ("A closed, tan hardcover notebook with purple stitching on a white background.", "work-66-closed-tan-hardcover-notebook.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1720587787964-33K6S42G9CE3M6E9WUE1/IMG_9241.jpg"),
    ("Open journal with a colorful marbled page on the left and a blank page on the right, with a hand holding the bottom corner.", "work-67-open-journal-colorful-marbled.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1720587790071-0IKOB5K9U4GKSN0Q5J6W/IMG_9244.jpg"),
    ("Person holding a tan hardcover book with red stitching along the spine against a white background.", "work-68-tan-hardcover-book-red.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1720587677119-936KYEGYS0X21X5945OU/IMG_9248.jpg"),
    ("A person holding a closed yellow hardcover book with a textured surface and visible binding on the left edge.", "work-69-closed-yellow-hardcover-book.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1720587370202-ZZWRHL60PXZMMPVRITZO/IMG_9254.jpg"),
    ("Open journal with marbled blue, green, pink, yellow, and orange splash pattern on the inside cover, held by a person with light gray nail polish.", "work-70-open-journal-marbled-blue.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1720587366837-GPWMG0ZJCWB358BDKMZO/IMG_9258.jpg"),
    ("Open journal with colorful marbled page on the left and blank right page with text 'This journal belongs'", "work-71-open-journal-colorful-marbled.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1720586657814-HSLC6L6HLVUXS3521DFI/IMG_9264.jpg"),
    ("A person's hand holding a colorful marble-patterned 12-month planner.", "work-72-persons-colorful-marble-patterned.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1720457433316-IPGK3U1PZOYSIU8B1CEN/IMG_9219.jpg"),
    ("A Marbled Notebook with bright swirling colors of yellow, pink, blue, and white on a white background.", "work-73-marbled-notebook-bright-swirling.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1720457101429-LUZ1YW068SY2JNODA7ZR/IMG_9227.jpg"),
    ("A hand holding a floral-patterned fabric folder or notebook with small pink, orange, purple, and green flowers on a white background.", "work-74-floral-patterned-fabric-folder.webp", ""),
    ("Hand holding a white gift box with a gray botanical design on a plain white background.", "work-75-white-gift-box-gray.webp", ""),
    ("A hand holding a closed hardcover book with a brown striped cover against a plain white background.", "work-76-closed-hardcover-book-brown.webp", ""),
    ("Two sheets of marbled paper with swirling patterns in yellow, blue, red, and white.", "work-10-marbled-sheets.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1701085614580-MES44X5GZNBCCN5HN5TC/09.png?format=1000w"),
    ("Two pastel-colored notebooks with marbled pattern covers in pink, mint green, and white, wrapped with transparent bands that feature the brand name 'Empreelitas'.", "work-77-two-pastel-colored-notebooks.webp", ""),
    ("Two pastel-colored marble-patterned notebooks, one in light blue and the other in pink, with the brand name 'Emperletas' on the covers.", "work-78-two-pastel-colored-marble.webp", ""),
    ("Two marbled notebooks with pastel colors and floral patterns, wrapped with translucent band labels that read 'Emperentas.'", "work-79-two-marbled-notebooks-pastel.webp", ""),
    ("Two marbled soap bars with red, green, and white patterns, sealed with a translucent label showing a brand name and instructions.", "work-80-two-marbled-soap-bars.webp", ""),
    ("Marbled notebooks in yellow, red, white, and green colors with a translucent band labeled \"Emperreitas.\"", "work-81-marbled-notebooks-yellow-red.webp", ""),
    ("Two marbled handmade notebooks in colorful covers, one with blue and red swirls, and the other with yellow and orange swirls, each wrapped with a transparent band labeled 'Las Empreñetas'.", "work-82-two-marbled-handmade-notebooks.webp", ""),
    ("Close-up of a brown leather-bound book with white stitching on the spine, resting on a beige surface.", "work-83-close-brown-leather-bound.webp", ""),
    ("Open notebook with blank white pages and a tropical leaf pattern on the cover, resting on a beige surface.", "work-84-open-notebook-blank-white.webp", ""),
    ("A black spiral-bound notebook with a black elastic band laced with white stitches, resting on a beige surface.", "work-07-hardcover-journal.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1681112659146-M8NKJFYF0F97I3C0H25I/Enperfeitas+Book-16.jpg?format=1000w"),
    ("A brown notebook with white decorative lines and X's on the spine, lying on a beige surface.", "work-85-brown-notebook-white-decorative.webp", ""),
    ("Open journal with a floral patterned cover and blank white pages", "work-86-open-journal-floral-patterned.webp", ""),
    ("A hardcover book with a floral patterned cover, showing the side and spine with visible stitching and a roll of tape in the background.", "work-87-hardcover-book-floral-patterned.webp", ""),
    ("Close-up of a hand holding two watercolor-designed notebooks with the brand name 'Emperletas' on the covers. The notebooks are labeled as handcrafted personalized notebooks, with options for blank, dotted, or lined pages checked off.", "work-09-notebooks-flatlay.webp", "https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/1681115714668-LEMN4KP4RUSKI0CHAQ6H/Colors+-78.jpg?format=1000w"),
    ("Two handcrafted personalized notebooks with orange-yellow abstract covers and white labels that read \"Emperjetas.\" The labels include options for blank, dotted, and lined pages, with the blank option checked.", "work-88-two-handcrafted-personalized-notebooks.webp", ""),
    ("Two colorful, pastel-colored notebooks with a checkered pattern, held by a person with a ring on their finger, against a light green background.", "work-89-two-colorful-pastel-colored.webp", ""),
    ("Two colorful notebooks with a rainbow-colored cover, held in a person's hand. The notebooks feature the brand name 'Emprejetas' and are labeled as handcrafted personalized notebooks, with options for blank, dotted, or lined pages.", "work-90-two-colorful-notebooks-rainbow.webp", ""),
    ("Two colorful notebooks with a label that reads \"Empeignetas Handcrafted Personalized Notebooks\" held by a hand against a light blue background.", "work-91-two-colorful-notebooks-label.webp", ""),
    ("Close-up of two colorful, handcrafted personalized notebooks with abstract artwork on the covers, one being held by a person's hand.", "work-92-close-two-colorful-handcrafted.webp", ""),
    ("A hand holding two colorful, folded notebooks with a label that reads 'Enjepetlas Handcrafted Personalized Notebooks' and options for blank, dotted, or lined pages.", "work-93-two-colorful-folded-notebooks.webp", ""),
    ("A packaged notebook with a colorful abstract cover design and a translucent band with the brand name 'Snerquetas' printed on it, placed on a light blue surface.", "work-94-packaged-notebook-colorful-abstract.webp", ""),
    ("Colorful notebook with abstract pastel cover and transparent band with handwritten-style text and checkboxes on a light teal background.", "work-95-colorful-notebook-abstract-pastel.webp", ""),
]
gallery_items = "".join(img_block(label, fname, "Latest Work", small=True, source=src) for label, fname, src in gallery_labels)

body = f"""
<section class="page-header wrap">
  <h1>Latest Work</h1>
  <p>Recent pieces from the studio: notebooks and journals, marbled papers, boxes, and one-of-a-kind editions.</p>
</section>

<section>
  <div class="wrap gallery">
    {gallery_items}
  </div>
  <p class="wrap" style="margin-top:24px;color:var(--muted);">See more on <a href="https://www.instagram.com/enperfeitas" target="_blank" rel="noopener">Instagram @enperfeitas</a>.</p>
</section>
"""
page("latest-work.html", "Latest Work | Enperfeitas Studio",
     "A gallery of recent handbound notebooks, marbled papers, boxes, and editions from Enperfeitas Studio.",
     body, active="latest-work.html")

# ---------------------------------------------------------------- SHOP
#
# Each product's "stripe_link" starts empty. Buy buttons fall back to a
# pre-filled mailto until a real Stripe Payment Link is pasted in here, 
# same self-healing pattern as the placeholder images. See
# STRIPE-SHOP-SETUP.md (written alongside IMAGE-MANIFEST.md below) for the
# step-by-step on creating each link and activating/deactivating a "sale day"
# with zero code changes.
#
# SHOP_PAUSED: kill-switch from when every link was on the wrong Stripe
# account. Correct-account links are wired in below, so this is back to
# False -- flip it to True again instantly if something goes wrong.
SHOP_PAUSED = False

PRODUCTS = [
    {
        "slug": "punching-cradle",
        "name": "Punching Cradle",
        "price": "550 kr",
        "digital": False,
        "desc": "A precision punching cradle for flawless, aligned holes across your signatures, built from durable, high-quality MDF.",
        "image": "shop-punching-cradle.webp",
        "source": "http://static1.squarespace.com/static/6287cba0410c800d0ff1f2b2/6288d8c4ef40836604a51764/65f6b142547e01097c172ce2/1787880550863/Enperfeitas+Punching+Cradle+v1+02.png?format=1500w",
        "stripe_link": "https://buy.stripe.com/3cI5kDfoqfMefDmdXj14400",
    },
    {
        "slug": "spacers",
        "name": "Bookbinding Spacers (Acrylic)",
        "price": "From 75 kr",
        "digital": False,
        "desc": "Precision acrylic spacers for perfectly even cover edges, every time. Available in 7mm, 10mm, 15mm, 20mm, 25mm, a 90&deg; L-shape, or the complete set of 6 (25cm long).",
        "image": "shop-spacers.webp",
        "source": "http://static1.squarespace.com/static/6287cba0410c800d0ff1f2b2/6288d8c4ef40836604a51764/65f6a2cb76d8e45fc30100bc/1787880548795/IMG_8818.jpg?format=1500w",
        "stripe_link": "https://buy.stripe.com/28E28rccecA2dvef1n14401",
        # One Payment Link per size is the plan (Stripe Payment Links can't
        # show a price-changing dropdown on their own -- see
        # STRIPE-SHOP-SETUP.md). Until each size has its own link, picking
        # it falls back to a mailto prefilled with that size, so nothing is
        # ever a dead end -- see shop_card().
        "variant_options": [
            # One link for a single spacer: the size (7, 10, 15, 20, 25mm or
            # the 90 degree L-shape) is chosen in a dropdown inside Stripe's own
            # checkout, since every single spacer costs the same.
            {"label": "Single spacer (choose the size at checkout)", "stripe_link": "https://buy.stripe.com/28E28rccecA2dvef1n14401"},
            {"label": "Complete set of 6", "stripe_link": "https://buy.stripe.com/cNidR92BEbvYezi3iF1440f"},
        ],
    },
    {
        "slug": "corner-jig",
        "name": "Corner Cutting Jig",
        "price": "From 90 kr",
        "digital": False,
        "desc": "A 3D-printed mitring tool for precise 45&deg; cuts on cover turn-ins. Available in 2mm, 2.5mm, 3mm, or all three sizes.",
        "image": "shop-corner-jig.webp",
        "source": "http://static1.squarespace.com/static/6287cba0410c800d0ff1f2b2/6288d8c4ef40836604a51764/63e9328ae785253f65371480/1676227224944/Enperfeitas+Starting+Kit-4.jpg?format=1500w",
        "stripe_link": "https://buy.stripe.com/aFa5kD2BE0Rkcra4mJ14407",
        "variant_options": [
            # One link for a single jig: 2mm, 2.5mm or 3mm is chosen in a dropdown
            # inside Stripe's own checkout, since every single jig costs the same.
            {"label": "Single jig (choose the size at checkout)", "stripe_link": "https://buy.stripe.com/aFa5kD2BE0Rkcra4mJ14407"},
            {"label": "All three sizes", "stripe_link": "https://buy.stripe.com/28E6oH3FI1Vo9eYcTf1440a"},
        ],
    },
    {
        "slug": "tutorial-punching-cradle",
        "name": "Punching Cradle Tutorial (DIY)",
        "price": "90 kr",
        "digital": True,
        "desc": "Step-by-step video instructions for building your own punching cradle, for perfectly aligned holes across your signatures.",
        "image": "shop-tutorial-punching-cradle.webp",
        "source": "http://static1.squarespace.com/static/6287cba0410c800d0ff1f2b2/6288d8c4ef40836604a51764/65e198acea42fc43daa492b9/1787877129677/__Product+thumbnail+cradle.jpg?format=1500w",
        "stripe_link": "https://buy.stripe.com/3cI3cv6RU8jM4YIdXj1440b",
        "file_ext": "pdf",
    },
    {
        "slug": "tutorial-bookcloth",
        "name": "Bookcloth Tutorial (DIY)",
        "price": "90 kr",
        "digital": True,
        "desc": "Turn leftover fabric into your own bookcloth, with clear, illustrated steps, an easy, sustainable way to personalize a cover.",
        "image": "shop-tutorial-bookcloth.webp",
        "source": "http://static1.squarespace.com/static/6287cba0410c800d0ff1f2b2/6288d8c4ef40836604a51764/666ffb1092879a0ec2ae596b/1787894394543/__Product+thumbnail+cradle+bookcloth.jpg?format=1500w",
        "stripe_link": "https://buy.stripe.com/8x24gzekm43w4YI06t1440c",
        "file_ext": "pdf",
    },
    {
        "slug": "tutorial-concertina",
        "name": "Concertina (Accordion) Bookbinding Tutorial",
        "price": "90 kr",
        "digital": True,
        "desc": "Clear, illustrated steps for assembling your own concertina book, a versatile structure for displaying art, photos, or sketches.",
        "image": "shop-tutorial-concertina.webp",
        "source": "http://static1.squarespace.com/static/6287cba0410c800d0ff1f2b2/6288d8c4ef40836604a51764/666ffd4c49eb5143d0589811/1787894395279/__Product+thumbnail+cradle+concertina.jpg?format=1500w",
        "stripe_link": "https://buy.stripe.com/fZuaEX3FIdE6gHq5qN1440d",
        "file_ext": "pdf",
    },
    {
        "slug": "tutorial-singlecase",
        "name": "Single-Case Binding Tutorial",
        "price": "90 kr",
        "digital": True,
        "desc": "A beginner-friendly guide to binding a single-signature book, balancing straightforward steps with a polished, professional finish.",
        "image": "shop-tutorial-singlecase.webp",
        "source": "http://static1.squarespace.com/static/6287cba0410c800d0ff1f2b2/6288d8c4ef40836604a51764/666fff0651c1ee4ca46ccfba/1787894395596/__Product+thumbnail+cradle+single+case+binding.jpg?format=1500w",
        # Suzete's pasted link was the same URL pasted twice back-to-back
        # with no separator (an accidental double-paste) -- both halves
        # were byte-identical, so this is the de-duplicated single link,
        # not a guess. Worth a quick glance to confirm it's right.
        "stripe_link": "https://buy.stripe.com/7sY8wP2BEbvYaj2f1n1440e",
        "file_ext": "pdf",
    },
]


def shop_card(p):
    badge = '<span class="badge-digital">Digital download</span>' if p["digital"] else ""
    variants = p.get("variant_options")

    if variants:
        # One card per product, not one per size -- a <select> picks the
        # size and a tiny script swaps the Buy button's destination.
        # Each size falls back to a mailto prefilled with that exact size
        # until it has its own Stripe Payment Link (Payment Links can't
        # show a price-changing dropdown on their own -- see
        # STRIPE-SHOP-SETUP.md), so the button is never a dead end either
        # way -- just less automatic until the real link is in.
        select_id = f"variant-{p['slug']}"
        buy_id = f"buy-{p['slug']}"
        default_href = f"mailto:info@enperfeitas.com?subject=Order%20-%20{urllib.parse.quote(p['name'])}"
        options_html = '<option value="">Choose a size&hellip;</option>'
        for v in variants:
            fallback_body = urllib.parse.quote(f"Hi! I'd like to order the {p['name']} ({v['label']}).\n\n")
            fallback_href = f"{default_href}&body={fallback_body}"
            link = fallback_href if SHOP_PAUSED else (v["stripe_link"] or fallback_href)
            options_html += (
                f'<option value="{html.escape(link, quote=True)}">{html.escape(v["label"])}</option>'
            )
        buy_block = f"""
        <label class="variant-label" for="{select_id}">Size</label>
        <select class="variant-select" id="{select_id}">
          {options_html}
        </select>
        <a class="btn secondary disabled" id="{buy_id}" href="{html.escape(default_href, quote=True)}" aria-label="Buy {html.escape(p['name'])}">Choose a size first</a>
        <script>
        (function () {{
          var sel = document.getElementById("{select_id}");
          var buyEl = document.getElementById("{buy_id}");
          sel.addEventListener("change", function () {{
            if (sel.value) {{
              buyEl.href = sel.value;
              buyEl.textContent = "Buy now";
              buyEl.classList.remove("disabled");
            }} else {{
              buyEl.href = "{html.escape(default_href, quote=True)}";
              buyEl.textContent = "Choose a size first";
              buyEl.classList.add("disabled");
            }}
          }});
        }})();
        </script>
        """
    else:
        default_href = f'mailto:info@enperfeitas.com?subject=Order%20-%20{urllib.parse.quote(p["name"])}'
        buy_href = default_href if SHOP_PAUSED else (p["stripe_link"] or default_href)
        buy_block = f'<a class="btn secondary" href="{html.escape(buy_href, quote=True)}" aria-label="Buy {html.escape(p["name"])}">Buy now</a>'

    return f"""
    <div class="card shop-card">
      {img_block(p["name"], p["image"], "Shop", source=p["source"])}
      <div class="shop-card-body">
        {badge}
        <h3>{html.escape(p["name"])}</h3>
        <div class="price">{p["price"]}</div>
        <p class="desc">{p["desc"]}</p>
        {buy_block}
      </div>
    </div>
    """


tools_cards = "".join(shop_card(p) for p in PRODUCTS if not p["digital"])
tutorial_cards = "".join(shop_card(p) for p in PRODUCTS if p["digital"])

_shop_paused_notice = """
<section class="wrap">
  <div class="embed-note" style="margin-top:-8px;">
    Online payment is briefly paused while we sort out a billing hiccup, every "Buy now"
    below opens a pre-filled email instead for now. Message <a href="mailto:info@enperfeitas.com">info@enperfeitas.com</a>
    and we'll get you sorted directly.
  </div>
</section>
""" if SHOP_PAUSED else ""

body = f"""
<section class="page-header wrap">
  <h1>Shop</h1>
  <p>Tools and digital tutorials from the studio. Availability comes and goes with the studio's schedule. Join the <a href="newsletter.html">newsletter</a> to hear about the next drop.</p>
</section>
{_shop_paused_notice}
<section>
  <div class="wrap">
    <h2>Tools</h2>
    <p style="color:var(--muted);margin-top:-8px;">In stock, shipped from the studio in Stockholm.</p>
    <div class="grid-3" style="margin-top:24px;">
      {tools_cards}
    </div>
  </div>
</section>

<section class="alt">
  <div class="wrap">
    <h2>Digital tutorials</h2>
    <p style="color:var(--muted);margin-top:-8px;">Instant PDF/video guides, sent by email after purchase.</p>
    <div class="grid-4" style="margin-top:24px;">
      {tutorial_cards}
    </div>
  </div>
</section>

<section>
  <div class="wrap" style="text-align:center;max-width:720px;">
    <p style="color:var(--muted);font-size:var(--fs-p2);">Prices include VAT. Shipping is added at checkout. Questions before you buy? <a href="mailto:info@enperfeitas.com">Get in touch</a>. See also <a href="shipping-info.html">Shipping Info</a> and <a href="refund-policy.html">Refunds and Returns</a>.</p>
    <p style="color:var(--muted);font-size:var(--fs-p2);">Made and sold by Enperfeitas Studio, Gudmundr&aring;gatan 10, 162 43 V&auml;llingby, Sweden, <a href="mailto:info@enperfeitas.com">info@enperfeitas.com</a>. Tools with sharp points or edges (awls, needles, the punching cradle) are for adults: use them as shown in the guides and keep them away from children.</p>
  </div>
</section>
"""
# Structured data for the shop: every product, built from the same PRODUCTS list the
# page uses, so the name, the description and the price always match what people see.
# Where the studio ships (Shipping Info: Europe, the UK and the US) and the 14-day return
# window (Refunds and Returns). Google asks for both on every product offer.
SHIP_COUNTRIES = ["SE", "DK", "FI", "NO", "IS", "DE", "AT", "BE", "BG", "HR", "CY", "CZ", "EE", "FR", "GR", "HU", "IE",
                  "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "CH", "GB", "US"]

def _return_policy(digital):
    policy = {"@type": "MerchantReturnPolicy", "applicableCountry": SHIP_COUNTRIES,
              "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow", "merchantReturnDays": 14,
              "merchantReturnLink": SITE_URL + "/refund-policy.html"}
    if not digital:
        # goods go back by post, and the buyer pays the postage
        policy["returnMethod"] = "https://schema.org/ReturnByMail"
        policy["returnFees"] = "https://schema.org/ReturnShippingFees"
    return policy

def _shipping(digital):
    days = (0, 0) if digital else (3, 7)        # downloads arrive by email; parcels 3 to 7 business days in all
    details = {"@type": "OfferShippingDetails",
               "shippingDestination": [{"@type": "DefinedRegion", "addressCountry": c} for c in SHIP_COUNTRIES],
               "deliveryTime": {"@type": "ShippingDeliveryTime",
                                "handlingTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 0, "unitCode": "DAY"},
                                "transitTime": {"@type": "QuantitativeValue", "minValue": days[0], "maxValue": days[1], "unitCode": "DAY"}}}
    if digital:
        details["shippingRate"] = {"@type": "MonetaryAmount", "value": 0, "currency": "SEK"}
    return details

def _shop_jsonld():
    elements = []
    for position, p in enumerate(PRODUCTS, 1):
        amount = _amount(p["price"])
        if p["price"].lower().startswith("from"):
            # "From 75 kr": the price depends on the size, so say "from" and how many options there are
            offer = {"@type": "AggregateOffer", "lowPrice": amount, "priceCurrency": "SEK", "seller": SELLER}
            if p.get("variant_options"):
                offer["offerCount"] = len(p["variant_options"])
        else:
            offer = {"@type": "Offer", "price": amount, "priceCurrency": "SEK",
                     "availability": "https://schema.org/InStock", "url": SITE_URL + "/shop.html", "seller": SELLER}
        offer["shippingDetails"] = _shipping(p["digital"])
        offer["hasMerchantReturnPolicy"] = _return_policy(p["digital"])
        elements.append({
            "@type": "ListItem", "position": position,
            "item": {
                "@type": "Product",
                "name": p["name"],
                "description": html.unescape(p["desc"]),
                "image": SITE_URL + "/images/" + p["image"],
                "brand": BRAND,
                "offers": offer,
            },
        })
    return {"@context": "https://schema.org", "@type": "ItemList", "name": "Enperfeitas shop: bookbinding tools and tutorials", "itemListElement": elements}

page("shop.html", "Shop | Enperfeitas Studio",
     "Bookbinding tools and digital tutorials from Enperfeitas Studio: punching cradle, spacers, corner jig, and step-by-step guides.",
     body, active="shop.html", jsonld=_shop_jsonld())

# ---------------------------------------------------------------- ORDER CONFIRMED
# A generic "thank you" page for Tools purchases -- optional to use.
# Stripe's own optional-items checkout (see the Shop Cart Setup guide) can
# combine several different Tools products into one payment, so unlike the
# single-tutorial download pages above there's no one specific thing to
# show next; this just confirms the order went through. To use it: on each
# Tools Payment Link in the Stripe Dashboard, under "After payment", choose
# "Don't show confirmation page" and redirect to this page's URL -- exactly
# the same pattern already used for the digital tutorials. Not linked from
# the main nav; nobody should land here except a buyer coming back from
# Stripe.
body = """
<section class="page-header wrap" style="max-width:560px;">
  <h1>Thank you for your order!</h1>
  <p>Your payment went through and the studio has been notified. You'll get an email receipt from Stripe right away, and a shipping confirmation once your order is on its way.</p>
  <p style="color:var(--muted);">Questions in the meantime? <a href="mailto:info@enperfeitas.com">Get in touch</a>. See also <a href="shipping-info.html">Shipping Info</a>.</p>
  <a class="btn" href="shop.html">Back to Shop</a>
</section>
"""
page("order-confirmed.html", "Order Confirmed | Enperfeitas Studio",
     "Your Enperfeitas Studio order was received.",
     body, active=None, robots="noindex, nofollow")

# ---------------------------------------------------------------- DIGITAL DOWNLOADS
# One "thank you" page per digital tutorial -- this is the page each
# tutorial's Stripe Payment Link should redirect a buyer to right after
# payment (Payment Links -> pick the link -> "After payment" -> "Don't
# show confirmation page" -> redirect to this page's URL; see
# STRIPE-SHOP-SETUP.md for the exact URL per product). Not linked from the
# main nav or the Shop page -- same as onboarding.html -- since nobody
# should land here except a buyer coming from Stripe.
#
# The file itself is a self-healing placeholder, same idea as the product
# photos: the Download button points at downloads/<slug>.<ext>, and a
# small script checks (HEAD request) whether that file actually exists
# yet. Until Suzete drops the real file in, buyers see a "still being
# added, email us" message instead of a broken link -- nothing to break.
DOWNLOAD_MANIFEST = []  # (slug, name, ext, page_filename) for STRIPE-SHOP-SETUP.md

def download_page(p):
    slug = p["slug"]
    ext = p["file_ext"]
    file_path = f"downloads/{slug}.{ext}"
    page_filename = f"download-{slug}.html"
    DOWNLOAD_MANIFEST.append((slug, p["name"], ext, page_filename))
    kind = "video" if ext in ("mp4", "mov") else "PDF guide"
    mail_subject = urllib.parse.quote(f"Download - {p['name']}")
    body = f"""
<section class="page-header wrap">
  <h1>Thank you for your purchase!</h1>
  <p>Here's your {html.escape(p["name"])}, a {kind}. Save it somewhere you'll find it again; this link works any time you come back to it.</p>
</section>

<section>
  <div class="wrap" style="max-width:520px;">
    <div class="download-status">
      <a class="btn" id="dl-btn-{slug}" href="{file_path}" download hidden>Download {html.escape(p["name"])}</a>
      <span class="download-pending" id="dl-pending-{slug}">This file is still being added. Check back soon, or email <a href="mailto:info@enperfeitas.com?subject={mail_subject}">info@enperfeitas.com</a> and Suzete will send it straight to you.</span>
    </div>
    <p style="margin-top:28px;color:var(--muted);font-size:var(--fs-p2);">Questions about your order? <a href="mailto:info@enperfeitas.com">Get in touch</a>.</p>
  </div>
</section>
<script>
(function () {{
  fetch("{file_path}", {{ method: "HEAD" }}).then(function (r) {{
    if (r.ok) {{
      document.getElementById("dl-btn-{slug}").hidden = false;
      document.getElementById("dl-pending-{slug}").hidden = true;
    }}
  }}).catch(function () {{ /* leave the "still being added" message showing */ }});
}})();
</script>
"""
    page(page_filename, f"Your download: {p['name']} | Enperfeitas",
         f"Download page for {p['name']}, shown automatically after Stripe checkout.",
         body, active=None, robots="noindex, nofollow")


os.makedirs(os.path.join(DIST, "downloads"), exist_ok=True)
for _p in PRODUCTS:
    if _p["digital"]:
        download_page(_p)

# ---------------------------------------------------------------- ONBOARDING
body = f"""
<section class="page-header wrap">
  <h1>Dear client,</h1>
  <p>Here's what to expect when you commission a custom, handcrafted book from Enperfeitas: traditional craftsmanship, with modern touches.</p>
</section>

<section>
  <div class="wrap">
    <ol class="steps">
      <li><h3>Creative Assembly</h3><p>An initial consultation to discuss your vision, preferences, and specific requirements.</p></li>
      <li><h3>Crafting Contracts</h3><p>A design proposal, followed by a formal agreement with payment terms and a deposit requirement.</p></li>
      <li><h3>Production Orbit</h3><p>Your book is handcrafted with close attention to detail and quality.</p></li>
      <li><h3>Sharing is Caring</h3><p>Ongoing communication, with progress photos and status updates along the way.</p></li>
      <li><h3>Final Touches and Delivery</h3><p>Your approval, final payment, and delivery arrangements. You'll choose your preferred delivery option, and additional fees may apply.</p></li>
    </ol>
  </div>
</section>

<section class="alt" style="text-align:center;">
  <div class="wrap">
    <p>Client satisfaction matters just as much after delivery as before it. Questions are always welcome.</p>
    <p><em>Making things that last.</em><br>Suzete Pihl</p>
    <a class="btn" href="contact.html">Start a conversation</a>
  </div>
</section>
"""
page("onboarding.html", "How a Commission Works | Enperfeitas Studio",
     "The five-stage process for commissioning a custom handcrafted book from Enperfeitas Studio.",
     body, active=None)

# ---------------------------------------------------------------- NEWSLETTER
# The live page is a full-page embed of Suzete's own public Substack signup
# widget (https://enperfeitas.substack.com/embed) -- her avatar, title,
# welcome blurb, and the working email form all come from that widget
# itself, not from Squarespace page content. Our previous build only linked
# out to Substack instead of embedding it, so subscribing meant leaving the
# site. Substack's /embed endpoint is meant to be embedded on third-party
# pages (no login or token required), so it's used directly here -- a real,
# working subscribe form with zero backend of our own. The widget already
# carries its own title/description, so our own heading stays short rather
# than repeating it.
body = f"""
<section class="page-header wrap">
  <h1>Join the community</h1>
  <p>Studio news, slow process, and the occasional surprise, straight to your inbox.</p>
</section>

<section style="text-align:center;">
  <div class="wrap" style="max-width:520px;">
    <div class="embed-gate" id="nl-gate">
      <p>The sign-up box comes from Substack, where the newsletter is sent from. It loads only when you ask for it, and Substack may then set its own cookies. Your email address is handled by Substack, and you can unsubscribe at any time. See the <a href="privacy-policy.html">Privacy Policy</a>.</p>
      <button type="button" class="btn" id="nl-show">Show the sign-up box</button>
    </div>
    <div id="nl-frame"></div>
    <p style="margin-top:18px;color:var(--muted);font-size:var(--fs-p2);">Prefer to subscribe directly on Substack? <a href="https://enperfeitas.substack.com" target="_blank" rel="noopener">Open it here</a>.</p>
  </div>
</section>
<script>
(function () {{
  var btn = document.getElementById('nl-show');
  if (!btn) return;
  btn.addEventListener('click', function () {{
    var f = document.createElement('iframe');
    f.src = 'https://enperfeitas.substack.com/embed';
    f.width = '100%'; f.height = '500';
    f.style.border = '1px solid var(--line)'; f.style.background = 'transparent';
    f.setAttribute('frameborder', '0'); f.setAttribute('scrolling', 'no');
    f.title = 'Subscribe to the Enperfeitas Studio newsletter on Substack';
    document.getElementById('nl-frame').appendChild(f);
    document.getElementById('nl-gate').hidden = true;
    f.focus();
  }});
}})();
</script>
"""
page("newsletter.html", "Newsletter | Enperfeitas Studio",
     "Subscribe to the Enperfeitas Studio newsletter on Substack for studio news, workshop dates, and new work.",
     body, active=None)

# ---------------------------------------------------------------- CONTACT
# The live site runs a real Squarespace contact form (Subject, Describe your
# order, Name, Email, Send) that posts to Squarespace's own backend -- this
# static rebuild has no server to receive that, so per Suzete's choice the
# same-looking form instead assembles its fields into a mailto: link on
# submit (see the inline script below), opening the visitor's own email app
# addressed to the studio with everything pre-filled.
body = f"""
<section class="page-header wrap">
  <h1>This is the beginning of something beautiful</h1>
  <p>Welcome to my world of personalized bookbinding. I hope to hear from you so we can create something exceptional together.</p>
</section>

<section>
  <div class="wrap grid-2 top-align">
    {img_block("Hands holding a hand-bound book", "contact-hero.webp", "Contact", source="https://images.squarespace-cdn.com/content/v1/6287cba0410c800d0ff1f2b2/95b0b3b9-08a1-48af-932c-23e269102ee4/TB-1.png", extra_class="contact-photo")}
    <div>
      <h2>Get in touch</h2>
      <p>Email: <a href="mailto:info@enperfeitas.com">info@enperfeitas.com</a></p>
      <p><strong>Enperfeitas Studio address:</strong><br>Gudmundr&aring;gatan 10<br>V&auml;llingby, Stockholm, Sweden</p>
      <p class="form-intro">Prefer to write directly? Use the email above. Or tell us more about what you have in mind with the quick form below:</p>

      <form class="contact-form" id="contact-form">
        <label for="cf-subject">Subject <span class="req">(required)</span></label>
        <input type="text" id="cf-subject" name="subject" required>

        <label for="cf-describe">Describe your order <span class="req">(required)</span></label>
        <p class="field-hint">In what you would like to collaborate with or make a special order about &hellip;</p>
        <textarea id="cf-describe" name="describe" rows="5" required></textarea>

        <p class="group-label">Name</p>
        <div class="name-row">
          <div>
            <label for="cf-first">First Name <span class="req">(required)</span></label>
            <input type="text" id="cf-first" name="first" required>
          </div>
          <div>
            <label for="cf-last">Last Name <span class="req">(required)</span></label>
            <input type="text" id="cf-last" name="last" required>
          </div>
        </div>

        <label for="cf-email">Email <span class="req">(required)</span></label>
        <input type="email" id="cf-email" name="email" required>

        <label class="consent-check" for="cf-consent"><input type="checkbox" id="cf-consent" name="consent" required> <span>I agree that Enperfeitas Studio uses my name, email and message to answer me, as described in the <a href="privacy-policy.html">Privacy Policy</a>. <span class="req">(required)</span></span></label>

        <button type="submit" class="btn">Send</button>
        <p class="form-note">Opens your email app with this filled in, addressed to the studio.</p>
      </form>
    </div>
  </div>
</section>

<script>
(function () {{
  var form = document.getElementById('contact-form');
  if (!form) return;
  form.addEventListener('submit', function (e) {{
    e.preventDefault();
    var subject = form.subject.value.trim();
    var describe = form.describe.value.trim();
    var first = form.first.value.trim();
    var last = form.last.value.trim();
    var email = form.email.value.trim();
    var mailSubject = 'Website inquiry - ' + subject;
    var mailBody = 'Name: ' + first + ' ' + last + '\\n' +
      'Email: ' + email + '\\n\\n' +
      'Subject: ' + subject + '\\n\\n' +
      'Order details:\\n' + describe;
    window.location.href = 'mailto:info@enperfeitas.com?subject=' +
      encodeURIComponent(mailSubject) + '&body=' + encodeURIComponent(mailBody);
  }});
}})();
</script>
"""
page("contact.html", "Contact | Enperfeitas Studio",
     "Get in touch with Enperfeitas Studio in Vällingby, Stockholm. Send an inquiry, or reach us by email, Instagram, or Facebook.",
     body, active="contact.html")

# Pay-what-you-like support section shown at the bottom of each free tool
# (Stripe Payment Links). {intro_task} is filled in per tool.
# The amounts must match the Stripe links (checked 2026-11-27: 40, 100 and 250 SEK).
# If a link's amount changes in Stripe, change it here and rebuild.
DONATIONS = [
    {"icon": "&#9749;", "title": "Coffee", "amount": 40, "button": "Buy me a coffee",
     "text": "Fuel for the next tool. A small thank-you that goes a long way.",
     "href": "https://donate.stripe.com/7sYbJ1foqcA2fDm1ax1440g", "aria": "Buy Suzete a coffee"},
    {"icon": "&#129525;", "title": "Bookcloth for the studio", "amount": 100, "button": "Add some bookcloth",
     "text": "Helps me stock the studio with lovely bookcloth for more books and workshops.",
     "href": "https://donate.stripe.com/cNi7sL3FI1Vo9eYaL71440h", "aria": "Contribute bookcloth for the studio"},
    {"icon": "&#10024;", "title": "Hot foil machine jar", "amount": 250, "button": "Fill the jar",
     "text": "Every coin gets the studio closer to gold-stamped covers.",
     "href": "https://donate.stripe.com/00wdR92BE57A62M7yV1440i", "aria": "Contribute to the hot foil machine saving jar"},
]

def _donation_card(d):
    return f"""      <div class="accordion-card" style="display:flex;flex-direction:column;">
        <h3>{d['icon']} {d['title']}</h3>
        <p style="text-align:left;color:var(--muted);margin-bottom:22px;">{d['text']}</p>
        <a class="btn secondary donate-link" style="margin-top:auto;" href="{d['href']}" target="_blank" rel="noopener" aria-label="{d['aria']}, {d['amount']} kronor">{d['button']}&nbsp;&middot;&nbsp;{d['amount']}&nbsp;kr</a>
      </div>"""

# The gentle reminder card (js/support-nudge.js) reads its three options from this JSON, so the
# amounts and links are written in one place only.
_NUDGE_JSON = json.dumps([{"label": d["button"], "amount": d["amount"], "href": d["href"]} for d in DONATIONS]).replace("<", "\\u003c")

SUPPORT_SECTION = """<section class="section-tight" id="support">
  <div class="wrap">
    <h2 style="text-align:center;">Free to use. Pay if you like.</h2>
    <p style="text-align:left;max-width:620px;margin:0 auto 32px;color:var(--muted);">This tool is free, and it stays free. If it saved you {intro_task}, feel free to throw a coin in the jar, entirely up to you. Thank you!</p>
    <div class="grid-3">
""" + "\n".join(_donation_card(d) for d in DONATIONS) + """
    </div>
  </div>
</section>
<script type="application/json" id="donate-options">""" + _NUDGE_JSON + """</script>
<script src="js/support-nudge.js"></script>
"""
# ---------------------------------------------------------------- BOX MAKER
# A private studio tool (Suzete's own React component, reviewed, two real
# bugs fixed, and compiled to one self-contained JS file -- see
# tools/boxmaker/ for the source and build step). Not in NAV or HIDDEN_FROM_NAV
# since it was never in NAV to begin with -- it's simply not linked from
# anywhere on the site, reachable only by direct URL, same idea as
# onboarding.html. Also marked noindex so it stays out of Google.
#
# No password gate -- removed at Suzete's request. The page is still
# unlisted (not linked from anywhere, noindex), just no longer gated.
body = """
<div class="wrap" id="boxmaker-wrap">
  <h1 class="sr-only">Box Maker</h1>
  <p class="tool-back"><a href="tools.html">&larr; All free tools</a></p>
  <div id="boxmaker-root"></div>
</div>

<script src="js/boxmaker-v6.js"></script>
""" + SUPPORT_SECTION.replace("{intro_task}", "an evening of measuring, cutting and recutting board")
page("box-maker.html", "Box Maker | Enperfeitas Studio",
     "Free online Box Maker for bookbinders: work out Solander and hinged box piece dimensions, a cutting layout and a preview. Pay what you like.",
     body, active="tools.html")

# ---------------------------------------------------------------- BOOKLET IMPOSITION
# A private studio tool (built from scratch with Suzete, starting from a
# Lovable-generated page shell that had no working code behind it yet --
# see tools/imposition/ for the source and build step). Same pattern as
# Box Maker above: unlisted (not in NAV, not linked anywhere), noindex, no
# password gate, reachable only by direct URL.
body = """
<div class="wrap" id="imposition-wrap">
  <h1 class="sr-only">Booklet Imposition</h1>
  <p class="tool-back"><a href="tools.html">&larr; All free tools</a></p>
  <div id="imposition-root"></div>
</div>

<script src="js/imposition-v3.js"></script>
""" + SUPPORT_SECTION.replace("{intro_task}", "an evening of folding and swearing")
page("booklet-imposition.html", "Booklet Imposition | Enperfeitas Studio",
     "Free online Booklet Imposition tool: turn a page-sequence PDF into saddle-stitch signatures ready to print, fold, nest and sew, with optional creep compensation. Pay what you like.",
     body, active="tools.html")

# ---------------------------------------------------------------- FREE TOOLS
body = """
<section class="page-header wrap">
  <h1>Free Tools for Bookbinders</h1>
  <p>Little helpers I built for my own bench, now yours to use. Free, right in your browser, and if one saves you time, pay what you like.</p>
</section>
<section>
  <div class="wrap grid-2" style="max-width:900px;align-items:stretch;">
    <div class="accordion-card" style="display:flex;flex-direction:column;">
      <div style="text-align:center;margin-bottom:6px;" aria-hidden="true">
        <svg viewBox="0 0 96 96" width="112" height="112" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <rect x="8" y="22" width="80" height="52" rx="2"/>
          <line x1="48" y1="22" x2="48" y2="74" stroke="var(--accent)" stroke-dasharray="4 4"/>
          <text x="28" y="56" text-anchor="middle" font-family="Roboto Slab, Georgia, serif" font-size="20" font-weight="700" fill="currentColor" stroke="none">8</text>
          <text x="68" y="56" text-anchor="middle" font-family="Roboto Slab, Georgia, serif" font-size="20" font-weight="700" fill="currentColor" stroke="none">1</text>
          <path d="M8 84h80" stroke="var(--accent)"/>
        </svg>
      </div>
      <h3>Booklet Imposition</h3>
      <p style="text-align:left;color:var(--muted);">Upload your book as a PDF and get it laid out as printable spreads, ready to fold, nest and sew. Choose how many sheets per signature, add trim allowance and creep compensation, and download the whole book or one signature at a time.</p>
      <ul style="color:var(--muted);margin:0 0 22px;padding-left:20px;">
        <li>Saddle-stitch signatures from any page-sequence PDF</li>
        <li>Handles multi-signature books</li>
        <li>Your file never leaves your browser</li>
      </ul>
      <a class="btn" style="margin-top:auto;" href="booklet-imposition.html" aria-label="Open the Booklet Imposition tool">Open Booklet Imposition</a>
    </div>
    <div class="accordion-card" style="display:flex;flex-direction:column;">
      <div style="text-align:center;margin-bottom:6px;" aria-hidden="true">
        <svg viewBox="0 0 96 96" width="112" height="112" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M57.6,34.6 L90.0,53.3 L67.1,66.5 L34.7,47.8 Z"/>
          <path d="M34.7,47.8 L34.7,63.2 L67.1,81.9 L67.1,66.5 M90.0,53.3 L90.0,68.7 L67.1,81.9"/>
          <path d="M57.6,34.6 L57.6,47.8 L90.0,66.5 M57.6,47.8 L34.7,61.0 M90.0,53.3 L90.0,66.5 M34.7,47.8 L34.7,61.0"/>
          <path d="M57.6,34.6 L29.0,18.1 L6.1,31.3 L34.7,47.8" stroke="var(--accent)" fill="var(--accent)" fill-opacity="0.12"/>
          <path d="M57.6,34.6 L34.7,47.8" stroke="var(--accent)" stroke-width="3.2"/>
        </svg>
      </div>
      <h3>Box Maker</h3>
      <p style="text-align:left;color:var(--muted);">Work out the piece dimensions for Solander and hinged boxes, with a cutting layout and a preview, based on the method from <em>Constructing and Covering Boxes</em>. Measure once, cut once.</p>
      <ul style="color:var(--muted);margin:0 0 22px;padding-left:20px;">
        <li>Solander and hinged box dimensions</li>
        <li>Cutting layout for your board</li>
        <li>Live preview as you change sizes</li>
      </ul>
      <a class="btn" style="margin-top:auto;" href="box-maker.html" aria-label="Open the Box Maker tool">Open Box Maker</a>
    </div>
  </div>
</section>

<section class="alt">
  <div class="wrap" style="text-align:center;max-width:720px;">
    <h2>Free to use. Pay if you like.</h2>
    <p style="text-align:left;color:var(--muted);">Every tool is free and stays free. You'll find a few ways to say thanks at the bottom of each one.</p>
  </div>
</section>
"""
page("tools.html", "Free Tools for Bookbinders | Enperfeitas Studio",
     "Free online tools for bookbinders from Enperfeitas Studio: a booklet imposition tool for printing signatures and a box maker for Solander and hinged boxes. Pay what you like.",
     body, active="tools.html")
# ---------------------------------------------------------------- BIDDING (invitation only)
# Not in the menu, not indexed. Logic lives in apps-script/Code.gs; this page only displays it.
# See apps-script/SETUP.md.
body = r"""
<main class="bid-page is-loading" id="main">
  <div class="wrap">
    <p class="bid-kicker">Invitation-only bidding</p>
    <h1 id="bid-title">The piece</h1>

    <p class="bid-demo" id="bid-demo" hidden>Demo view. No server is connected yet, so nothing is sent and the figures are examples.</p>
    <p class="bid-banner" id="bid-banner" role="status" hidden>Connection lost, retrying.</p>

    <p class="sr-only" role="status" id="bid-loading-note">Loading the bidding page</p>
    <div class="bid-skeleton" id="bid-skeleton" aria-hidden="true">
      <div class="sk sk-photo"></div>
      <div class="sk-col">
        <div class="sk sk-panel"></div>
        <div class="sk sk-line"></div>
        <div class="sk sk-line sk-short"></div>
      </div>
    </div>

    <div class="bid-layout">
      <div class="bid-gallery" hidden>
        <figure class="bid-photo">
          <img id="bid-photo" alt="" width="960" height="1200" decoding="async" fetchpriority="high">
        </figure>
        <ul class="bid-thumbs" id="bid-thumbs" hidden></ul>
      </div>

      <div class="bid-main">
        <div class="bid-panel">
          <dl class="bid-figures">
            <div class="is-wide">
              <dt>Current high bid</dt>
              <dd class="bid-figure" id="bid-high">Loading</dd>
              <dd class="bid-sub" id="bid-bidder"></dd>
            </div>
            <div>
              <dt id="bid-time-label">Time left</dt>
              <dd class="bid-figure bid-countdown" id="bid-countdown">-</dd>
              <dd class="bid-sub" id="bid-closing"></dd>
            </div>
            <div>
              <dt>Minimum next bid</dt>
              <dd class="bid-figure" id="bid-min">-</dd>
            </div>
          </dl>

          <p class="bid-you" id="bid-you" hidden></p>

          <form class="bid-form" id="bid-form" novalidate hidden>
            <label for="bid-amount">Your bid in SEK</label>
            <div class="bid-input-row">
              <input type="text" id="bid-amount" name="amount" inputmode="numeric" autocomplete="off" aria-describedby="bid-hint bid-message">
              <button type="submit" class="btn" id="bid-submit">Bid</button>
            </div>
            <p class="bid-hint" id="bid-hint"></p>
            <p class="bid-binding">Every bid is binding and cannot be withdrawn while bidding is open. <a href="#bid-rules-title">Read the rules</a>.</p>

            <div class="bid-confirm" id="bid-confirm" role="group" aria-labelledby="bid-confirm-text" hidden>
              <p id="bid-confirm-text"></p>
              <div class="bid-confirm-actions">
                <button type="button" class="btn" id="bid-confirm-yes">Confirm bid</button>
                <button type="button" class="btn secondary" id="bid-confirm-no">Change amount</button>
              </div>
            </div>
          </form>

          <p class="bid-message" id="bid-message" role="status" aria-live="polite"></p>

          <div class="bid-readonly" id="bid-readonly" hidden>
            <p id="bid-readonly-note"></p>
            <p>If you would like to be invited, you can <a id="bid-signup" href="#">sign up here</a>.</p>
          </div>

          <div class="bid-final" id="bid-final" hidden>
            <p id="bid-final-text"></p>
          </div>
        </div>

        <div class="bid-desc" id="bid-desc"></div>
        <dl class="bid-details" id="bid-details" hidden></dl>

        <section class="bid-section" aria-labelledby="bid-history-title">
          <h2 id="bid-history-title">Bid history</h2>
          <ol class="bid-history" id="bid-history"></ol>
          <p class="bid-empty" id="bid-no-history">No bids yet.</p>
        </section>

        <section class="bid-section bid-rules" aria-labelledby="bid-rules-title">
          <h2 id="bid-rules-title">Before you bid</h2>
          <ul>
            <li>Bidding is by invitation only.</li>
            <li>A binding bid means you cannot take it back while bidding is open. Your right of withdrawal after purchase still applies.</li>
            <li>All amounts are whole Swedish kronor (SEK) and include moms.</li>
            <li>A bid must be at least the minimum shown: the opening bid, or the current high bid plus the step.</li>
            <li>If a bid arrives in the last <span id="bid-ext">5</span> minutes, the closing time moves to that many minutes after the bid, so everyone has time to answer.</li>
            <li>After bidding closes, the winner is emailed and replies with whether the piece should be shipped or collected. The payment details then follow, and payment is due within 48 hours of receiving them. If payment does not arrive, the piece is offered to the next bidder.</li>
            <li>Only your first name is shown next to your bids.</li>
            <li>Shipping is calculated by location and added to the payment details after bidding closes. Buyers in Stockholm can collect the piece from the studio in Vällingby instead, with no shipping cost.</li>
            <li>The piece is dispatched within 7 days of payment.</li>
            <li>You have the right to withdraw from the purchase within 14 days of receiving the piece. Tell us by email at info@enperfeitas.com within that time. The piece must be returned in essentially the same condition it arrived in. Return shipping is paid by the buyer. The amount you paid is refunded within 14 days of your message.</li>
            <li>Sold by Enperfeitas Studio, organisation number SE920423738301, Gudmundrågatan 10 - Vällingby.</li>
          </ul>
        </section>
      </div>
    </div>
  </div>
</main>

<script src="js/bidding.js" defer></script>
"""
page("bidding.html", "Bidding | Enperfeitas Studio",
     "A quiet, invitation-only bidding page for one piece from Enperfeitas Studio.",
     body, active=None, robots="noindex, nofollow", extra_css="bidding.css",
     extra_head='<link rel="preconnect" href="https://script.google.com" crossorigin>\n<link rel="preconnect" href="https://script.googleusercontent.com" crossorigin>\n')

# ---------------------------------------------------------------- LINKS
link_items = [
    ("studio.html", "The Studio"),
    ("collectibles.html", "Made for You"),
    ("workshops.html", "Workshops"),
    ("newsletter.html", "Newsletter"),
    ("contact.html", "Contact"),
]
link_html = "".join(f'<li><a href="{href}">{label}</a></li>' for href, label in link_items)
body = f"""
<section class="page-header wrap">
  <h1>Links</h1>
  <p>Everything Enperfeitas, in one place.</p>
</section>
<section>
  <div class="wrap" style="max-width:520px;">
    <ul class="list-links">{link_html}</ul>
  </div>
</section>
"""
page("links.html", "Links | Enperfeitas",
     "All Enperfeitas links in one place: studio, collectibles, workshops, newsletter, and contact.",
     body, active=None)

# ---------------------------------------------------------------- PRIVACY POLICY
# The live page runs the full text of a generated legal privacy notice (12
# numbered sections plus a summary) -- our previous build only carried a
# short paraphrase of about half of it, silently dropping legally-relevant
# sections entirely (data retention, the minors/under-18 clause, Do-Not-Track,
# and the data review/update/delete process). Policy language is a
# commitment Suzete is accountable for, so this reproduces the substance of
# every section faithfully rather than summarizing further. It's presented
# as an accordion (the site's existing FAQ pattern, see .faq-list) instead
# of one long undifferentiated scroll, since a privacy notice is something
# people skim for one specific answer rather than read start to finish.
privacy_sections = accordion([
    ("1. What information do we collect?",
     "<p>We collect personal information that you voluntarily provide when you register, "
     "contact us, or otherwise interact with our Services. This may include your "
     "<strong>name</strong> and <strong>email address</strong>. We do not process sensitive "
     "personal information (such as racial or ethnic origin, sexual orientation, or "
     "religious beliefs), and we do not collect information about you from third parties.</p>"
     "<p><strong>Payment data:</strong> if you make a purchase, data such as your payment "
     "instrument number is collected to process the transaction. All payment data is "
     "handled and stored by Stripe. See "
     "<a href=\"https://stripe.com/se/privacy\" target=\"_blank\" rel=\"noopener\">Stripe&rsquo;s "
     "privacy notice</a>.</p>"
     "<p><strong>Automatically collected data:</strong> when you visit our Services, we "
     "automatically collect information such as your IP address, browser and device "
     "characteristics, operating system, language preferences, referring URLs, and "
     "approximate location, primarily to keep the Services secure and working, and "
     "for internal analytics and reporting.</p>"),
    ("2. How do we process your information?",
     "<p>We process your information to: facilitate account creation and manage user "
     "accounts; deliver the services you request; respond to your inquiries and offer "
     "support; send administrative information, such as updates to our terms and "
     "policies; and fulfil and manage your orders, payments, returns, and exchanges. We "
     "may also process information to protect someone&rsquo;s vital interests (for example, "
     "to prevent harm). We only process your information for other purposes with your "
     "prior consent.</p>"
     "<p>Some of this is automatic. When you buy a PDF tutorial, we email the file to the "
     "address you paid with. After you attend a workshop, we send you one follow-up email "
     "about that workshop. These are service emails, not marketing, and we do not add you "
     "to a mailing list because of them. Your enquiries, bookings and payments are also "
     "recorded in our own records so that we can run and bookkeep the studio.</p>"),
    ("3. What legal bases do we rely on?",
     "<p>If you are located in the EU or UK, we rely on one or more of: your "
     "<strong>consent</strong> (which you can withdraw at any time); <strong>performance "
     "of a contract</strong>, to fulfil our obligations to you; <strong>legal "
     "obligations</strong>, such as cooperating with a regulatory body; and "
     "<strong>vital interests</strong>, where necessary to protect someone&rsquo;s safety.</p>"
     "<p>If you are located in Canada, we rely on your express or implied consent. In "
     "limited, legally-permitted circumstances (for example fraud prevention, a witness "
     "statement, or a court order) we may process information without consent, as "
     "allowed under Canadian law.</p>"),
    ("4. When and with whom do we share your information?",
     "<p>We use service providers to run the studio, and they handle your information only "
     "for that purpose: <strong>Stripe</strong> (card payments), <strong>Understory</strong> "
     "(workshop bookings and payments), <strong>Google</strong> (email, documents and "
     "spreadsheets, where enquiries and orders are kept) and <strong>Bokio</strong> "
     "(bookkeeping). We do not sell your information.</p>"
     "<p>We may share your information during a business transfer, for example, in "
     "connection with a merger, sale of company assets, financing, or acquisition of "
     "all or part of the business.</p>"),
    ("5. Do we use cookies and other tracking technologies?",
     "<p>We may use cookies and similar technologies to keep our Services secure, "
     "remember your preferences, and support basic site functions. Third parties and "
     "service providers may also use tracking technologies on our Services for "
     "analytics and advertising.</p>"),
    ("6. How long do we keep your information?",
     "<p>We keep your personal information only for as long as necessary for the "
     "purposes set out in this notice, unless a longer period is required by law (for "
     "example, tax or accounting requirements). Once there is no ongoing need to "
     "process it, we delete or anonymise it, or, where that isn&rsquo;t possible, such "
     "as information held in backup archives. We securely store it and restrict any "
     "further use until deletion is possible.</p>"),
    ("7. Do we collect information from minors?",
     "<p>We do not knowingly collect data from, or market to, children under 18 years "
     "of age. By using our Services, you represent that you are at least 18, or that "
     "you are a parent or guardian consenting on behalf of a minor dependant. If we "
     "learn that we have collected personal information from someone under 18, we will "
     "deactivate the account and take reasonable steps to delete that data. If you "
     "become aware of any data we may have collected from a child, please contact us "
     "at <a href=\"mailto:info@enperfeitas.com\">info@enperfeitas.com</a>.</p>"),
    ("8. What are your privacy rights?",
     "<p>If you are located in the EEA, UK, Switzerland, or Canada, you may have the "
     "right to: access and obtain a copy of your personal information; request "
     "correction or deletion; restrict how your information is processed; request data "
     "portability; and object to certain automated decision-making. You can exercise "
     "these rights, or withdraw consent, at any time by contacting us at "
     "<a href=\"mailto:info@enperfeitas.com\">info@enperfeitas.com</a>. If you are in the "
     "EEA or UK, you also have the right to complain to your data protection "
     "authority; in Switzerland, to the Federal Data Protection and Information "
     "Commissioner.</p>"
     "<p>You can unsubscribe from marketing emails at any time using the unsubscribe "
     "link in those emails, or by contacting us. We may still send non-marketing, "
     "service-related messages, such as those necessary to fulfil an order.</p>"),
    ("9. Do-Not-Track signals",
     "<p>No uniform standard for Do-Not-Track (DNT) browser signals currently exists, "
     "so we do not respond to them. If a standard is adopted that we&rsquo;re required to "
     "follow, we will update this notice to reflect that.</p>"),
    ("10. Do we make updates to this notice?",
     "<p>Yes. We may update this Privacy Notice from time to time to stay compliant "
     "with relevant laws. The &ldquo;Last updated&rdquo; date at the top reflects the most "
     "recent revision, and we&rsquo;ll note any material changes.</p>"),
    ("11. How can you contact us about this notice?",
     "<p>Email: <a href=\"mailto:info@enperfeitas.com\">info@enperfeitas.com</a><br>"
     "Or by post: Enperfeitas, Gudmundr&aring;gatan 10, V&auml;llingby, Stockholm 16243, "
     "Sweden</p>"),
    ("12. How can you review, update, or delete your data?",
     "<p>Depending on the laws that apply to you, you may have the right to request "
     "access to the personal information we hold about you, ask us to correct "
     "inaccuracies, or request deletion. To make such a request, please contact us at "
     "<a href=\"mailto:info@enperfeitas.com\">info@enperfeitas.com</a>.</p>"),
])
body = f"""
<section class="page-header wrap">
  <h1>Privacy Policy</h1>
  <p>Last updated: November 23, 2026</p>
</section>
<section>
  <div class="wrap" style="max-width:720px;">
    <p>This Privacy Notice for Enperfeitas (&ldquo;we,&rdquo; &ldquo;us,&rdquo; or &ldquo;our&rdquo;) describes how and why we might access, collect, store, use, and/or share your personal information when you use our Services, including when you visit enperfeitas.com, or engage with us in other related ways, such as marketing or events.</p>
    <p>Reading this notice will help you understand your privacy rights and choices. If you do not agree with our policies and practices, please do not use our Services. If you have any questions or concerns, please contact us at <a href="mailto:info@enperfeitas.com">info@enperfeitas.com</a>.</p>
    <div class="faq-list">
      {privacy_sections}
    </div>
  </div>
</section>
"""
# Dec 2026: the generated notice above is no longer published. It described things
# the site does not do (user accounts, analytics, advertising trackers). The new,
# accurate policy is written right below. Delete the old text once Suzete has
# approved the new one.
# page("privacy-policy.html", "Privacy Policy | Enperfeitas Studio", "Enperfeitas Studio privacy policy: what information we collect, how it's used, and your rights.", body)

# ---------------------------------------------------------------- PRIVACY POLICY (Dec 2026)
# Written from what the studio really does (checked in the website code, the
# Google Apps Script automation and the Desk on 11 Dec 2026). If something
# changes (a new service, a new form, analytics), change this text too.
# Periods marked "proposed" in LEGAL-AUDIT-2026-12.md are Suzete's to confirm.
COMPANY_HTML = ("Enperfeitas Studio, Gudmundr&aring;gatan 10, 162 43 V&auml;llingby, Sweden. "
                "VAT no. SE920423738301. Email <a href=\"mailto:info@enperfeitas.com\">info@enperfeitas.com</a>.")

privacy_sections = accordion([
    ("1. Who is responsible for your data",
     f"<p>{COMPANY_HTML}</p>"
     "<p>Enperfeitas is a one-person studio run by Suzete. I am the data controller for "
     "the personal data described here. Write to me about anything on this page.</p>"),
    ("2. When you write to me or send a request",
     "<p>When you email me, use the contact form, the &ldquo;Begin a commission&rdquo; questions "
     "or the &ldquo;Design your own book&rdquo; page, your message reaches me as an ordinary "
     "email, sent from your own email program. These forms do not store anything on a "
     "server. I receive your name, email address, what you write and anything else you "
     "choose to include (such as a phone number or the date you need something).</p>"
     "<p><strong>Why:</strong> to answer you and, if you want, to plan and quote for your "
     "piece or booking. <strong>Legal basis:</strong> taking steps at your request before "
     "an agreement, and my legitimate interest in answering messages.</p>"
     "<p>Emails are sorted into groups (such as &ldquo;Question&rdquo; or &ldquo;To ship&rdquo;) "
     "by simple rules in a script in my own Google account, shown as labels in Gmail. To keep "
     "track of what needs an answer, a private spreadsheet notes only the sender&rsquo;s name, "
     "the subject, the dates and a link to the conversation, not the message itself. Finished "
     "items are removed from that list after 30 days.</p>"
     "<p>I sometimes use an AI writing assistant (Claude, by Anthropic) to help me draft a "
     "reply. When I do, the text of the message I am answering is processed by that service "
     "to produce the draft. I always read and send every reply myself.</p>"
     "<p><strong>How long:</strong> as long as we are in contact about your request, and "
     "then up to 24 months, so I can find our conversation if you come back. If the request "
     "becomes an order, see section 3.</p>"),
    ("3. When you buy, book or pay",
     "<p>Payments go through <strong>Stripe</strong> (online), <strong>Zettle by PayPal</strong> "
     "(card payments in the studio) and <strong>Understory</strong> (workshop bookings and "
     "gift cards). Some sessions are booked through <strong>Acuity Scheduling</strong>. They "
     "receive what they need to take the payment or booking: your name, email address, "
     "payment details and, for goods that are sent, your delivery address. I never see or "
     "store your card number.</p>"
     "<p>I keep a record of each sale (what, when, how much, and your name and email) in my "
     "own sales records and in my bookkeeping (<strong>Bokio</strong>). When you buy a PDF "
     "guide, an automatic email sends you the file. After a workshop you get one follow-up "
     "email about that workshop. These are service emails, not marketing.</p>"
     "<p><strong>Legal basis:</strong> to fulfil our agreement, and the law (bookkeeping). "
     "<strong>How long:</strong> bookkeeping records are kept for seven years, as Swedish "
     "law (Bokf&ouml;ringslagen) requires. Delivery addresses stay with Stripe or Zettle and "
     "are not copied into my records.</p>"),
    ("4. The newsletter",
     "<p>The newsletter runs on <strong>Substack</strong>. When you subscribe, Substack "
     "handles your email address under "
     "<a href=\"https://substack.com/privacy\" target=\"_blank\" rel=\"noopener\">its own "
     "privacy policy</a>, and I can see the list of subscribers. <strong>Legal basis:</strong> "
     "your consent. You can unsubscribe at any time with the link at the bottom of every "
     "newsletter. The sign-up box on the Newsletter page only loads from Substack after you "
     "click to show it.</p>"),
    ("5. Bidding rounds",
     "<p>If you sign up for an Artisan Edition bidding round, I keep your name and email "
     "address in a private spreadsheet for that round only, to send you the invitation. "
     "Only your first name is shown next to your bids. <strong>Legal basis:</strong> your "
     "consent. <strong>How long:</strong> the sign-up list is deleted after each round; if "
     "you win, the sale is kept as in section 3.</p>"),
    ("6. Reviews and kind words",
     "<p>If you send me a review or kind words about your piece or workshop, I may show it "
     "on this website or on Instagram, with your first name, only after asking you. You can "
     "ask me to take it down at any time.</p>"),
    ("7. Visiting this website",
     "<p>This website has <strong>no analytics, no advertising and no tracking</strong>. It "
     "is a set of plain pages hosted by <strong>GitHub Pages</strong>. Like any web host, "
     "GitHub records the IP address of each visit in its server logs to keep the service "
     "secure; I cannot see those logs. The fonts are served from this site, not from "
     "Google.</p>"
     "<p>A few pages remember things in your own browser so they work as you expect, for "
     "example your answers on the commission questions so you can finish later. That "
     "information stays on your device and is never sent to me. The "
     "<a href=\"cookie-policy.html\">Cookie Policy</a> lists each one.</p>"
     "<p>Links to Instagram, Facebook, Substack, Stripe, Understory and Google Forms take "
     "you to those services, where their own privacy policies apply.</p>"),
    ("8. Who else handles your data",
     "<p>Only the services named on this page, each for the purpose described: Google "
     "(email, spreadsheets and the scripts that sort them), Anthropic (help drafting "
     "replies), Stripe, Zettle by PayPal, Understory, Acuity Scheduling, Bokio, Substack "
     "and GitHub. I do not sell your data or share it for advertising.</p>"
     "<p>Some of these companies are based in the United States or use providers there. "
     "Transfers outside the EU/EEA are covered by the EU&ndash;US Data Privacy Framework or "
     "by the European Commission&rsquo;s standard contractual clauses.</p>"),
    ("9. Your rights",
     "<p>You have the right to see the data I hold about you, to have it corrected or "
     "deleted, to limit or object to how I use it, to receive it in a portable format, and "
     "to withdraw any consent at any time. Write to "
     "<a href=\"mailto:info@enperfeitas.com\">info@enperfeitas.com</a>; I answer within "
     "one month. Some records must be kept by law (bookkeeping), and I will tell you if "
     "that applies.</p>"
     "<p>If you think I handle your data wrongly, you can complain to the Swedish Authority "
     "for Privacy Protection (Integritetsskyddsmyndigheten, "
     "<a href=\"https://www.imy.se\" target=\"_blank\" rel=\"noopener\">imy.se</a>) or to "
     "the authority where you live.</p>"),
    ("10. Children",
     "<p>This website and the online shop are meant for adults. If you are under 18, ask a "
     "parent or guardian to get in touch with me on your behalf.</p>"),
    ("11. Changes to this policy",
     "<p>When the studio changes how it handles data, this page changes too, and the date at "
     "the top is updated.</p>"),
])
body = f"""
<section class="page-header wrap">
  <h1>Privacy Policy</h1>
  <p>Last updated: 11 December 2026</p>
</section>
<section>
  <div class="wrap" style="max-width:720px;">
    <p style="text-align:left;">This page explains, in plain words, what personal data Enperfeitas Studio receives, why, how long it is kept, who else handles it, and your rights. The short version: I only use your details to answer you, deliver what you buy or book, and keep the books. There are no trackers on this website.</p>
    <div class="faq-list">
      {privacy_sections}
    </div>
  </div>
</section>
"""
page("privacy-policy.html", "Privacy Policy | Enperfeitas Studio", "How Enperfeitas Studio handles your personal data: what is collected, why, for how long, and your rights.", body)

# ---------------------------------------------------------------- COOKIE POLICY (Dec 2026)
# Checked 11 Dec 2026: the site sets no cookies of its own and loads no
# analytics or advertising. The only third-party content that could set
# cookies (the Substack sign-up box) loads after a click. What remains is
# browser storage that is strictly necessary for a feature the visitor uses,
# which needs no consent under the Swedish Electronic Communications Act
# (LEK 9 kap. 28 §). So: no cookie banner. If analytics, a video embed, a map
# or a pixel is ever added, this changes and a consent banner is needed first.
body = """
<section class="page-header wrap">
  <h1>Cookie Policy</h1>
  <p>Last updated: 11 December 2026</p>
</section>
<section>
  <div class="wrap" style="max-width:720px;text-align:left;">
    <h2>No tracking cookies</h2>
    <p>This website sets no cookies of its own. It has no analytics, no advertising and no social-media tracking pixels, so there is nothing to accept or decline, and you will not see a cookie banner here.</p>
    <h2>What a few pages remember in your browser</h2>
    <p>Some pages store a small note in your own browser (called &ldquo;local storage&rdquo;) so that a feature you are using works. It never leaves your device and is not sent to me or anyone else. You can clear it at any time in your browser settings.</p>
    <div class="table-scroll">
    <table class="simple-table">
      <thead><tr><th scope="col">Page</th><th scope="col">What is remembered</th><th scope="col">How long</th></tr></thead>
      <tbody>
        <tr><td>Begin a commission</td><td>Your answers, so you can come back and finish later</td><td>Until you send them or clear your browser</td></tr>
        <tr><td>Bidding</td><td>Your personal bidding code from the invitation link, so you stay signed in to the round</td><td>Until you close the tab</td></tr>
        <tr><td>Bidding</td><td>A copy of the piece&rsquo;s details, so the page loads faster</td><td>Until you clear your browser</td></tr>
        <tr><td>Free tools</td><td>Whether you closed the &ldquo;support the tools&rdquo; note or already gave, and when it was last shown, so it does not keep appearing</td><td>Until you clear your browser</td></tr>
      </tbody>
    </table>
    </div>
    <h2>Other services</h2>
    <p>The newsletter sign-up box comes from Substack. It only loads after you click &ldquo;Show the sign-up box&rdquo;, and from then on Substack may set its own cookies, described in <a href="https://substack.com/privacy" target="_blank" rel="noopener">Substack&rsquo;s privacy policy</a>.</p>
    <p>When you follow a link to Stripe, Understory, Instagram, Facebook or Google Forms, you leave this website, and that service&rsquo;s own cookie rules apply.</p>
    <h2>Questions</h2>
    <p>Write to <a href="mailto:info@enperfeitas.com">info@enperfeitas.com</a>. See also the <a href="privacy-policy.html">Privacy Policy</a>.</p>
  </div>
</section>
"""
page("cookie-policy.html", "Cookie Policy | Enperfeitas Studio", "Enperfeitas Studio uses no tracking cookies. What a few pages remember in your browser, and why.", body)

# ---------------------------------------------------------------- ACCESSIBILITY (Dec 2026)
body = """
<section class="page-header wrap">
  <h1>Accessibility</h1>
  <p>Last updated: 11 December 2026</p>
</section>
<section>
  <div class="wrap" style="max-width:720px;text-align:left;">
    <p>I want everyone to be able to use this website, including with a keyboard, a screen reader, zoom or high-contrast settings. The site aims to meet the Web Content Accessibility Guidelines (WCAG) 2.1, level AA.</p>
    <h2>What has been done</h2>
    <ul>
      <li>Every image has a written description.</li>
      <li>Every page can be used with a keyboard alone, with a visible focus outline and a &ldquo;Skip to content&rdquo; link at the top.</li>
      <li>Text and buttons have enough colour contrast, and nothing relies on colour alone.</li>
      <li>Form fields have labels, and required fields say so in words.</li>
      <li>Links that open a new tab say so to screen readers.</li>
      <li>Animations are switched off if your device asks for reduced motion.</li>
    </ul>
    <h2>Known limits</h2>
    <ul>
      <li>The Box Maker and Booklet Imposition tools draw diagrams that a screen reader cannot describe in full. The measurements they work out are also shown as text.</li>
      <li>Booking and payment pages are run by Understory, Stripe and Acuity. I cannot change how accessible they are.</li>
    </ul>
    <h2>Tell me if something does not work</h2>
    <p>If anything on this site is hard to use for you, write to <a href="mailto:info@enperfeitas.com">info@enperfeitas.com</a>. I will fix it if I can, or help you another way, for example by sending you the information by email.</p>
  </div>
</section>
"""
page("accessibility.html", "Accessibility | Enperfeitas Studio", "How accessible the Enperfeitas Studio website is, its known limits, and how to report a problem.", body)

# ---------------------------------------------------------------- REFUND POLICY
body = f"""
<section class="page-header wrap">
  <h1>Refunds and Returns</h1>
  <p>Last updated: November 18, 2026</p>
</section>
<section>
  <div class="wrap" style="max-width:720px;">
    <h2>Your right to change your mind: 14 days</h2>
    <p>If you are a consumer and buy from us online, you have 14 days to withdraw from your purchase without giving a reason. For goods, the 14 days start the day you receive the goods (or the last item, if you ordered several in one order).</p>
    <p>To withdraw, tell us clearly by email to <a href="mailto:info@enperfeitas.com">info@enperfeitas.com</a>, with your name and order details. You can use the form at the bottom of this page, but you do not have to. Send the goods back within 14 days of telling us.</p>
    <h2>Returning goods</h2>
    <p>You pay the cost of sending the goods back. Please pack them well. You may open and try the goods as you would in a shop, but you can be asked to cover any loss in value caused by handling beyond that. Please return them in a condition close to how you received them.</p>
    <h2>Your refund</h2>
    <p>We refund the price you paid, including the standard delivery cost you paid on the original order, within 14 days of receiving your withdrawal message. We may wait until we have the goods back or you have shown that you sent them. The refund goes to the payment method you used. If you chose a more expensive delivery than our standard option, the extra cost is not refunded.</p>
    <h2>What cannot be returned</h2>
    <ul>
      <li><strong>Custom-made or personalised items</strong>, such as bespoke books and boxes made to your specifications. These are exempt from the right of withdrawal. Your rights if something is wrong with the work are covered under <em>Faulty or damaged items</em> below.</li>
      <li><strong>Digital downloads</strong> (PDF and video guides) once delivery has started, when you have agreed at checkout to immediate delivery and accepted that this ends your right of withdrawal. If you did not give that agreement, the 14 days apply as usual.</li>
      <li><strong>Workshops on a fixed date</strong> are leisure activities booked for a specific date, so the 14-day right does not apply. Instead, our cancellation terms apply: see the workshop pages.</li>
    </ul>
    <h2>Faulty or damaged items</h2>
    <p>If an item is faulty, damaged or not what you ordered, contact us at <a href="mailto:info@enperfeitas.com">info@enperfeitas.com</a> as soon as you notice, with your name, order details and, if you can, a photo. You have three years to make a complaint, and a complaint made within two months of discovering the fault is always in time. We will repair or replace the item, or reduce the price or refund you if that is not possible. We pay the cost of returning a faulty item.</p>
    <h2>Workshops and memberships</h2>
    <p>Workshop cancellation and refund terms are shown on each workshop page. For studio memberships, if you withdraw within 14 days of buying and have already used the studio, we refund the part you have not used.</p>
    <h2>Disputes</h2>
    <p>If we cannot agree, you can take the matter to the Swedish National Board for Consumer Disputes (Allm&auml;nna reklamationsn&auml;mnden), <a href="https://www.arn.se" target="_blank" rel="noopener">arn.se</a>. Consumer advice is available from Konsumentverket and the municipal consumer advisers.</p>
    <h2>Contact</h2>
    <p>{COMPANY_HTML}</p>
    <h2>Withdrawal form</h2>
    <p>Copy this into an email to <a href="mailto:info@enperfeitas.com">info@enperfeitas.com</a> if you wish to withdraw:</p>
    <div style="border:1px solid var(--line);border-radius:10px;padding:16px 20px;background:#fafafa;">
      <p style="margin:0 0 8px;">I hereby give notice that I withdraw from my contract of sale of the following goods:</p>
      <p style="margin:0 0 8px;">Goods: ______________________</p>
      <p style="margin:0 0 8px;">Ordered on / received on: ______________________</p>
      <p style="margin:0 0 8px;">Name: ______________________</p>
      <p style="margin:0 0 8px;">Address: ______________________</p>
      <p style="margin:0;">Date: ______________________</p>
    </div>
  </div>
</section>
"""
page("refund-policy.html", "Refund Policy | Enperfeitas Studio", "Enperfeitas Studio refund and returns policy.", body)

# ---------------------------------------------------------------- SHIPPING INFO
body = f"""
<section class="page-header wrap">
  <h1>Shipping Information</h1>
</section>
<section>
  <div class="wrap">
    <h2>Where we ship</h2>
    <p>Enperfeitas currently ships to Europe, the United Kingdom, and the United States, with plans to expand.</p>
    <h2>Processing timelines</h2>
    <p>Standard orders: 3 to 7 business days. Custom orders: 3 weeks to 2 months for creation and shipment.</p>
    <h2>Notifications</h2>
    <p>You'll receive an email confirmation when your order is placed, and another when it ships.</p>
    <h2>Shipping costs</h2>
    <p>Shipping costs are calculated based on the total weight of your purchase, at the same rate PostNord charges the studio, no additional packaging fees. Alternative carriers require contacting the studio beforehand.</p>
    <h2>International fees</h2>
    <p>Customs duties may apply depending on your location relative to Sweden. The recipient is responsible for these charges.</p>
  </div>
</section>
"""
page("shipping-info.html", "Shipping Info | Enperfeitas Studio", "Enperfeitas Studio shipping information.", body)

# ---------------------------------------------------------------- TERMS OF SERVICE
body = f"""
<section class="page-header wrap">
  <h1>Terms of Service</h1>
  <p>Last updated: 11 December 2026</p>
</section>
<section>
  <div class="wrap" style="max-width:720px;">
    <p>These terms apply when you buy from Enperfeitas Studio online. They do not limit your rights as a consumer under Swedish law.</p>
    <h2>Who we are</h2>
    <p>{COMPANY_HTML}</p>
    <h2>Prices and payment</h2>
    <p>Prices are in Swedish kronor (SEK) and include VAT (moms) for consumers. Shipping costs are added at checkout. Payment is handled by Stripe. We do not see or store your card details. Your purchase is confirmed when payment is completed and you receive a confirmation email.</p>
    <h2>Delivery</h2>
    <p>Delivery times, destinations and costs are on the <a href="shipping-info.html">Shipping Info</a> page. Digital guides are sent to you by email after purchase.</p>
    <h2>Right of withdrawal</h2>
    <p>Consumers have 14 days to withdraw from an online purchase without giving a reason. Custom-made items, digital downloads that have been delivered with your agreement, and workshops on a fixed date are exceptions. Everything you need to know, including how to withdraw and a withdrawal form, is on the <a href="refund-policy.html">Refunds and Returns</a> page.</p>
    <h2>Faulty goods and complaints</h2>
    <p>Goods must match what we have described. If something is faulty, you have three years to make a complaint, and a complaint made within two months of finding the fault is always in time. See <a href="refund-policy.html">Refunds and Returns</a> for how to contact us and what we do.</p>
    <h2>Bespoke work</h2>
    <p>Bespoke books and boxes are made to your specifications under a written agreement that sets out the design, price, deposit and delivery time. Those terms apply together with these terms. Your rights as a consumer, including your rights if the finished work is faulty, remain.</p>
    <h2>Workshops</h2>
    <p>Workshop booking and cancellation terms are shown on each workshop page. We may cancel a workshop because of illness or too few participants, and if we do, you receive a full refund.</p>
    <h2>Bidding rounds</h2>
    <p>Artisan Edition pieces are offered in invitation-only bidding rounds. The rules for each round are shown on the <a href="bidding.html">bidding page</a>. A bidding round is not a public auction, so if you win a finished piece and pay for it, the 14-day right of withdrawal applies as for any online purchase. Pieces made to your own wishes are custom-made, as described under Bespoke work.</p>
    <h2>Tools and product safety</h2>
    <p>Bookbinding tools such as awls, needles, knives and the punching cradle have sharp points or edges. Use them as shown in the guides, keep them away from children, and store them safely. Manufacturer and seller: Enperfeitas Studio, Gudmundr&aring;gatan 10, 162 43 V&auml;llingby, Sweden, <a href="mailto:info@enperfeitas.com">info@enperfeitas.com</a>.</p>
    <h2>Reviews</h2>
    <p>The reviews on this website were written by people who took a workshop or bought from the studio, and each one matches a real booking or order. They are not paid for.</p>
    <h2>Guides, tools and content</h2>
    <p>Digital guides and the free tools are for your personal use. Please do not copy, resell or share the guides. The text, photographs, illustrations and designs on this website belong to Enperfeitas Studio unless another creator is named, and may not be used without permission. Pieces made with a technique developed by another bookbinder are credited to them. The free tools are offered as they are, without any guarantee that they suit your purpose.</p>
    <h2>Personal data</h2>
    <p>How we handle your personal data is described in our <a href="privacy-policy.html">Privacy Policy</a>.</p>
    <h2>Disputes and applicable law</h2>
    <p>Swedish law applies. If you are a consumer in another country, the mandatory consumer protection rules in the country where you live still apply. If we cannot resolve a complaint, you can take it to the Swedish National Board for Consumer Disputes (Allm&auml;nna reklamationsn&auml;mnden), <a href="https://www.arn.se" target="_blank" rel="noopener">arn.se</a>.</p>
    <h2>Questions</h2>
    <p>Write to us at <a href="mailto:info@enperfeitas.com">info@enperfeitas.com</a>.</p>
  </div>
</section>
"""
page("terms-of-service.html", "Terms of Service | Enperfeitas Studio", "Enperfeitas Studio terms of service.", body)

# ---------------------------------------------------------------- 404
# The live site's 404 has real on-brand personality (bookbinding puns, in
# Suzete's own voice) -- our previous build used generic placeholder copy
# ("Page not found... Try the homepage") that could belong to any site.
# Reproducing the live copy here isn't just fidelity, it's a real UX
# upgrade too: a distinctive, charming 404 reassures a lost visitor they're
# still in the right place, instead of reading as a broken/abandoned site.
body = f"""
<section class="page-header wrap" style="padding:110px 0 90px;">
  <h1>Oops! This page is Unbound!</h1>
  <div style="max-width:520px;margin:0 auto;">
    <p>Just like a book missing a page, we couldn&rsquo;t find the one you&rsquo;re looking for.</p>
    <p>Hey there, book lover! It seems you&rsquo;ve stumbled upon a page that&rsquo;s yet to be bound in my collection. While my expertise lies in binding beautiful books, sometimes even I lose a page or two in the vast library of the internet.</p>
    <p>But don&rsquo;t worry, I&rsquo;ve got plenty of threads and glue to fix things up!</p>
  </div>
  <p style="margin-top:24px;"><a class="btn" href="index.html">Bind me back to the homepage!</a></p>
</section>
"""
page("404.html", "Page Not Found | Enperfeitas Studio", "Oops! This page is Unbound, but we've got plenty of threads and glue to fix things up.", body)

print("legal / 404 pages done")

# ---------------------------------------------------------------- IMAGE MANIFEST
_still_missing = [
    (filename, label, pg, source) for (filename, label, pg, source) in IMAGE_MANIFEST
    if not os.path.exists(os.path.join(DIST, "images", filename))
]
with open(os.path.join(os.path.dirname(DIST), "IMAGE-MANIFEST.md"), "w", encoding="utf-8") as f:
    f.write("# Image manifest\n\n")
    f.write(f"{len(IMAGE_MANIFEST) - len(_still_missing)} of {len(IMAGE_MANIFEST)} photo slots are already filled in. The table below lists only what's still a placeholder. I pulled the real image URLs straight from your live site, so filling one in is just: click the link, save the file, rename it to match, drop it in `website/images/`. The placeholder disappears automatically, no code changes needed.\n\n")
    f.write("| Page | What the photo shows | Save as | Download |\n|---|---|---|---|\n")
    for filename, label, pg, source in _still_missing:
        clean_label = label.replace(", ", "-").replace("&rsquo;", "'")
        link = f"[Original]({source})" if source else "_(not found. See note below)_"
        f.write(f"| {pg} | {clean_label} | `images/{filename}` | {link} |\n")
    f.write(
        "\nTip: right-click each \"Original\" link and choose **Save Link As…**, saving it with the exact "
        "filename from the **Save as** column. A couple of the source files are `.png`/`.webp` rather than "
        "`.jpg`. That's fine, just keep the filename from this table exactly as written and the browser will "
        "save it correctly regardless of the source format.\n"
    )
print(f"image manifest: {len(IMAGE_MANIFEST)} entries, {len(_still_missing)} still missing, {sum(1 for *_, s in _still_missing if s)} with direct links")

# ---------------------------------------------------------------- STRIPE SHOP SETUP GUIDE
with open(os.path.join(os.path.dirname(DIST), "STRIPE-SHOP-SETUP.md"), "w", encoding="utf-8") as f:
    f.write("# Shop & digital delivery\n\n")
    if SHOP_PAUSED:
        f.write(
            "## The shop is paused\n\n"
            "Every \"Buy now\" button currently falls back to a pre-filled email instead of "
            "taking a real payment, all 18 Payment Links (7 products + 11 size variants) were "
            "created on the wrong Stripe account, so checkout is paused until they're recreated "
            "on the right one.\n\n"
            "**To fix it:** in the *correct* Stripe account, recreate each Payment Link below "
            "(same steps as before: **Payment links → +New → +Add a new product**, set the "
            "name/price, **Create link**), then send me the new links and I'll wire them back in "
            "and flip the shop back on (`SHOP_PAUSED = False` in `build.py`).\n\n"
            "| Product | Price |\n|---|---|\n"
        )
        for p in PRODUCTS:
            if p.get("variant_options"):
                for v in p["variant_options"]:
                    f.write(f"| {p['name']}, {v['label']} | (set in the correct account) |\n")
            else:
                f.write(f"| {p['name']} | {p['price']} |\n")
        f.write("\n")
    else:
        f.write(
            "## The shop is live\n\n"
            "\"Buy now\" buttons on the Shop page are connected to real Stripe Payment Links on the "
            "correct account. If any sizes are still waiting on a link, they're listed under "
            "\"Size variants still needed\" below.\n\n"
        )
    f.write(
        "## Digital tutorials\n\n"
        "Stripe Payment Links take the payment but do not deliver the file. After each sale "
        "Stripe notifies you, and you email the PDF to the buyer.\n\n"
        "The PDFs are NOT stored in this repository: it is public, so anything in it can be "
        "downloaded without paying. `.gitignore` blocks `downloads/` and `*.pdf`. Keep the "
        "master copies outside the repository (for example in "
        "`Documents\\Enperfeitas-private-downloads\\`).\n\n"
        "Each tutorial also has a hidden thank-you page. It is optional: if you set a Payment "
        "Link to redirect there (**Payment links**, open the link, **Edit**, **After payment**, "
        "**Don't show confirmation page**), the buyer sees \"This file is still being added\" "
        "and your email address, because there is no file to download. If you do not use the "
        "redirect, the buyer sees Stripe's own confirmation page. Either way you send the PDF "
        "by email.\n\n"
        "| Product | Optional redirect page |\n|---|---|\n"
    )
    for slug, name, ext, page_filename in DOWNLOAD_MANIFEST:
        f.write(f"| {name} | `https://enperfeitas.com/{page_filename}` |\n")

    f.write(
        "\n**Why the PDFs are kept out of the repository:** a public GitHub repository, and "
        "everything in its history, can be downloaded by anyone. A paid file placed there is "
        "free to anyone who guesses or finds its name. If real access control is ever needed, "
        "use a delivery tool (such as SendOwl) or private storage with expiring links.\n\n"
    )
    if SHOP_PAUSED:
        f.write(
            "## Size variants\n\nCovered above. The size picker on Spacers and Corner Cutting "
            "Jig needs a fresh Payment Link per size on the correct account, same as every other "
            "product right now.\n\n"
        )
    else:
        _missing_variants = [
            (p["name"], [v["label"] for v in p["variant_options"] if not v["stripe_link"]])
            for p in PRODUCTS if p.get("variant_options")
        ]
        _missing_variants = [(name, labels) for name, labels in _missing_variants if labels]
        if _missing_variants:
            f.write(
                "## Size variants still needed\n\n"
                "A single Payment Link can only charge one fixed price. It can't show a dropdown "
                "that changes the price per size. The Shop page has a size picker for both variant "
                "products, but each size below still needs its own Payment Link before it charges "
                "automatically; until then, picking that size falls back to a pre-filled email "
                "instead.\n\n"
                "For each size: **Payment links → +New → +Add a new product**, name it so you can "
                "tell it apart later (e.g. \"Bookbinding Spacers, 10mm\"), set its price, **Create "
                "link**, then send me the size and its link so I can wire it in.\n\n"
                "| Product | Sizes still needing their own link |\n|---|---|\n"
            )
            for name, labels in _missing_variants:
                f.write(f"| {name} | {', '.join(labels)} |\n")
            f.write("\n")
        else:
            f.write(
                "## Size variants\n\n"
                "A single Payment Link cannot show a dropdown where each choice has a different "
                "price. What Stripe can do: (a) one link per size, so every price is exact; or (b) "
                "one link with a \"Dropdown\" custom field (**Add custom fields**), which only "
                "records the choice and does not change the price, so a pricier size needs a "
                "manual follow-up. Use (b) only if every size costs the same.\n\n"
                "Right now: the Spacers and the Corner Cutting Jig both use (b) for the single "
                "pieces (one link, size chosen at Stripe checkout), plus a separate link for the "
                "complete set (all 6 spacers, or all three jig sizes).\n\n"
            )
    f.write(
        "## Photos still needed\n\n"
        "The product photos are the same self-healing placeholders as the rest of the site. See "
        "`IMAGE-MANIFEST.md` for the filenames and direct links to the originals.\n"
    )
print("wrote STRIPE-SHOP-SETUP.md")


# ---------------------------------------------------------------- SITEMAP + ROBOTS
# Public pages only. Left out on purpose: 404, bidding, order-confirmed,
# design-your-book (disconnected for now) and the paid download pages, which
# are all noindex.
SITEMAP_PAGES = ["index", "about", "studio", "studio-membership", "workshops",
                 "book-workshop-space", "collectibles", "bespoke-binding",
                 "bespoke-boxes", "latest-work", "shop", "newsletter", "tools",
                 "box-maker", "booklet-imposition", "onboarding", "contact",
                 "shipping-info", "refund-policy", "privacy-policy", "cookie-policy",
                 "terms-of-service", "accessibility"]
with open(os.path.join(DIST, "sitemap.xml"), "w", encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    for _s in SITEMAP_PAGES:
        _loc = "https://enperfeitas.com/" if _s == "index" else f"https://enperfeitas.com/{_s}.html"
        f.write(f"  <url><loc>{_loc}</loc></url>\n")
    f.write("</urlset>\n")
with open(os.path.join(DIST, "robots.txt"), "w", encoding="utf-8") as f:
    f.write("User-agent: *\nAllow: /\n\nSitemap: https://enperfeitas.com/sitemap.xml\n")
print("wrote sitemap.xml and robots.txt")

# ---------------------------------------------------------------- REDIRECTS FROM THE OLD SQUARESPACE ADDRESSES
# GitHub Pages cannot do server redirects, so each old address that Google still
# lists as 404 gets a small folder/index.html that points (meta refresh + canonical
# + script) to the closest current page. "" means the home page. The root folder
# is mirrored by hand, like the pages.
OLD_URL_REDIRECTS = {
    "studio-1": "studio.html", "bespokebinding": "bespoke-binding.html", "bespokeboxes": "bespoke-boxes.html",
    "hyra-studio": "book-workshop-space.html", "bookworkshopspace": "book-workshop-space.html",
    "2023-2024work": "latest-work.html", "gallery": "latest-work.html",
    "unique-collectibles": "collectibles.html", "arteditions": "collectibles.html",
    "aboutus": "about.html", "folderaboutus": "about.html", "suzete": "about.html",
    "home": "", "choose-workshop": "workshops.html", "team-marmorering-forslag": "workshops.html",
    "shiping-info": "shipping-info.html", "join-the-community": "newsletter.html",
    "enperfeitas-store": "shop.html", "enperfeitas-store/tutorials": "shop.html", "enperfeitas-store/templates": "shop.html",
    "enperfeitas-store/p/gonetbeige": "collectibles.html", "enperfeitas-store/p/gonetjam": "collectibles.html",
    "enperfeitas-store/p/gonetochre": "collectibles.html", "enperfeitas-store/p/a6gold": "collectibles.html",
    "enperfeitas-store/p/a6ochre": "collectibles.html",
    "enperfeitas-store/p/hardcover-notebook-lightcoral": "collectibles.html",
    "enperfeitas-store/p/hardcover-notebook-darkblue": "collectibles.html",
    "enperfeitas-store/p/enperfeitaszine1": "shop.html", "enperfeitas-store/p/free-undated-monthly-planner": "shop.html",
    "enperfeitas-store/p/bespoke-handmade-book": "bespoke-binding.html", "enperfeitas-store/p/box05": "bespoke-boxes.html",
    "enperfeitas-store/p/punchingcradlediy": "shop.html", "enperfeitas-store/p/punchingcradle": "shop.html",
    "enperfeitas-store/p/spacers": "shop.html", "enperfeitas-store/p/corner-cutting-jig": "shop.html",
    "enperfeitas-store/p/bookbindingtoolskit": "shop.html", "enperfeitas-store/p/concertina-tutorial": "shop.html",
    "enperfeitas-store/bespoke": "bespoke-binding.html", "enperfeitas-store/p/box02": "bespoke-boxes.html",
}
for _old, _new in OLD_URL_REDIRECTS.items():
    _t = "https://enperfeitas.com/" + _new
    _dir = os.path.join(DIST, *_old.split("/"))
    os.makedirs(_dir, exist_ok=True)
    with open(os.path.join(_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(
            '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<title>This page has moved | Enperfeitas Studio</title>\n'
            f'<link rel="canonical" href="{_t}">\n<meta http-equiv="refresh" content="0; url={_t}">\n'
            f'<script>location.replace("{_t}");</script>\n</head><body style="font-family:Arial,Helvetica,sans-serif;padding:40px;">'
            f'<p>This page has moved. <a href="{_t}">Continue to the new page</a>.</p></body></html>\n'
        )
print(f"wrote {len(OLD_URL_REDIRECTS)} redirect pages")

# ---------------------------------------------------------------- JOIN THE NEXT ROUND
# The page behind the link in the "Would you like to join the next round?" email.
# Unlisted and noindex. It reads and saves the answer through the Google Apps
# Script (apps-script/Code.gs: roundinfo and respond), nothing is stored here.
# Styled by css/join-round.css; the behaviour is js/join-round.js.
body = '''
<main class="jr" id="main">
  <div class="jr-wrap">
    <p class="jr-kicker">Invitation-only bidding</p>
    <h1 class="jr-title">Will you join the next round?</h1>

    <div class="jr-card">
      <div id="jr-loading" class="jr-skeleton" aria-hidden="true">
        <span></span><span></span><span></span>
        <span class="jr-sk-btn"></span><span class="jr-sk-btn"></span>
      </div>
      <noscript><p class="jr-problem">This page needs JavaScript to save your answer. Please reply to the email instead, and I will note it down for you.</p></noscript>

      <div id="jr-problem" class="jr-problem" hidden>
        <p id="jr-problem-text"></p>
        <a class="jr-btn" href="mailto:info@enperfeitas.com?subject=The%20next%20bidding%20round" style="text-decoration:none;">Reply by email</a>
      </div>

      <div id="jr-choose" hidden>
        <p class="jr-hello" id="jr-hello"></p>
        <p class="jr-lead">A new round of bidding is coming, and I would love for you to take part again. One tap is enough, and you can change your mind later with the same link.</p>
        <p class="jr-chip" id="jr-chip" hidden></p>
        <p class="jr-invited" id="jr-invited" hidden>You have already been sent an invitation for this round.</p>
        <div class="jr-choice" id="jr-yes-row">
          <button class="jr-btn jr-btn--primary" id="jr-yes" type="button">Yes, include me</button>
          <p class="jr-note">I will email you an invitation before bidding opens.</p>
        </div>
        <div class="jr-choice" id="jr-no-row">
          <button class="jr-btn" id="jr-no" type="button">Not this round</button>
          <p class="jr-note">I will ask you again before the next round.</p>
        </div>
        <div class="jr-remove">
          <button class="jr-link" id="jr-remove" type="button">Remove me from the list</button>
          <p class="jr-note">I will not email you about bidding again.</p>
        </div>
        <p class="jr-error" id="jr-error" role="alert" hidden></p>
      </div>

      <div id="jr-done" class="jr-done" hidden>
        <div class="jr-done-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></div>
        <h2 class="jr-done-title" id="jr-done-title" tabindex="-1"></h2>
        <p class="jr-done-text" id="jr-done-text"></p>
        <button class="jr-link" id="jr-change" type="button">Change my answer</button>
      </div>
    </div>

    <p class="jr-sign">Suzete<span>Enperfeitas Studio</span></p>
    <p class="jr-privacy">Your answer is saved straight away. I only use your email address for this bidding list. <a href="privacy-policy.html">Privacy Policy</a></p>
    <p class="jr-sr" role="status" id="jr-status"></p>
  </div>
</main>

<script src="js/join-round.js" defer></script>
'''
page("join-round.html", "Join the next round | Enperfeitas Studio",
     "Answer whether you would like to be invited to the next round of bidding at Enperfeitas Studio.",
     body, active=None, robots="noindex, nofollow", extra_css="join-round.css",
     extra_head='<link rel="preconnect" href="https://script.google.com" crossorigin>\n<link rel="preconnect" href="https://script.googleusercontent.com" crossorigin>\n')
