# SoloStack Directory

A static, programmatic-SEO directory of AI and no-code tools for solo founders:
26 tool reviews, 11 "alternatives" comparison pages, 6 category pages, and an
editorial home page. Built to be hosted free on GitHub Pages.

```
solostack-directory/
├── build.py              # the whole generator, standard library only
├── data/tools.json       # all content and pricing data (edit this, not the HTML)
├── assets/styles.css     # design system, inlined at build time
├── assets/app.js         # theme toggle + live search/filter, inlined at build time
├── scripts/screenshot.py # optional preview renders (needs Playwright)
├── scripts/deploy-pages.sh # build + publish dist/ to the gh-pages branch
├── deploy/               # optional GitHub Actions workflow (see Deploy)
├── dist/                 # generated site — this is what you deploy
├── preview-home.png      # rendered homepage preview
└── .github/workflows/    # GitHub Pages deploy workflow
```

## Build

```bash
cd projects/solostack-directory
python3 build.py
```

No dependencies. The build writes `dist/` and then validates it: broken internal
links, orphan pages, missing titles/meta/canonicals, unparseable JSON-LD, and
placeholder leakage all fail the build with exit code 1.

Preview locally:

```bash
python3 -m http.server 8000 --directory dist
# open http://localhost:8000
```

## Deploy to GitHub Pages

The live site is **https://khk1211-ai.github.io/solostack-directory/**, published
from the `gh-pages` branch of `khk1211-ai/solostack-directory` (Pages source:
*Deploy from a branch → gh-pages → / (root)*).

Publish a content update:

```bash
./scripts/deploy-pages.sh          # build with validation, then push dist/ to gh-pages
git push origin main               # keep the sources in sync as well
```

`BASE_URL` controls canonicals, Open Graph URLs, `sitemap.xml`, `robots.txt` and
`llms.txt`. The default is the Pages URL; override it for one run with
`python3 build.py --base-url https://example.com` or
`SITE_URL=https://example.com ./scripts/deploy-pages.sh`.

### Optional: switch to the GitHub Actions workflow

`deploy/github-pages-workflow.yml` is the equivalent workflow (build `dist/` and
publish it with `actions/deploy-pages`). It lives outside `.github/` because the
account's current GitHub App connection can push file contents but is not
allowed to create files under `.github/workflows/`. Once that `workflows`
permission is granted:

```bash
mkdir -p .github/workflows && git mv deploy/github-pages-workflow.yml .github/workflows/deploy.yml
git commit -m "Deploy with GitHub Actions" && git push
```

Then set Pages source to *GitHub Actions* and, optionally, the repository
variable `SITE_URL` (Settings → Secrets and variables → Actions → Variables) to
the production origin with no trailing slash.

### Custom domain

Add a `CNAME` file containing the bare domain at the repo root; the deploy
script copies everything in `dist/`, so add it to `dist/` after the build (or
keep it in `assets/` and copy it) and point DNS at GitHub.

## Editing content

Everything lives in `data/tools.json`.

- `meta` — site name, description, contact email, the price-check date
  (`price_checked`), and `sponsors` (see below).
- `categories[]` — `slug`, `name`, `short`, `icon`, `description`, `intro`,
  `how_to_choose`.
- `tools[]` — one object per tool:
  - `slug`, `name`, `category`, `tagline`, `website`, `score` (editorial 1-5)
  - `summary` (used on cards and in the meta description), `overview` (the body
    paragraph), `best_for`
  - `free_tier` (bool) + `free_tier_detail`, `entry_price`, `price_note`
  - `plans[]` — `{name, price, period, note}` for the pricing table
  - `features[]`, `pros[]`, `cons[]`
  - `alternatives[]` — slugs of related tools; `alternative_to[]` — names of the
    tools this one replaces
  - `affiliate` — `{status, details, program, url}` where status is one of
    `active`, `paused`, `none`, `creator-only`, `partner-program`, `unverified`
  - `faq[]` — extra Q&A; the generator adds four data-driven questions
  - `source` (vendor pricing URL), `verified` (date), `badge`, `featured`
  - optional `affiliate_link` — when you are approved for a program, put your
    tracking URL here and the "Visit" button switches to it with
    `rel="sponsored nofollow"`.
  - optional `affiliate.disclosure_note` — one sentence rendered only in the
    disclosure table, for cases where the program exists but this site does not
    use a tracking code for it.
- `alternatives_pages[]` — `slug`, `target` (tool slug), `title`, `intro`, `why`,
  `picks[]` (tool slugs), `also_consider[]`, `verdict`, `faq[]`.

Adding a tool: append to `tools[]`, then add its slug to the relevant
`alternatives` arrays so it is not orphaned (the build fails if nothing links to
it). Category pages and the homepage pick it up automatically.

### Sponsored slot ($99/month)

When a sponsor pays, add one entry to `meta.sponsors`:

```json
"sponsors": [
  {
    "name": "TheirTool",
    "tagline": "One line on what it does for solo founders.",
    "url": "https://theirtool.com/?ref=solostack",
    "category": "AI App Builders",
    "offer": "From $19/mo"
  }
]
```

The homepage slot then renders as a labeled "Sponsored" card linking out with
`rel="sponsored"`. Remove the entry when the month ends. The empty slot stays
visible until then, which is also the sales asset.

## Prices

`meta.price_checked` is printed on every pricing table and in the footer. Prices
were read from vendor pricing pages on **December 2, 2026**, with per-tool
`verified` dates printed where a listing was checked later (ElevenLabs and Murf,
December 6, 2026). Re-check the 26 `source` URLs, update `plans`/`entry_price`/`price_note`, bump the date, and
rebuild. Affiliate terms change just as often; `affiliate.details` carries the
specifics and the disclosure page renders them automatically.

## Affiliate link rules

This site is fed by search engines, so a tracking code may only go on a tool
whose partner terms allow search-referred visits.

- **Opus Clip — no `affiliate_link` on this site.** Its partner rules count any
  visit that came from Google or Bing (organic results included) as a violation,
  so the Opus Clip code `?via=hyogwon` is used only on non-search channels (X,
  Threads, Medium, YouTube descriptions) and never in `data/tools.json`. The
  review page links to `https://www.opus.pro` as a plain link.
- Make (`pc=hyogwonkim`) and other programs without that clause may be wired
  here.

## Preview screenshots (optional)

```bash
pip install playwright
python3 -m playwright install chromium
python3 scripts/screenshot.py
```

Writes `preview-home.png` (full page), `preview-home-dark.png`,
`preview-tool.png`, `preview-alternatives.png`, and `preview-mobile.png`.

## What the generator handles for SEO

- One canonical URL per page, Open Graph and Twitter tags, descriptive titles
  under ~62 characters.
- JSON-LD: `SoftwareApplication` + `Offer`, `BreadcrumbList`, `FAQPage`,
  `ItemList`, `WebSite`, `Organization` — all parsed and validated at build time.
- Internal linking: every page links to its category, related tools, and at
  least one comparison; the build refuses to ship an orphan page.
- `sitemap.xml` with lastmod, `robots.txt` that welcomes search and AI-search
  crawlers (OAI-SearchBot, Claude-SearchBot, PerplexityBot), and `llms.txt`.
- No JavaScript is required to read any page: search, filtering, and the theme
  toggle are progressive enhancements.
