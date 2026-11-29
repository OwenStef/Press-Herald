# The Deep Dive

A dated, newspaper-style archive of long reads. Each deep dive is one Markdown file; a small
build script turns them into a static site in `docs/`, which GitHub Pages serves.

The site is unlisted: every page carries `<meta name="robots" content="noindex">`, and nothing
links to it from anywhere else. The repository itself is public, so keep anything personal out
of `src/`.

## Read it

- Online, once Pages is on: `https://owenstef.github.io/Press-Herald/`
- Locally: open `docs/index.html` in a browser.

## Turn on GitHub Pages (one time)

Settings → Pages → Build and deployment → Source: **Deploy from a branch** → Branch: **main**,
folder **/docs** → Save. The site appears at the address above a minute or two later.

## Add a deep dive

1. Write `src/dives/<slug>.md`. Start it with front matter:

   ```
   ---
   title: "Headline under 70 characters"
   dek: "One-sentence standfirst."
   date: 2026-12-06
   section: "History"
   lead: true
   ---
   ```

   `lead: true` makes it the front-page lead for its date. `figure: <chart-name>` shows one of
   its charts beside the lead.
2. If it has charts, add them to `charts.py` and run `python3 charts.py`. Place a chart in the
   text with a line that reads `<!-- figure: chart-name -->`.
3. Run `python3 build.py` (needs Python 3.9+ and pandoc). The front page, the archive index and
   the "more from the archive" lists update themselves.
4. Commit `src/` and `docs/` together.

## The Daily Digest

`src/digest/` holds one JSON file per daily digest issue, and `src/digest/stories.json` the
threads that tie issues together, each filed under a Standing Story. Format and rules: `src/digest/README.md`. New issues
arrive from the `/news` routine in `OwenStef/job-search-agent` once it is switched on there.
The site's standards are in `EDITORIAL.md`, published as the Standards page.

## Standing Stories and the daily long read

`src/standing/` holds seven pages kept current every morning, each opening with the desk's call and dated forecasts, scored on `/standing/scorecard/` (format: `src/standing/README.md`).
`ops/daily-desk.md` is the morning procedure that updates them and writes at most one long read;
`ops/longread-queue.txt` is the editor's list of topics to take first. Before anything goes out:

```
python3 scripts/check_standing.py src/standing/*.json --today YYYY-MM-DD
python3 scripts/check_dive.py src/dives/<slug>.md --longread --report ops/checks/<slug>.check.json
python3 scripts/pick_story.py --today YYYY-MM-DD     # ranks long-read candidates
```

## Writing conventions

- `## Heading {#id data-years="1877–1920"}` puts a small dates label above a section heading.
- `::: glance`, `::: timeline` and `::: callout` are styled blocks (pandoc fenced divs).
- Cite with `[3]` or `[3, 7]`; numbers point into the final `## Sources` numbered list and
  become links.

## Layout

```
build.py            builds docs/ (and preview/, a one-page version, ignored by git)
charts.py           draws the charts as theme-aware SVG into src/charts/
src/dives/          one Markdown file per deep dive
src/digest/         one JSON file per daily digest issue, plus stories.json
src/digest/context/ each thread's running narrative (checked by scripts/check_story.py)
src/standing/       the Standing Story pages, plus feeds.json
ops/                the daily desk procedure, briefs, editor's queue and fact-check reports
scripts/            checkers and the long-read picker (stdlib only), and make_share_images.py
EDITORIAL.md        the site's standards (also the /standards/ page)
src/charts/         generated figure snippets
src/assets/         style.css, site.js, the link-preview card and the icons
docs/               the built site (do not edit by hand)
```

Link previews: every page carries Open Graph and Twitter tags (title, description, and the card
`src/assets/share-card.png`), so a shared link shows the nameplate card. `SITE_URL` in build.py
must match the live address. To redraw the card or icons, run
`python3 scripts/make_share_images.py FONT_DIR` (needs Pillow and the site's fonts; see the script).

`robots.txt` in `docs/` is a backstop only: crawlers read robots.txt at a domain's root, so on a
project site the noindex tag is what keeps pages out of search results.
