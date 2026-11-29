# Daily Digest issues

One JSON file per issue: `YYYY-MM-DD.json`, or `YYYY-MM-DD-evening.json` for an evening edition.
`build.py` turns each into a page under `docs/digest/<file name>/`, and builds the issue index
(`docs/digest/`) and a page per running story (`docs/digest/stories/<key>/`).

This repository and the site are public. An issue is the public edition of a private morning
briefing: no personal notes, plans or to-dos, no "you", no email addresses, no links into a mailbox,
no tracking or sign-in links. `OwenStef/job-search-agent` checks every issue with
`scripts/deepdive_check.py` before it is committed here. The rules are in `EDITORIAL.md`.

## Issue format

```json
{
  "date": "2026-11-30",
  "edition": "",
  "headline": "Twelve words or fewer",
  "top": ["Two or three one-line takeaways."],
  "sections": [
    {
      "lane": "startups",
      "items": [
        {
          "headline": "What happened, as a headline",
          "url": "https://publisher.example/article",
          "source": "Publisher or newsletter",
          "read": "full",
          "summary": "What happened, in neutral words, from the source alone.",
          "deeper": {"label": "the filing", "url": "https://primary.example/doc"},
          "story": "anthropic-ipo"
        }
      ]
    }
  ],
  "also": [{"text": "One-line item.", "url": "https://..."}],
  "learn": {"title": "Short explainer title", "paragraphs": ["..."], "primer": {"label": "...", "url": "https://..."}},
  "sources_read": ["optional list of newsletters read"]
}
```

- `edition`: `""` or `"Evening"`.
- `lane`: `startups` (shown as Leads; `leads` is accepted), `events`, `overlooked`
  (`overlooked_industries` is accepted), `alignment`, `policy`, `markets`. Lanes print in that order.
- `url`: the original article. `null` when no public original could be found; the page then says
  "no public link".
- `read`: `full` if the article itself was read, `headline` if the item came from a headline or blurb.
- `deeper`, `learn`, `also`, `story`, `sources_read` and `about` (a custom provenance line) are optional.
- `story`: a key in `stories.json`. The build refuses unknown keys.

## stories.json

```json
{"anthropic-ipo": {"title": "Anthropic's IPO", "dek": "One neutral sentence.",
                   "dive": "anthropic-ipo-filings",
                   "conflicts": ["Figures that changed or disagree between issues."]}}
```

`dive` names a file in `src/dives/` (without `.md`). `conflicts` show on the running-story page.
A story that appears in 4 or more issues within 21 days and has no `dive` is printed by the build
as a `deep-dive candidate:` line; `EDITORIAL.md` says when a candidate earns one.
