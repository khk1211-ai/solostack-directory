#!/usr/bin/env python3
"""
SoloStack Directory — static site generator.

No third-party dependencies. Reads data/tools.json and assets/, writes dist/.

Usage:
    python3 build.py                     # build with the default base URL
    python3 build.py --base-url https://example.com
    python3 build.py --check-only        # validate an existing dist/

The build fails (exit code 1) if any internal link is broken, a page is
orphaned, structured data does not parse, or a page is missing required tags.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import posixpath
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
DATA_PATH = ROOT / "data" / "tools.json"
CSS_PATH = ROOT / "assets" / "styles.css"
JS_PATH = ROOT / "assets" / "app.js"

DEFAULT_BASE_URL = "https://khk1211-ai.github.io/solostack-directory"

# --------------------------------------------------------------------------
# Data loading
# --------------------------------------------------------------------------

raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
META = raw["meta"]
CATEGORIES = raw["categories"]
TOOLS = raw["tools"]
ALT_PAGES = raw["alternatives_pages"]

TOOLS_BY_SLUG = {t["slug"]: t for t in TOOLS}
CATS_BY_SLUG = {c["slug"]: c for c in CATEGORIES}
ALT_BY_SLUG = {p["slug"]: p for p in ALT_PAGES}
BASE_URL = DEFAULT_BASE_URL

# The 404 page is served by GitHub Pages for any unknown path, so its links must
# not depend on the depth of the URL the visitor typed. It renders root-absolute
# hrefs (with the base path of BASE_URL) instead of relative ones.
ROOT_ABSOLUTE = False

# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------


def esc(value) -> str:
    """Escape text for HTML content and attribute values."""
    return html.escape(str(value), quote=True)


def base_path() -> str:
    """Path component of BASE_URL, e.g. '/solostack-directory' for a project site."""
    return urlsplit(BASE_URL).path.rstrip("/")


def root_href(target: str) -> str:
    """Root-absolute href that resolves the same at any URL depth."""
    if target in ("", "index.html"):
        return base_path() + "/"
    return base_path() + "/" + target


def href(target: str, page: str) -> str:
    """URL from the page at `page` to the file at `target`."""
    if target in ("", "index.html"):
        target = "index.html"
    if ROOT_ABSOLUTE:
        return root_href(target)
    base_dir = posixpath.dirname(page) or "."
    rel = posixpath.relpath(target, base_dir)
    return rel


def abs_url(path: str) -> str:
    if path in ("", "index.html"):
        return BASE_URL + "/"
    return BASE_URL + "/" + path


def plain(text: str) -> str:
    """Strip tags for word counts and descriptions."""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()


def page_title(core: str, brand: bool = True) -> str:
    """Keep the <title> under ~62 characters; the brand is optional padding."""
    suffix = f" | {META['site_name']}"
    if brand and len(core) + len(suffix) <= 62:
        return core + suffix
    return core


def truncate(text: str, limit: int = 155) -> str:
    text = plain(text)
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0].rstrip(",.;:")
    return cut + "…"


def initials(name: str) -> str:
    name = name.replace("by Vercel", "").strip()
    parts = [p for p in re.split(r"[\s.]+", name) if p]
    if not parts:
        return "S"
    if len(parts) == 1:
        return parts[0][0].upper()
    return (parts[0][0] + parts[1][0]).upper()


def category_of(tool: dict) -> dict:
    return CATS_BY_SLUG[tool["category"]]


def tools_in(category_slug: str) -> list[dict]:
    return [t for t in TOOLS if t["category"] == category_slug]


def pages_for_tool(slug: str) -> list[dict]:
    return [p for p in ALT_PAGES if p["target"] == slug]


MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]


def pretty_date(iso: str) -> str:
    year, month, day = iso.split("-")
    return f"{MONTH_NAMES[int(month) - 1]} {int(day)}, {year}"


def checked_date(tool: dict) -> str:
    """The date this tool's own prices were checked, if it differs from the sweep."""
    verified = tool.get("verified")
    if not verified:
        return META["price_checked"]
    return pretty_date(verified)


def price_label(tool: dict) -> str:
    price = tool.get("entry_price") or ""
    if price in ("", "$0"):
        return "Free" if tool["free_tier"] else "Paid"
    return price


def free_label(tool: dict) -> str:
    return "Free tier" if tool["free_tier"] else "No free tier"


def affiliate_label(tool: dict) -> str:
    status = tool["affiliate"]["status"]
    return {
        "active": "Active",
        "paused": "Paused",
        "none": "No public program",
        "creator-only": "Creators only",
        "partner-program": "Partner program",
        "unverified": "Unverified",
    }.get(status, status.title())


def affiliate_detail(tool: dict) -> str:
    aff = tool["affiliate"]
    note = aff.get("disclosure_note")
    if not note:
        return aff["details"]
    return f"{aff['details'].rstrip(' .')}. {note}"


def score_text(tool: dict) -> str:
    return f'{tool["score"]:.1f}'


# --------------------------------------------------------------------------
# The site's own playbook (lead magnet)
# --------------------------------------------------------------------------


def lead_magnet() -> dict:
    return META.get("lead_magnet") or {}


def lm_links(lm: dict) -> tuple[str, str]:
    free = esc(lm["free_url"])
    paid = esc(lm["paid_url"])
    return free, paid


def lm_banner() -> str:
    """Full-width CTA used on the homepage, between the featured picks and the tools."""
    lm = lead_magnet()
    if not lm:
        return ""
    free, paid = lm_links(lm)
    return f"""<section class="section" id="playbook">
  <div class="wrap">
    <div class="lm-banner">
      <div>
        <span class="badge badge-free">{esc(lm['badge'])}</span>
        <h2>{esc(lm['title'])}</h2>
        <p>{esc(lm['summary'])}</p>
        <p class="lm-note">{esc(lm['note'])}</p>
      </div>
      <div class="lm-actions">
        <a class="btn btn-primary" href="{free}" rel="noopener" target="_blank">{esc(lm['free_cta'])} &rarr;</a>
        <a class="btn" href="{paid}" rel="noopener" target="_blank">{esc(lm['paid_cta'])} &rarr;</a>
      </div>
    </div>
  </div>
</section>"""


def lm_panel(page: str) -> str:
    """Compact CTA for the sidebar of tool and comparison pages."""
    lm = lead_magnet()
    if not lm:
        return ""
    free, paid = lm_links(lm)
    return f"""<div class="panel lm-panel">
        <span class="badge badge-free">{esc(lm['badge'])}</span>
        <h2>{esc(lm['panel_title'])}</h2>
        <p>{esc(lm['panel_summary'])}</p>
        <a class="btn btn-primary" href="{free}" rel="noopener" target="_blank">{esc(lm['free_cta'])} &rarr;</a>
        <a class="lm-paid" href="{paid}" rel="noopener" target="_blank">{esc(lm['paid_cta'])} &rarr;</a>
      </div>"""


# --------------------------------------------------------------------------
# Layout components
# --------------------------------------------------------------------------

FAVICON = (
    "data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
    "%3Crect width='64' height='64' rx='14' fill='%230e7a52'/%3E"
    "%3Ctext x='32' y='44' font-family='system-ui,sans-serif' font-size='34'"
    " font-weight='700' fill='%23fff' text-anchor='middle'%3ES%3C/text%3E%3C/svg%3E"
)


def nav_links(page: str) -> str:
    items = [
        ("index.html#tools", "Tools", False),
        ("index.html#categories", "Categories", False),
        ("index.html#comparisons", "Comparisons", False),
        ("submit.html", "Get listed", False),
        ("about.html", "About", False),
    ]
    out = []
    for target, label, _ in items:
        current = ' aria-current="page"' if target == page else ""
        out.append(f'<a href="{href(target, page)}"{current}>{esc(label)}</a>')
    return "".join(out)


def head(page: str, title: str, description: str, jsonld: list[dict], extra_class: str = "") -> str:
    canonical = abs_url(page)
    og_title = esc(title)
    og_desc = esc(truncate(description, 200))
    ld = "\n".join(
        '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + "</script>"
        for obj in jsonld
    )
    return f"""<!DOCTYPE html>
<html lang="en"{extra_class}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(truncate(description))}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="author" content="{esc(META['author'])}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(META['site_name'])}">
<meta property="og:title" content="{og_title}">
<meta property="og:description" content="{og_desc}">
<meta property="og:url" content="{canonical}">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{og_title}">
<meta name="twitter:description" content="{og_desc}">
<link rel="icon" href="{FAVICON}">
<style>
__CSS__
</style>
{ld}
</head>"""


def header(page: str) -> str:
    return f"""<body>
<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="{href('index.html', page)}">
      <span class="brand-mark" aria-hidden="true">S</span>
      <span>{esc(META['site_name'])}<small>{esc(META['tagline'])}</small></span>
    </a>
    <nav class="nav" aria-label="Primary">{nav_links(page)}</nav>
    <div class="header-actions">
      <button class="theme-toggle" type="button" data-theme-toggle aria-label="Toggle dark mode">☾</button>
      <a class="btn btn-primary btn-sm" href="{href('submit.html', page)}">Submit a tool</a>
    </div>
  </div>
</header>
<main id="main">"""


def footer(page: str) -> str:
    cat_links = "".join(
        f'<li><a href="{href("categories/" + c["slug"] + ".html", page)}">{esc(c["name"])}</a></li>'
        for c in CATEGORIES
    )
    alt_links = "".join(
        f'<li><a href="{href("alternatives/" + p["slug"] + ".html", page)}">Alternatives to {esc(TOOLS_BY_SLUG[p["target"]]["name"])}</a></li>'
        for p in ALT_PAGES[:6]
    )
    return f"""</main>
<footer class="site-footer">
  <div class="wrap">
    <div class="footer-grid">
      <div class="footer-brand">
        <a class="brand" href="{href('index.html', page)}">
          <span class="brand-mark" aria-hidden="true">S</span>
          <span>{esc(META['site_name'])}</span>
        </a>
        <p>Independent comparisons of the AI and no-code tools a one-person business actually needs. Prices checked monthly.</p>
      </div>
      <div>
        <h3>Categories</h3>
        <ul>{cat_links}</ul>
      </div>
      <div>
        <h3>Comparisons</h3>
        <ul>{alt_links}</ul>
      </div>
      <div>
        <h3>Site</h3>
        <ul>
          <li><a href="{href('about.html', page)}">About &amp; method</a></li>
          <li><a href="{href('submit.html', page)}">Get listed ($99/mo)</a></li>
          <li><a href="{href('index.html#playbook', page)}">Free playbook sample</a></li>
          <li><a href="{href('disclosure.html', page)}">Affiliate disclosure</a></li>
          <li><a href="{href('privacy.html', page)}">Privacy</a></li>
          <li><a href="{href('sitemap.xml', page)}">Sitemap</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© 2026 {esc(META['site_name'])}. Prices are checked by hand and can change without notice.</span>
      <span>Some links are affiliate links. <a href="{href('disclosure.html', page)}">How this site makes money</a>.</span>
    </div>
  </div>
</footer>
<script>
__JS__
</script>
</body>
</html>"""


def breadcrumbs(page: str, items: list[tuple[str, str | None]]) -> str:
    lis = []
    for label, target in items:
        if target:
            lis.append(f'<li><a href="{href(target, page)}">{esc(label)}</a></li>')
        else:
            lis.append(f'<li aria-current="page">{esc(label)}</li>')
    return f'<nav class="breadcrumbs" aria-label="Breadcrumb"><ol>{"".join(lis)}</ol></nav>'


def tool_card(tool: dict, page: str, show_badge: bool = True, filterable: bool = True) -> str:
    cat = category_of(tool)
    badge = ""
    if show_badge and tool.get("badge"):
        badge = f'<span class="badge">{esc(tool["badge"])}</span>'
    search_text = " ".join(
        [tool["name"], cat["name"], tool["tagline"], tool["best_for"], " ".join(tool["features"])]
    )
    label = price_label(tool)
    price_html = esc(label) if label == "Free" else f'{esc(label)} <span>· {esc(free_label(tool))}</span>'
    data_attrs = f' data-tool-card data-category="{tool["category"]}" data-search-text="{esc(search_text)}"' if filterable else ""
    return f"""<a class="card cat-{tool['category']}" href="{href('tools/' + tool['slug'] + '.html', page)}"{data_attrs}>
  <div class="card-top">
    <span class="tool-logo" aria-hidden="true">{esc(initials(tool['name']))}</span>
    <div>
      <h3>{esc(tool['name'])}</h3>
      <span class="card-cat">{esc(cat['name'])}</span>
    </div>
    {badge}
  </div>
  <p class="card-summary">{esc(tool['summary'])}</p>
  <div class="card-foot">
    <span class="price-tag">{price_html}</span>
    <span class="score" aria-label="SoloStack score {score_text(tool)} out of 5">{score_text(tool)}</span>
  </div>
</a>"""


def comparison_table(tools: list[dict], page: str, caption: str, include_score: bool = True) -> str:
    rows = []
    for tool in tools:
        rows.append(
            "<tr>"
            f'<td><a href="{href("tools/" + tool["slug"] + ".html", page)}">{esc(tool["name"])}</a></td>'
            f'<td>{esc(tool["best_for"])}</td>'
            f'<td class="num">{"Yes" if tool["free_tier"] else "No"}</td>'
            f'<td class="num">{esc(price_label(tool))}</td>'
            f'<td class="num">{score_text(tool)}</td>'
            "</tr>"
        )
    score_head = "<th scope=\"col\">Score</th>" if include_score else ""
    return f"""<div class="table-wrap">
<table>
<caption>{esc(caption)}</caption>
<thead><tr><th scope="col">Tool</th><th scope="col">Best for</th><th scope="col">Free tier</th><th scope="col">Entry price</th>{score_head}</tr></thead>
<tbody>{''.join(rows)}</tbody>
</table>
</div>"""


def pricing_table(tool: dict) -> str:
    rows = []
    for plan in tool["plans"]:
        period = f'/ {esc(plan["period"])}' if plan.get("period") else ""
        rows.append(
            "<tr>"
            f'<th scope="row">{esc(plan["name"])}</th>'
            f'<td class="num"><strong>{esc(plan["price"])}</strong> <span class="muted">{period}</span></td>'
            f'<td>{esc(plan["note"])}</td>'
            "</tr>"
        )
    return f"""<div class="table-wrap">
<table>
<caption>{esc(tool['name'])} plans and prices, checked {esc(checked_date(tool))}. Prices exclude tax.</caption>
<thead><tr><th scope="col">Plan</th><th scope="col">Price</th><th scope="col">What you get</th></tr></thead>
<tbody>{''.join(rows)}</tbody>
</table>
</div>"""


def faq_block(items: list[dict], page: str, heading: str = "Frequently asked questions") -> str:
    rows = []
    for item in items:
        rows.append(
            '<details class="faq-item">'
            f"<summary>{esc(item['q'])}</summary>"
            f'<div class="faq-answer"><p>{esc(item["a"])}</p></div>'
            "</details>"
        )
    return f'<h2>{esc(heading)}</h2>\n<div class="faq">{"".join(rows)}</div>'


def faq_schema(items: list[dict]) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": item["q"],
                "acceptedAnswer": {"@type": "Answer", "text": item["a"]},
            }
            for item in items
        ],
    }


def breadcrumb_schema(page: str, items: list[tuple[str, str | None]]) -> dict:
    elements = []
    for i, (label, target) in enumerate(items, start=1):
        entry = {"@type": "ListItem", "position": i, "name": label}
        if target:
            entry["item"] = abs_url(target)
        elements.append(entry)
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": elements}


def org_schema() -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": META["site_name"],
        "url": BASE_URL + "/",
        "description": META["description"],
        "email": META["contact_email"],
    }


def website_schema() -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": META["site_name"],
        "url": BASE_URL + "/",
        "description": META["description"],
        "inLanguage": "en",
        "publisher": {"@type": "Organization", "name": META["site_name"]},
    }


def item_list_schema(name: str, tools: list[dict], page: str) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": name,
        "numberOfItems": len(tools),
        "itemListOrder": "https://schema.org/ItemListOrderDescending",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i,
                "name": tool["name"],
                "url": abs_url("tools/" + tool["slug"] + ".html"),
            }
            for i, tool in enumerate(tools, start=1)
        ],
    }


def software_schema(tool: dict) -> dict:
    offers = {
        "@type": "Offer",
        "price": 0 if tool["free_tier"] else float(re.sub(r"[^0-9.]", "", tool.get("entry_price") or "0") or 0),
        "priceCurrency": "USD",
        "category": "free" if tool["free_tier"] else "subscription",
        "url": tool["website"],
    }
    return {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": tool["name"],
        "applicationCategory": "BusinessApplication",
        "applicationSubCategory": category_of(tool)["name"],
        "operatingSystem": "Web",
        "description": tool["summary"],
        "url": abs_url("tools/" + tool["slug"] + ".html"),
        "sameAs": tool["website"],
        "offers": offers,
        "featureList": tool["features"],
    }


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------


def build_home() -> str:
    page = "index.html"
    all_cards = "\n".join(tool_card(t, page) for t in TOOLS)

    chips = ['<button class="chip" type="button" data-filter="all" aria-pressed="true">All tools</button>']
    for cat in CATEGORIES:
        chips.append(
            f'<button class="chip" type="button" data-filter="{cat["slug"]}" aria-pressed="false">{esc(cat["name"])}</button>'
        )

    featured = [t for t in TOOLS if t.get("featured")][:2]
    featured_cards = "".join(tool_card(t, page, filterable=False) for t in featured)
    sponsors = META.get("sponsors") or []
    if sponsors:
        sp = sponsors[0]
        first_slot = f"""<a class="card" href="{esc(sp['url'])}" rel="sponsored nofollow noopener" target="_blank">
  <div class="card-top">
    <span class="tool-logo" aria-hidden="true">{esc(initials(sp['name']))}</span>
    <div><h3>{esc(sp['name'])}</h3><span class="card-cat">{esc(sp.get('category', 'Sponsored partner'))}</span></div>
    <span class="badge badge-sponsored">Sponsored</span>
  </div>
  <p class="card-summary">{esc(sp['tagline'])}</p>
  <div class="card-foot"><span class="price-tag">{esc(sp.get('offer', 'Visit site'))} →</span></div>
</a>"""
    else:
        first_slot = f"""<div class="slot-empty">
    <span class="badge badge-sponsored">Sponsored slot</span>
    <h3>Your tool, top of the page</h3>
    <p>One sponsored slot on the homepage and priority placement in its category. $99 per month, labeled as sponsored.</p>
    <a class="btn btn-primary btn-sm" href="{href('submit.html', page)}">See what's included</a>
  </div>"""
    featured_block = f"""<div class="featured-grid">
  {first_slot}
  {featured_cards}
</div>"""

    cat_tiles = "".join(
        f"""<a class="cat-tile" href="{href('categories/' + c['slug'] + '.html', page)}">
  <span class="cat-icon" aria-hidden="true">{esc(c['icon'])}</span>
  <span><h3>{esc(c['name'])}</h3><p>{esc(c['short'])} · {len(tools_in(c['slug']))} tools</p></span>
</a>"""
        for c in CATEGORIES
    )

    comparisons = "".join(
        f"""<a class="card" href="{href('alternatives/' + p['slug'] + '.html', page)}">
  <div class="card-top">
    <span class="tool-logo cat-{TOOLS_BY_SLUG[p['target']]['category']}" aria-hidden="true">{esc(initials(TOOLS_BY_SLUG[p['target']]['name']))}</span>
    <div><h3>Alternatives to {esc(TOOLS_BY_SLUG[p['target']]['name'])}</h3><span class="card-cat">{len(p['picks'])} picks compared</span></div>
  </div>
  <p class="card-summary">{esc(truncate(p['intro'], 118))}</p>
  <div class="card-foot"><span class="price-tag">Read the comparison →</span></div>
</a>"""
        for p in ALT_PAGES
    )

    jsonld = [
        website_schema(),
        org_schema(),
        item_list_schema("AI and no-code tools for solo founders", TOOLS, page),
    ]

    body = f"""{head(page, f"{META['site_name']} — the AI and no-code stack for one-person businesses", META['description'], jsonld)}
{header(page)}
<section class="hero">
  <div class="wrap">
    <div class="hero-grid">
      <div class="hero-copy">
        <span class="eyebrow">Updated {esc(pretty_date(META['last_updated']))} · {len(TOOLS)} tools</span>
        <h1>The AI and no-code stack for a <span class="nowrap">one-person</span> business</h1>
        <p class="lede">Every tool a solo founder needs to build, market, sell, and run the business — compared on real 2026 pricing, free-tier limits, and what actually breaks at scale. No sign-up, no sponsored rankings.</p>
        <div class="search-block">
          <label class="sr-only" for="tool-search">Search tools</label>
          <div class="search-field">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="m20 20-3.5-3.5"></path></svg>
            <input id="tool-search" type="search" placeholder="Search tools — name, job, or price" data-search autocomplete="off">
          </div>
          <p class="search-hint"><span>Press <kbd>/</kbd> to search</span><span>Try “free meeting notes” or “cheap Zapier alternative”</span></p>
        </div>
        <div class="hero-stats">
          <div><strong>{len(TOOLS)}</strong>tools reviewed</div>
          <div><strong>{len(ALT_PAGES)}</strong>head-to-head comparisons</div>
          <div><strong>6</strong>categories</div>
          <div><strong>$0</strong>to start with most of them</div>
        </div>
      </div>
      <aside class="hero-panel" aria-label="A free starter stack">
        <p class="hp-label">A $0 starter stack</p>
        <ul>
          <li><span class="hp-cat">Build</span><a href="{href('tools/lovable.html', page)}">Lovable</a><span class="hp-price">Free</span></li>
          <li><span class="hp-cat">Research</span><a href="{href('tools/notebooklm.html', page)}">NotebookLM</a><span class="hp-price">Free</span></li>
          <li><span class="hp-cat">Video</span><a href="{href('tools/capcut.html', page)}">CapCut</a><span class="hp-price">Free</span></li>
          <li><span class="hp-cat">Automate</span><a href="{href('tools/make.html', page)}">Make</a><span class="hp-price">Free</span></li>
        </ul>
        <p class="hp-note">Four free plans that cover a first product and its first customers. Upgrade one at a time, when a limit actually stops you.</p>
        <a class="btn btn-sm" href="{href('categories/ai-app-builders.html', page)}">Start with the builders →</a>
      </aside>
    </div>
  </div>
</section>

<section class="section" id="featured">
  <div class="wrap">
    <div class="section-head">
      <div>
        <h2>Featured this month</h2>
        <p>Editor picks are chosen on merit and never paid for. Sponsored placements are always labeled.</p>
      </div>
    </div>
    {featured_block}
  </div>
</section>

{lm_banner()}

<section class="section" id="tools">
  <div class="wrap">
    <div class="section-head">
      <div>
        <h2>All {len(TOOLS)} tools</h2>
        <p>Filter by category or search by name, job, or price. Every tool page has a pricing table, pros and cons, and a FAQ.</p>
      </div>
    </div>
    <div class="filter-bar" role="group" aria-label="Filter by category">{''.join(chips)}</div>
    <p class="result-count" data-count data-total="{len(TOOLS)}">{len(TOOLS)} tools</p>
    <div class="grid">
      {all_cards}
    </div>
    <p class="empty-state hidden" data-empty>No tools match that search. Try a category, or <a href="{href('submit.html', page)}">suggest a tool</a>.</p>
  </div>
</section>

<section class="section" id="categories">
  <div class="wrap">
    <div class="section-head">
      <div>
        <h2>Browse by category</h2>
        <p>Each category page ranks its tools, explains what to check before paying, and links to the comparisons that matter.</p>
      </div>
    </div>
    <div class="cat-grid">{cat_tiles}</div>
  </div>
</section>

<section class="section" id="comparisons">
  <div class="wrap">
    <div class="section-head">
      <div>
        <h2>Popular comparisons</h2>
        <p>High-intent head-to-heads: what each alternative costs, who it fits, and which one to pick.</p>
      </div>
    </div>
    <div class="grid">{comparisons}</div>
  </div>
</section>

<section class="section">
  <div class="wrap">
    <div class="sponsor-banner">
      <div>
        <h3>Get your tool in front of founders who are choosing a stack</h3>
        <p>A featured slot on the homepage, priority placement in your category, and a permanent listing page. $99 per month, cancel anytime, always labeled as sponsored.</p>
      </div>
      <a class="btn btn-primary" href="{href('submit.html', page)}">Submit your tool →</a>
    </div>
  </div>
</section>
{footer(page)}"""
    return body


def build_category(cat: dict) -> str:
    page = f"categories/{cat['slug']}.html"
    tools = tools_in(cat["slug"])
    sorted_tools = sorted(tools, key=lambda t: t["score"], reverse=True)
    cards = "\n".join(tool_card(t, page) for t in sorted_tools)
    cheapest = min(
        sorted_tools,
        key=lambda t: float(re.sub(r"[^0-9.]", "", t.get("entry_price") or "9999") or 9999),
    )
    free_pick = next((t for t in sorted_tools if t["free_tier"]), None)
    best = sorted_tools[0]
    free_ones = [t["name"] for t in sorted_tools if t["free_tier"]]

    rows = "".join(
        f"<tr><td><strong>{i}</strong></td>"
        f'<td><a href="{href("tools/" + t["slug"] + ".html", page)}">{esc(t["name"])}</a></td>'
        f"<td>{esc(t['tagline'])}</td>"
        f'<td>{esc(t["best_for"])}</td>'
        f'<td class="num">{esc(price_label(t))}</td>'
        f'<td class="num">{score_text(t)}</td></tr>'
        for i, t in enumerate(sorted_tools, start=1)
    )

    faqs = [
        {
            "q": f"What is the best {cat['name'].lower()} tool for a solo founder in 2026?",
            "a": f"{best['name']} scores highest here ({score_text(best)}) because {best['best_for'].lower()}. It is not automatically the right buy: pick by the job you need this quarter, and start on a free or cheapest tier before committing annually.",
        },
        {
            "q": f"Which {cat['name'].lower()} tool has the best free plan?",
            "a": (
                "These tools offer a free tier you can evaluate: "
                + ", ".join(free_ones)
                + ". Check the limits on the free plan before relying on it for client work, because several restrict exports, history, or commercial use."
            )
            if free_ones
            else f"None of the {len(sorted_tools)} tools here offers a permanent free plan. Trials and refund windows are the only way to test before paying.",
        },
        {
            "q": f"How much should I budget for {cat['name'].lower()} tools?",
            "a": f"Entry prices start at {cheapest['entry_price'] or 'no monthly fee'} for {cheapest['name']}. A realistic solo budget is one paid tool in this category plus free tiers elsewhere; buying two overlapping tools is the most common waste we see.",
        },
        {
            "q": "How are these tools ranked?",
            "a": "By an editorial score out of 5 that weighs pricing transparency, free-tier usefulness, fit for a one-person business, and how much manual work remains. Affiliate status never affects placement, and sponsored slots are labeled separately.",
        },
    ]

    jsonld = [
        item_list_schema(f"Best {cat['name']} tools for solo founders (2026)", sorted_tools, page),
        faq_schema(faqs),
        breadcrumb_schema(page, [("Home", "index.html"), (cat["name"], None)]),
    ]

    title = page_title(f"Best {cat['name']} Tools for Solo Founders (2026)")
    description = f"Compare the {len(sorted_tools)} best {cat['name'].lower()} tools for one-person businesses: 2026 pricing, free tiers, pros and cons, and which to pick."

    body = f"""{head(page, title, description, jsonld)}
{header(page)}
<section class="page-head">
  <div class="wrap">
    {breadcrumbs(page, [("Home", "index.html"), (cat["name"], None)])}
    <h1>Best {esc(cat['name'])} Tools for Solo Founders (2026)</h1>
    <p class="muted" style="max-width:68ch;margin:0">{esc(cat['description'])}</p>
  </div>
</section>
<div class="wrap">
  <div class="layout">
    <article class="prose">
    <p>{esc(cat['intro'])}</p>
    <div class="callout"><p><strong>How to choose:</strong> {esc(cat['how_to_choose'])}</p></div>
    <h2>{esc(cat['name'])} tools compared</h2>
    <div class="table-wrap">
      <table>
        <caption>Ranked by SoloStack score. Prices checked {esc(META['price_checked'])}.</caption>
        <thead><tr><th scope="col">#</th><th scope="col">Tool</th><th scope="col">What it is</th><th scope="col">Best for</th><th scope="col">Entry price</th><th scope="col">Score</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
    <p class="small muted">Scores are editorial. Read <a href="{href('about.html', page)}">how we rank</a> or check the <a href="{href('disclosure.html', page)}">affiliate disclosure</a>.</p>
    <h2>What to check before you pay</h2>
    <ul>
      <li><strong>The limit, not the price.</strong> Every tool here meters something — credits, minutes, tasks, prompts, or seats. Find your monthly volume first, then choose the tier that covers it.</li>
      <li><strong>Annual billing is cheaper and riskier.</strong> Yearly plans cut 15-35% but lock you in; start monthly for one cycle unless you already know the tool fits.</li>
      <li><strong>Free tiers decide the first month.</strong> Test with real work, not a demo, and check whether the free plan allows commercial use and export.</li>
      <li><strong>Watch the second purchase.</strong> Most solo founders overspend by buying two tools that overlap; one paid tool plus free tiers normally covers this category.</li>
    </ul>
    <p class="small muted">Prices and plan limits were checked against each vendor's pricing page on {esc(META['price_checked'])}. Vendors change pricing without notice; confirm before you buy.</p>
    </article>
    <aside class="sidebar" aria-label="Quick picks">
      <div class="panel">
        <h2>Quick picks</h2>
        <dl>
          <dt>Best overall</dt><dd><a href="{href('tools/' + best['slug'] + '.html', page)}">{esc(best['name'])}</a> · {esc(best['entry_price'])}</dd>
          <dt>Best free plan</dt><dd>{f'<a href="{href("tools/" + free_pick["slug"] + ".html", page)}">{esc(free_pick["name"])}</a>' if free_pick else 'None in this category'}</dd>
          <dt>Cheapest paid entry</dt><dd>{esc(cheapest['name'])} · {esc(price_label(cheapest))}</dd>
          <dt>Tools compared</dt><dd>{len(sorted_tools)}</dd>
        </dl>
      </div>
      <div class="panel">
        <h3>All {esc(cat['name'])} tools</h3>
        <ul class="inline-list" style="margin:0">
          {''.join(f'<li><a href="{href("tools/" + t["slug"] + ".html", page)}">{esc(t["name"])}</a></li>' for t in sorted_tools)}
        </ul>
      </div>
      <div class="panel">
        <h3>Head-to-head</h3>
        <ul class="inline-list" style="margin:0">
          {''.join(f'<li><a href="{href("alternatives/" + p["slug"] + ".html", page)}">Alternatives to {esc(TOOLS_BY_SLUG[p["target"]]["name"])}</a></li>' for p in ALT_PAGES if TOOLS_BY_SLUG[p['target']]['category'] == cat['slug'])}
        </ul>
      </div>
    </aside>
  </div>
  <h2>All {esc(cat['name'])} tools</h2>
  <div class="grid" style="margin-bottom:40px">{cards}</div>
  {faq_block(faqs, page)}
  <div class="page-body" style="padding-top:0">
    <h2>Other categories</h2>
    <ul class="inline-list">
      {''.join(f'<li><a href="{href("categories/" + c["slug"] + ".html", page)}">{esc(c["name"])}</a></li>' for c in CATEGORIES if c["slug"] != cat["slug"])}
    </ul>
  </div>
</div>
{footer(page)}"""
    return body


def build_tool(tool: dict) -> str:
    page = f"tools/{tool['slug']}.html"
    cat = category_of(tool)
    alts = [TOOLS_BY_SLUG[s] for s in tool["alternatives"] if s in TOOLS_BY_SLUG]
    alt_pages = pages_for_tool(tool["slug"])

    features = "".join(f"<li>{esc(f)}</li>" for f in tool["features"])
    pros = "".join(f"<li>{esc(p)}</li>" for p in tool["pros"])
    cons = "".join(f"<li>{esc(c)}</li>" for c in tool["cons"])

    plan_rows = "".join(
        f"<tr><th scope=\"row\">{esc(p['name'])}</th><td class=\"num\"><strong>{esc(p['price'])}</strong> <span class=\"muted\">{('/ ' + esc(p['period'])) if p.get('period') else ''}</span></td><td>{esc(p['note'])}</td></tr>"
        for p in tool["plans"]
    )

    generated_faq = [
        {
            "q": f"Is {tool['name']} free?",
            "a": tool["free_tier_detail"]
            if tool["free_tier"]
            else f"No. {tool['name']} has no free plan. {tool['free_tier_detail']}",
        },
        {
            "q": f"How much does {tool['name']} cost?",
            "a": f"{tool['price_note']} Prices were checked on {checked_date(tool)} and exclude tax.",
        },
        {
            "q": f"What are the best {tool['name']} alternatives?",
            "a": "The closest alternatives are "
            + ", ".join(a["name"] for a in alts)
            + f". Each is compared on price, free tier, and fit on this page, and the full comparison table is below.",
        },
        {
            "q": f"Does {tool['name']} have an affiliate program?",
            "a": {
                "active": "Yes. ",
                "paused": "The program is paused. ",
                "none": "No. ",
                "creator-only": "It is limited to creators. ",
                "partner-program": "There is no classic affiliate percentage. ",
                "unverified": "It is not confirmed. ",
            }.get(tool["affiliate"]["status"], "")
            + tool["affiliate"]["details"],
        },
    ]
    faqs = tool.get("faq", []) + generated_faq

    cat_links = "".join(
        f'<li><a href="{href("tools/" + t["slug"] + ".html", page)}">{esc(t["name"])}</a></li>'
        for t in alts
    )
    alt_page_links = "".join(
        f'<li><a href="{href("alternatives/" + p["slug"] + ".html", page)}">Best {esc(tool["name"])} alternatives compared</a></li>'
        for p in alt_pages
    )
    alt_targets = ", ".join(tool["alternative_to"])

    jsonld = [
        software_schema(tool),
        breadcrumb_schema(
            page,
            [("Home", "index.html"), (cat["name"], f"categories/{cat['slug']}.html"), (tool["name"], None)],
        ),
        faq_schema(faqs),
    ]

    title = page_title(f"{tool['name']} Review 2026: Pricing & Alternatives")
    description = f"{tool['name']} pricing and free-plan limits for solo founders, with pros, cons, and alternatives. Entry price {price_label(tool)}, checked {checked_date(tool)}."

    if tool.get("affiliate_link"):
        affiliate_note = (
            '<p class="fine">This is an affiliate link: we may earn a commission if you subscribe '
            'through it, at no extra cost to you. It does not change the score. '
            f'<a href="{href("disclosure.html", page)}">How we handle links</a>.</p>'
        )
    else:
        affiliate_note = (
            f'<p class="fine">Affiliate program: {esc(affiliate_label(tool))}. '
            f'<a href="{href("disclosure.html", page)}">How we handle links</a>.</p>'
        )
    if tool.get("affiliate_attribution"):
        affiliate_note += f'<p class="fine">{esc(tool["affiliate_attribution"])}</p>'

    body = f"""{head(page, title, description, jsonld)}
{header(page)}
<section class="page-head">
  <div class="wrap">
    {breadcrumbs(page, [("Home", "index.html"), (cat["name"], f"categories/{cat['slug']}.html"), (tool["name"], None)])}
    <div class="tool-head">
      <span class="tool-logo cat-{tool['category']}" aria-hidden="true">{esc(initials(tool['name']))}</span>
      <div>
        <h1>{esc(tool['name'])} review (2026)</h1>
        <p class="tagline">{esc(tool['tagline'])}</p>
        <div class="tool-meta">
          <a class="pill" href="{href('categories/' + cat['slug'] + '.html', page)}">{esc(cat['name'])}</a>
          <span class="pill">★ {score_text(tool)} / 5</span>
          <span class="pill{' pill-accent' if tool['free_tier'] else ''}">{esc(free_label(tool))}</span>
          <span class="pill">From {esc(price_label(tool))}</span>
        </div>
      </div>
    </div>
  </div>
</section>
<div class="wrap">
  <div class="layout">
    <article class="prose">
      <p>{esc(tool['summary'])}</p>
      <h2>What {esc(tool['name'])} does</h2>
      <p>{esc(tool['overview'])}</p>
      <h2>{esc(tool['name'])} pricing in 2026</h2>
      <p>{esc(tool['price_note'])}</p>
      <div class="table-wrap">
        <table>
          <caption>Plans and prices checked {esc(checked_date(tool))}. USD, excluding tax.</caption>
          <thead><tr><th scope="col">Plan</th><th scope="col">Price</th><th scope="col">Included</th></tr></thead>
          <tbody>{plan_rows}</tbody>
        </table>
      </div>
      <p class="small muted">Source: <a href="{esc(tool['source'])}" rel="nofollow noopener" target="_blank">{esc(tool['source'].replace('https://', ''))}</a>. Vendors change prices without notice.</p>

      <h2>Key features</h2>
      <ul>{features}</ul>

      <h2>Pros and cons</h2>
      <div class="pros-cons">
        <div class="pc-box pros">
          <h3>What works</h3>
          <ul>{pros}</ul>
        </div>
        <div class="pc-box cons">
          <h3>What to watch</h3>
          <ul>{cons}</ul>
        </div>
      </div>

      <h2>Who should use {esc(tool['name'])}?</h2>
      <p>{esc(tool['name'])} fits {esc(tool['best_for'].lower())}. The main thing to weigh before paying is this: {esc(tool['cons'][0][0].lower() + tool['cons'][0][1:])}. If that sounds like your situation, read the alternatives below before committing to an annual plan.</p>
      <p>Buyers most often compare it with {esc(', '.join(tool['alternative_to']))}.</p>

      <h2>{esc(tool['name'])} alternatives</h2>
      <p>The closest alternatives in this directory, compared on price and fit:</p>
      {comparison_table(alts, page, f"{tool['name']} vs the closest alternatives, {checked_date(tool)}")}
      <ul class="inline-list">{cat_links}</ul>
      {alt_page_links}

      {faq_block(faqs, page, f"{tool['name']} FAQ")}

      <h2>Verdict</h2>
      <p>{esc(tool['name'])} scores {score_text(tool)} out of 5 on our editorial scale. {esc(tool['pros'][0])}. The reason to hesitate is simple: {esc(tool['cons'][0][0].lower() + tool['cons'][0][1:])}. Start on {('the free plan' if tool['free_tier'] else 'the cheapest monthly plan')} for one cycle, measure how often you actually open it, and only then take the annual discount.</p>
      <p class="disclosure-note">Some links on this page may be affiliate links. If you subscribe through one, we may earn a commission at no extra cost to you. It does not affect the score or the ranking. Read the <a href="{href('disclosure.html', page)}">full disclosure</a>.</p>
    </article>

    <aside class="sidebar" aria-label="Quick facts">
      {lm_panel(page)}
      <div class="panel">
        <h2>Quick facts</h2>
        <dl>
          <dt>Category</dt><dd><a href="{href('categories/' + cat['slug'] + '.html', page)}">{esc(cat['name'])}</a></dd>
          <dt>Entry price</dt><dd>{esc(price_label(tool))}</dd>
          <dt>Free tier</dt><dd>{esc('Yes' if tool['free_tier'] else 'No')}</dd>
          <dt>Best for</dt><dd>{esc(tool['best_for'])}</dd>
          <dt>SoloStack score</dt><dd>{score_text(tool)} / 5 (editorial)</dd>
          <dt>Affiliate program</dt><dd>{esc(affiliate_label(tool))}</dd>
        </dl>
        <p style="margin-top:14px"><a class="btn btn-primary" href="{esc(tool.get('affiliate_link') or tool['website'])}" rel="{'sponsored ' if tool.get('affiliate_link') else ''}nofollow noopener" target="_blank">Visit {esc(tool['name'])} →</a></p>
        {affiliate_note}
      </div>
      <div class="panel">
        <h3>Compare {esc(tool['name'])}</h3>
        <ul class="inline-list" style="margin:0">
          {''.join(f'<li><a href="{href("tools/" + a["slug"] + ".html", page)}">{esc(a["name"])}</a></li>' for a in alts)}
        </ul>
      </div>
      <div class="panel">
        <h3>More in {esc(cat['name'])}</h3>
        <ul class="inline-list" style="margin:0">
          {''.join(f'<li><a href="{href("tools/" + t["slug"] + ".html", page)}">{esc(t["name"])}</a></li>' for t in tools_in(cat['slug']) if t['slug'] != tool['slug'])}
        </ul>
      </div>
    </aside>
  </div>
</div>
{footer(page)}"""
    return body


def build_alternatives(alt: dict) -> str:
    page = f"alternatives/{alt['slug']}.html"
    target = TOOLS_BY_SLUG[alt["target"]]
    picks = [TOOLS_BY_SLUG[s] for s in alt["picks"]]

    pick_blocks = []
    for i, tool in enumerate(picks, start=1):
        pick_blocks.append(
            f"""<div class="pick cat-{tool['category']}">
  <div class="pick-head">
    <span class="tool-logo" aria-hidden="true">{esc(initials(tool['name']))}</span>
    <div>
      <span class="pick-rank">#{i} pick</span>
      <h3><a href="{href('tools/' + tool['slug'] + '.html', page)}">{esc(tool['name'])}</a></h3>
      <p class="why">{esc(tool['summary'])}</p>
    </div>
  </div>
  <div class="pick-foot">
    <span><strong>Best for:</strong> {esc(tool['best_for'])}</span>
    <span><strong>Price:</strong> {esc(price_label(tool))}</span>
    <span><strong>Free tier:</strong> {esc('Yes' if tool['free_tier'] else 'No')}</span>
  </div>
</div>"""
        )

    full_table = comparison_table(
        [target] + picks,
        page,
        f"{target['name']} and its closest alternatives, prices checked {META['price_checked']}",
    )
    rows = []
    for tool in [target] + picks:
        rows.append(
            "<tr>"
            f'<td><a href="{href("tools/" + tool["slug"] + ".html", page)}">{esc(tool["name"])}</a></td>'
            f'<td>{esc(tool["tagline"])}</td>'
            f'<td class="num">{esc(price_label(tool))}</td>'
            f'<td class="num">{esc("Yes" if tool["free_tier"] else "No")}</td>'
            f'<td class="num">{score_text(tool)}</td>'
            "</tr>"
        )
    detail_table = f"""<div class="table-wrap">
<table>
<caption>Side-by-side: {esc(target['name'])} vs the alternatives above.</caption>
<thead><tr><th scope="col">Tool</th><th scope="col">What it is</th><th scope="col">Entry price</th><th scope="col">Free tier</th><th scope="col">Score</th></tr></thead>
<tbody>{''.join(rows)}</tbody>
</table>
</div>"""

    also = "".join(f"<li><strong>{esc(x['name'])}</strong> — {esc(x['note'])}</li>" for x in alt["also_consider"])
    pick_links = "".join(
        f'<li><a href="{href("tools/" + t["slug"] + ".html", page)}">{esc(t["name"])}</a></li>' for t in picks
    )
    sidebar_picks = "".join(
        f'<dt>#{i} pick</dt><dd><a href="{href("tools/" + t["slug"] + ".html", page)}">{esc(t["name"])}</a> · {esc(price_label(t))}</dd>'
        for i, t in enumerate(picks, start=1)
    )
    other_alts = "".join(
        f'<li><a href="{href("alternatives/" + p["slug"] + ".html", page)}">Alternatives to {esc(TOOLS_BY_SLUG[p["target"]]["name"])}</a></li>'
        for p in ALT_PAGES
        if p["slug"] != alt["slug"]
    )

    jsonld = [
        item_list_schema(alt["title"], picks, page),
        faq_schema(alt["faq"]),
        breadcrumb_schema(page, [("Home", "index.html"), ("Comparisons", "index.html#comparisons"), (alt["title"], None)]),
    ]
    title = page_title(alt["title"])
    description = alt["intro"]

    body = f"""{head(page, title, description, jsonld)}
{header(page)}
<section class="page-head">
  <div class="wrap">
    {breadcrumbs(page, [("Home", "index.html"), ("Comparisons", "index.html#comparisons"), (alt["title"], None)])}
    <h1>{esc(alt['title'])}</h1>
    <p class="tagline">A practical comparison for one-person businesses: real prices, free-tier limits, and which alternative fits which job.</p>
  </div>
</section>
<div class="wrap">
  <div class="layout">
  <article class="prose">
    <p>{esc(alt['intro'])}</p>
    <div class="callout"><p><strong>Why people look elsewhere:</strong> {esc(alt['why'])}</p></div>
    <h2>{esc(target['name'])} vs the alternatives at a glance</h2>
    {detail_table}
    <p class="small muted">{esc(target['name'])} is included for reference. Prices checked {esc(META['price_checked'])}; confirm on each vendor's pricing page before buying.</p>
    <h2>The alternatives, in order</h2>
    {''.join(pick_blocks)}
    <div class="also">
      <h2>Also worth a look</h2>
      <ul>{also}</ul>
    </div>
    <h2>Which should you choose?</h2>
    <p>{esc(alt['verdict'])}</p>
    <p>Before switching, read the full <a href="{href('tools/' + target['slug'] + '.html', page)}">{esc(target['name'])} review</a> — if the gap is one limit rather than the whole tool, a plan change is usually cheaper than a migration.</p>
    {faq_block(alt['faq'], page, "Alternatives FAQ")}
    <h2>Related comparisons</h2>
    <ul class="inline-list">
      {pick_links}
      <li><a href="{href('tools/' + target['slug'] + '.html', page)}">{esc(target['name'])} review</a></li>
      <li><a href="{href('categories/' + target['category'] + '.html', page)}">All {esc(category_of(target)['name'])} tools</a></li>
    </ul>
    <p class="disclosure-note">Some links on this page are affiliate links; we may earn a commission if you subscribe, at no extra cost to you. See the <a href="{href('disclosure.html', page)}">disclosure</a>.</p>
  </article>
  <aside class="sidebar" aria-label="The picks">
    <div class="panel">
      <h2>The picks</h2>
      <dl>
        {sidebar_picks}
      </dl>
      <a class="btn btn-sm" href="{href('tools/' + target['slug'] + '.html', page)}">Read the {esc(target['name'])} review</a>
    </div>
    <div class="panel">
      <h3>Compare another tool</h3>
      <ul class="inline-list" style="margin:0">
        {other_alts}
      </ul>
    </div>
    <div class="panel">
      <h3>Get listed</h3>
      <p class="fine" style="margin-top:0">Featured placement is $99 per month and always labeled.</p>
      <a class="btn btn-sm" href="{href('submit.html', page)}">Submit a tool</a>
    </div>
  </aside>
  </div>
</div>
{footer(page)}"""
    return body


def build_submit() -> str:
    page = "submit.html"
    faqs = [
        {
            "q": "What does the $99/month listing include?",
            "a": "A permanent, hand-written tool page in the directory, a featured slot on the homepage, priority placement in your category, inclusion in relevant comparisons, and a dofollow link to your site. Placements are labeled as sponsored.",
        },
        {
            "q": "Does paying change the score or ranking?",
            "a": "No. Sponsored placements are visually separated and labeled, and editorial scores are set before any commercial conversation. If a tool does not meet the listing criteria, we decline the payment.",
        },
        {
            "q": "Is there a contract?",
            "a": "No. It is billed monthly and you can cancel before the next renewal. Listings are reviewed within two business days; if we cannot accept yours, you are not charged.",
        },
        {
            "q": "Can I submit a free listing?",
            "a": "Yes. We add tools that fit the directory on merit at no cost, with no guaranteed timing. Paid placement only buys visibility, not coverage.",
        },
    ]
    jsonld = [
        {
            "@context": "https://schema.org",
            "@type": "Service",
            "name": "SoloStack featured listing",
            "description": "Featured placement and a permanent listing page in the SoloStack directory of AI and no-code tools for solo founders.",
            "provider": {"@type": "Organization", "name": META["site_name"], "url": BASE_URL + "/"},
            "offers": {"@type": "Offer", "price": "99", "priceCurrency": "USD", "category": "monthly subscription"},
        },
        faq_schema(faqs),
    ]
    mailto = (
        "mailto:" + META["contact_email"] + "?subject="
        + "SoloStack%20listing%20request%20%E2%80%94%20%5Btool%20name%5D"
        + "&body=Tool%20name%3A%0AWebsite%3A%0AWhat%20it%20does%3A%0ACategory%3A%0APricing%20page%3A%0A"
    )
    body = f"""{head(page, f"Submit or feature your AI tool — $99/month | {META['site_name']}", 'Put your AI or no-code tool in front of solo founders who are actively choosing a stack. One featured slot, a permanent listing page, and inclusion in comparisons for $99/month.', jsonld)}
{header(page)}
<section class="page-head">
  <div class="wrap">
    {breadcrumbs(page, [("Home", "index.html"), ("Get listed", None)])}
    <h1>Submit or feature your tool</h1>
    <p class="tagline">The directory is read by founders who are choosing a stack this week, not browsing. One sponsorship slot is available on the homepage.</p>
  </div>
</section>
<div class="wrap">
  <div class="page-body">
    <h2>What $99/month includes</h2>
    <ul>
      <li><strong>Homepage featured slot.</strong> One sponsored card above the directory, visible to every visitor, labeled as sponsored.</li>
      <li><strong>Priority placement</strong> at the top of your category page and in the relevant comparison tables.</li>
      <li><strong>A permanent tool page:</strong> pricing table, pros and cons, FAQ, and structured data so it is eligible for rich results.</li>
      <li><strong>A dofollow link</strong> to your site from a page that targets your own brand and comparison queries.</li>
      <li><strong>Listing updates</strong> when your pricing changes — send us the new page and we update the data.</li>
    </ul>
    <h2>What it does not buy</h2>
    <p>Scores, rankings inside editorial lists, and verdicts are set before any commercial conversation and are never for sale. Sponsored placements are labeled wherever they appear, and tools that do not meet the listing criteria are declined rather than listed.</p>
    <h2>How it works</h2>
    <ol>
      <li>Send the tool name, URL, category, and pricing page using the button below.</li>
      <li>We review it within two business days and confirm the listing or decline it.</li>
      <li>If accepted, you get a payment link for the first month. Listings go live within 24 hours of payment.</li>
      <li>Cancel any time before renewal; the listing comes down at the end of the paid month.</li>
    </ol>
    <p><a class="btn btn-primary" href="{esc(mailto)}">Request a listing →</a></p>
    <p class="small muted">Or email <a href="mailto:{esc(META['contact_email'])}">{esc(META['contact_email'])}</a> with the details. We reply to every submission.</p>
    <h2>Free submissions</h2>
    <p>If you would rather be considered on merit, send the same details with the subject “free listing”. We add tools that fit the directory when they earn a place; there is no guaranteed timeline and no charge.</p>
    {faq_block(faqs, page, "Listing questions")}
    <h2>Current advertisers</h2>
    <p>{esc(META['site_name'])} currently has no paid sponsors. The sponsored slot on the homepage is reserved and labeled until it is sold.</p>
  </div>
</div>
{footer(page)}"""
    return body


def build_about() -> str:
    page = "about.html"
    faqs = [
        {
            "q": "How are prices checked?",
            "a": f"Every price and plan limit is read from the vendor's own pricing page by hand, and the date of the check is printed on each page. The current sweep was completed on {META['price_checked']}.",
        },
        {
            "q": "How does SoloStack make money?",
            "a": "Two ways: affiliate commissions when a reader subscribes through a link, and sponsored listings at $99 per month. Both are disclosed, sponsored placements are labeled, and neither changes an editorial score.",
        },
        {
            "q": f"Why only {len(TOOLS)} tools?",
            "a": f"Because a directory that lists everything is a search engine. These {len(TOOLS)} cover the jobs a one-person business actually does — build, market, record, automate, remember, sell — and each one is reviewed rather than scraped.",
        },
    ]
    jsonld = [
        org_schema(),
        faq_schema(faqs),
        breadcrumb_schema(page, [("Home", "index.html"), ("About", None)]),
    ]
    body = f"""{head(page, f"About {META['site_name']} — how we review and rank tools", 'SoloStack is an independent directory of AI and no-code tools for one-person businesses. Here is how tools are chosen, scored, and how the site makes money.', jsonld)}
{header(page)}
<section class="page-head">
  <div class="wrap">
    {breadcrumbs(page, [("Home", "index.html"), ("About", None)])}
    <h1>About {esc(META['site_name'])}</h1>
    <p class="tagline">A small, opinionated directory of the tools a one-person business needs — and the reasons to skip the rest.</p>
  </div>
</section>
<div class="wrap">
  <div class="page-body">
    <h2>Why this exists</h2>
    <p>There are thousands of AI tools and almost no honest answers to the only question that matters to a solo founder: what should I pay for this month? Review sites are paid to rank, launch lists are paid to include, and vendor pages hide the limit that decides whether a plan works. SoloStack is the opposite: {len(TOOLS)} tools, six categories, one page per tool, and a price checked by hand.</p>
    <h2>How tools are chosen</h2>
    <p>A tool is included when it does one of six jobs well for a single operator: build an app, market it, produce video, automate operations, remember context, or sell and support. We favour tools with a usable free tier or a cheap monthly entry, transparent limits, and a real path to production — not demo-ware.</p>
    <h2>How the score works</h2>
    <p>Each tool gets an editorial score out of 5, weighing four things: pricing transparency and value at the entry tier, how useful the free plan is, fit for a one-person business, and how much manual work remains after the tool does its part. Scores are set before any commercial conversation, and a sponsorship never moves them.</p>
    <h2>How the site makes money</h2>
    <p>Affiliate commissions and a single sponsored slot. When a link is an affiliate link we say so on the page and in the <a href="{href('disclosure.html', page)}">disclosure</a>. Sponsored placements are labeled wherever they appear. If a tool is bad value, it stays that way whether or not it pays.</p>
    <h2>Corrections</h2>
    <p>Prices change constantly. If you spot an outdated price or a plan limit we have wrong, email <a href="mailto:{esc(META['contact_email'])}">{esc(META['contact_email'])}</a> and we will fix the page and the date stamp. Vendors are welcome to send pricing updates; they are applied without conditions.</p>
    {faq_block(faqs, page, "About this site")}
    <p class="small muted">Last editorial sweep: {esc(META['price_checked'])}. Site built as a static site with no trackers.</p>
  </div>
</div>
{footer(page)}"""
    return body


def build_disclosure() -> str:
    page = "disclosure.html"
    rows = "".join(
        f'<tr><td><a href="{href("tools/" + t["slug"] + ".html", page)}">{esc(t["name"])}</a></td>'
        f"<td>{esc(affiliate_label(t))}</td><td>{esc(affiliate_detail(t))}</td></tr>"
        for t in TOOLS
    )
    body = f"""{head(page, f"Affiliate and sponsorship disclosure | {META['site_name']}", 'How SoloStack earns money: which tools have affiliate programs, what we earn, and how sponsored placements are labeled.', [breadcrumb_schema(page, [("Home", "index.html"), ("Disclosure", None)])])}
{header(page)}
<section class="page-head">
  <div class="wrap">
    {breadcrumbs(page, [("Home", "index.html"), ("Disclosure", None)])}
    <h1>Affiliate and sponsorship disclosure</h1>
    <p class="tagline">The short version: some links earn us a commission, sponsored slots are labeled, and neither changes a score.</p>
  </div>
</section>
<div class="wrap">
  <div class="page-body">
    <h2>Affiliate links</h2>
    <p>Some outbound links on this site are affiliate links. If you click one and subscribe, the vendor may pay us a commission. You pay the same price either way, and the commission does not change the price, the score, or whether a tool is listed.</p>
    <p>Following a partner link can set a third-party cookie on the vendor's side, so that the vendor can attribute the signup to this site. Those cookies are set by the vendor, not by SoloStack, and you can refuse or delete them in your browser settings at any time; nothing on this site depends on them.</p>
    <p>Where a tool has no affiliate program, we still link to it. Coverage is decided by whether the tool belongs in the directory, not by whether it pays.</p>
    <h2>Sponsored listings</h2>
    <p>One homepage slot and category priority placement are sold at $99 per month. Sponsored items carry a “Sponsored” label and are visually separated from editorial picks. Sponsors do not see pages before publication, cannot edit a verdict, and cannot buy a score.</p>
    <h2>Our own guide</h2>
    <p>SoloStack also publishes its own playbook, <em>The 24-Hour AI Content Engine</em>, and gives away a free four-page sample. It is not a directory listing and it is not scored. It never changes the ranking or the score of a tool, it is always labeled as an editorial product where this site promotes it, and the site earns the sale directly rather than through a commission.</p>
    <h2>Current affiliate status by tool</h2>
    <div class="table-wrap">
      <table>
        <caption>Status checked {esc(META['price_checked'])}. Program terms change; confirm with the vendor.</caption>
        <thead><tr><th scope="col">Tool</th><th scope="col">Status</th><th scope="col">Details</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
    <h2>Why we publish this</h2>
    <p>Because a recommendation you cannot audit is worth less than one you can. If a page here ever recommends something that pays us and omits that fact, it is a mistake — tell us and we will correct it.</p>
    <p class="small muted">Questions: <a href="mailto:{esc(META['contact_email'])}">{esc(META['contact_email'])}</a></p>
  </div>
</div>
{footer(page)}"""
    return body


def build_privacy() -> str:
    page = "privacy.html"
    body = f"""{head(page, f"Privacy policy | {META['site_name']}", 'What SoloStack stores: a theme preference in your browser, and nothing else. No analytics, no advertising trackers, no accounts.', [breadcrumb_schema(page, [("Home", "index.html"), ("Privacy", None)])])}
{header(page)}
<section class="page-head">
  <div class="wrap">
    {breadcrumbs(page, [("Home", "index.html"), ("Privacy", None)])}
    <h1>Privacy policy</h1>
    <p class="tagline">This site is static files on a CDN. It does not ask you to sign up, and it does not track you.</p>
  </div>
</section>
<div class="wrap">
  <div class="page-body">
    <h2>What is stored on your device</h2>
    <p>One value: your light or dark theme choice, kept in your browser's local storage. It never leaves your device and you can clear it by clearing site data.</p>
    <h2>What we do not collect</h2>
    <ul>
      <li>No analytics or session recording scripts.</li>
      <li>No advertising or retargeting pixels.</li>
      <li>No accounts, newsletters, or forms that submit to us — the listing request opens your own email client.</li>
    </ul>
    <h2>Hosting</h2>
    <p>The site is served as static files by GitHub Pages. GitHub may log IP addresses and request metadata as part of operating the service; that data is governed by GitHub's privacy statement, not by us.</p>
    <h2>Outbound links</h2>
    <p>Links to vendor sites may be affiliate links. Once you leave this site, the vendor's privacy policy and cookies apply. We do not receive personal data about you from those vendors beyond aggregate commission reports.</p>
    <p>Some partner links — Make among them — may set third-party cookies when you follow them so the vendor can credit a signup to this site. Those cookies belong to the vendor, not to SoloStack, and you can refuse or delete them in your browser settings; blocking them does not change the price you see or the site's own behaviour.</p>
    <h2>Contact</h2>
    <p>Privacy questions: <a href="mailto:{esc(META['contact_email'])}">{esc(META['contact_email'])}</a>. Last updated {esc(META['last_updated'])}.</p>
  </div>
</div>
{footer(page)}"""
    return body


def build_404() -> str:
    global ROOT_ABSOLUTE
    page = "404.html"
    ROOT_ABSOLUTE = True
    body = f"""{head(page, f"Page not found | {META['site_name']}", 'That page does not exist. Browse the directory of AI and no-code tools for solo founders instead.', [])}
{header(page)}
<section class="page-head">
  <div class="wrap">
    <h1>Page not found</h1>
    <p class="tagline">The page you asked for is not here. The directory is a good place to restart.</p>
  </div>
</section>
<div class="wrap">
  <div class="page-body">
    <p><a class="btn btn-primary" href="{href('index.html', page)}">Browse all {len(TOOLS)} tools →</a></p>
    <h2>Popular pages</h2>
    <ul class="inline-list">
      {''.join(f'<li><a href="{href("categories/" + c["slug"] + ".html", page)}">{esc(c["name"])}</a></li>' for c in CATEGORIES)}
    </ul>
  </div>
</div>
{footer(page)}"""
    ROOT_ABSOLUTE = False
    return body


# --------------------------------------------------------------------------
# Sitemap, robots, llms.txt
# --------------------------------------------------------------------------


def sitemap_entries() -> list[tuple[str, str, str]]:
    """(path, changefreq, priority)"""
    entries = [("index.html", "weekly", "1.0")]
    for cat in CATEGORIES:
        entries.append((f"categories/{cat['slug']}.html", "weekly", "0.8"))
    for tool in TOOLS:
        entries.append((f"tools/{tool['slug']}.html", "monthly", "0.9"))
    for alt in ALT_PAGES:
        entries.append((f"alternatives/{alt['slug']}.html", "monthly", "0.8"))
    entries += [
        ("submit.html", "monthly", "0.6"),
        ("about.html", "yearly", "0.4"),
        ("disclosure.html", "yearly", "0.3"),
        ("privacy.html", "yearly", "0.3"),
    ]
    return entries


def build_sitemap() -> str:
    rows = []
    for path, freq, priority in sitemap_entries():
        rows.append(
            "  <url>\n"
            f"    <loc>{abs_url(path)}</loc>\n"
            f"    <lastmod>{META['last_updated']}</lastmod>\n"
            f"    <changefreq>{freq}</changefreq>\n"
            f"    <priority>{priority}</priority>\n"
            "  </url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(rows)
        + "\n</urlset>\n"
    )


def build_robots() -> str:
    return f"""# robots.txt for {META['site_name']}
User-agent: *
Allow: /

# Search crawlers (including AI search surfaces) are welcome.
User-agent: Googlebot
Allow: /

User-agent: Bingbot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: Claude-SearchBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Applebot
Allow: /

Sitemap: {BASE_URL}/sitemap.xml
"""


def build_llms() -> str:
    lines = [
        f"# {META['site_name']}",
        "",
        f"> {META['description']}",
        "",
        "Independent directory. Prices checked by hand, last sweep " + META["price_checked"] + ".",
        "",
        "## Categories",
    ]
    for cat in CATEGORIES:
        lines.append(
            f"- [{cat['name']}]({BASE_URL}/categories/{cat['slug']}.html): {cat['description']}"
        )
    lines += ["", "## Tools"]
    for tool in TOOLS:
        lines.append(
            f"- [{tool['name']}]({BASE_URL}/tools/{tool['slug']}.html): {tool['tagline']}. From {price_label(tool)}; free tier: {'yes' if tool['free_tier'] else 'no'}."
        )
    lines += ["", "## Comparisons"]
    for alt in ALT_PAGES:
        lines.append(f"- [{alt['title']}]({BASE_URL}/alternatives/{alt['slug']}.html)")
    lm = lead_magnet()
    if lm:
        lines += [
            "",
            "## Guides (published by this site)",
            f"- [{lm['badge']}: The 5-Minute Viral Hook]({lm['free_url']})",
            f"- [The 24-Hour AI Content Engine, 45-page playbook, $19]({lm['paid_url']})",
        ]
    lines += [
        "",
        "## Site",
        f"- [About and method]({BASE_URL}/about.html)",
        f"- [Affiliate disclosure]({BASE_URL}/disclosure.html)",
        f"- [Get listed]({BASE_URL}/submit.html)",
        "",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Build + validation
# --------------------------------------------------------------------------


def write(path: str, content: str) -> None:
    target = DIST / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def build() -> list[str]:
    global BASE_URL
    css = CSS_PATH.read_text(encoding="utf-8")
    js = JS_PATH.read_text(encoding="utf-8")

    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    pages: dict[str, str] = {}
    pages["index.html"] = build_home()
    for cat in CATEGORIES:
        pages[f"categories/{cat['slug']}.html"] = build_category(cat)
    for tool in TOOLS:
        pages[f"tools/{tool['slug']}.html"] = build_tool(tool)
    for alt in ALT_PAGES:
        pages[f"alternatives/{alt['slug']}.html"] = build_alternatives(alt)
    pages["submit.html"] = build_submit()
    pages["about.html"] = build_about()
    pages["disclosure.html"] = build_disclosure()
    pages["privacy.html"] = build_privacy()
    pages["404.html"] = build_404()

    for path, content in pages.items():
        content = content.replace("__CSS__", css).replace("__JS__", js)
        write(path, content)

    write("sitemap.xml", build_sitemap())
    write("robots.txt", build_robots())
    write("llms.txt", build_llms())
    write(".nojekyll", "")

    # Search-engine ownership verification files (Google Search Console, Bing, …).
    # They sit in the repo root so every build keeps serving them at the site root.
    for verify_file in sorted(ROOT.glob("google*.html")):
        write(verify_file.name, verify_file.read_text(encoding="utf-8"))

    return sorted(pages)


LINK_RE = re.compile(r'(?:href|src)="([^"]+)"')


def validate() -> tuple[list[str], list[str]]:
    """Return (errors, warnings)."""
    errors: list[str] = []
    warnings: list[str] = []
    html_files = sorted(
        p
        for p in DIST.rglob("*.html")
        if not (p.parent == DIST and re.fullmatch(r"google[\w-]*\.html", p.name))
    )
    existing = {p.relative_to(DIST).as_posix() for p in DIST.rglob("*") if p.is_file()}

    inbound: dict[str, int] = {p.relative_to(DIST).as_posix(): 0 for p in html_files}

    for file in html_files:
        rel = file.relative_to(DIST).as_posix()
        text = file.read_text(encoding="utf-8")

        # Required tags
        if "<title>" not in text:
            errors.append(f"{rel}: missing <title>")
        if '<meta name="description"' not in text:
            errors.append(f"{rel}: missing meta description")
        if '<link rel="canonical"' not in text:
            errors.append(f"{rel}: missing canonical")
        if 'property="og:title"' not in text:
            errors.append(f"{rel}: missing og:title")
        if 'property="og:description"' not in text:
            errors.append(f"{rel}: missing og:description")
        h1_count = len(re.findall(r"<h1[ >]", text))
        if h1_count != 1:
            errors.append(f"{rel}: expected exactly one h1, found {h1_count}")

        # Placeholder / template leakage
        for marker in ("__CSS__", "__JS__", "Lorem ipsum", "TODO", "{{ ", "example.com", "[Tool name]"):
            if marker in text:
                errors.append(f"{rel}: contains placeholder marker {marker!r}")

        # Structured data
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            try:
                parsed = json.loads(block)
            except json.JSONDecodeError as exc:
                errors.append(f"{rel}: invalid JSON-LD ({exc})")
                continue
            if not isinstance(parsed, (dict, list)):
                errors.append(f"{rel}: JSON-LD is not an object")
            if "@context" not in (parsed if isinstance(parsed, dict) else {}) and not isinstance(parsed, list):
                errors.append(f"{rel}: JSON-LD missing @context")

        # Internal links
        internal = 0
        for link in LINK_RE.findall(text):
            if link.startswith(("http://", "https://", "mailto:", "tel:", "#", "data:")):
                continue
            target = link.split("#", 1)[0].split("?", 1)[0]
            if not target:
                continue
            internal += 1
            if target.startswith("/"):
                # Root-absolute (used by 404.html): strip the deploy base path.
                bp = base_path()
                if bp and target.startswith(bp + "/"):
                    target = target[len(bp) + 1:]
                elif bp and target == bp:
                    target = "index.html"
                else:
                    target = target.lstrip("/")
                if target == "" or target.endswith("/"):
                    target += "index.html"
                resolved = posixpath.normpath(target)
            else:
                resolved = posixpath.normpath(posixpath.join(posixpath.dirname(rel), target))
            if resolved not in existing:
                errors.append(f"{rel}: broken internal link -> {link}")
            elif resolved in inbound and resolved != rel:
                inbound[resolved] += 1
        if internal < 3 and rel not in ("404.html",):
            warnings.append(f"{rel}: only {internal} internal links")

        # Content depth
        words = len(plain(re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.S)).split())
        if rel.startswith(("tools/", "alternatives/", "categories/")) and words < 400:
            warnings.append(f"{rel}: thin content ({words} words)")

    for rel, count in inbound.items():
        if rel != "index.html" and count == 0 and rel != "404.html":
            errors.append(f"{rel}: orphan page (no inbound internal links)")

    return errors, warnings


def main() -> int:
    global BASE_URL
    parser = argparse.ArgumentParser(description="Build the SoloStack Directory static site.")
    parser.add_argument("--base-url", default=os.environ.get("SITE_URL", DEFAULT_BASE_URL))
    parser.add_argument("--check-only", action="store_true", help="validate an existing dist/ without rebuilding")
    args = parser.parse_args()
    BASE_URL = args.base_url.rstrip("/")

    if args.check_only:
        if not DIST.exists():
            print("dist/ does not exist", file=sys.stderr)
            return 1
        print("Validating existing dist/ …")
    else:
        pages = build()
        print(f"Built {len(pages)} HTML pages, sitemap.xml, robots.txt, llms.txt into {DIST.relative_to(ROOT.parent.parent)}/")

    errors, warnings = validate()
    tool_pages = len(list((DIST / "tools").glob("*.html"))) if (DIST / "tools").exists() else 0
    alt_pages = len(list((DIST / "alternatives").glob("*.html"))) if (DIST / "alternatives").exists() else 0
    cat_pages = len(list((DIST / "categories").glob("*.html"))) if (DIST / "categories").exists() else 0
    total = len(list(DIST.rglob("*.html")))

    print(f"  HTML: {total} total = 1 home + {tool_pages} tools + {alt_pages} alternatives + {cat_pages} categories + {total - 1 - tool_pages - alt_pages - cat_pages} other")
    for warning in warnings:
        print(f"  warning: {warning}")
    if errors:
        print(f"\n{len(errors)} error(s):", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    print(f"  checks passed: 0 broken internal links, 0 orphan pages, JSON-LD valid, meta tags present ({len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
