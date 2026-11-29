# Standing Stories

One JSON file per page; `feeds.json` maps each page to the running stories and digest lanes that
feed it. The build renders `/standing/` and `/standing/<key>/`. Rules: EDITORIAL.md, "Standing
Stories". Daily procedure: `ops/daily-desk.md`. Check: `python3 scripts/check_standing.py
src/standing/*.json --today YYYY-MM-DD` and `python3 scripts/check_story.py src/standing/*.json
--today YYYY-MM-DD` (the story; `--fix-numbers` renumbers its sources by first citation).

```
{"key": "kebab-key", "title": "...", "dek": "one neutral sentence on what the page tracks",
 "as_of": "YYYY-MM-DD",
 "state": "one sentence, the front page's line; says what the story's lead says",
 "story": {"revised": "YYYY-MM-DD",
           "lead": "one or two sentences with refs [1] or [2, 5]",      60 words at most
           "body": ["paragraph with refs", ...],                         3 to 6, 40 to 110 words
           "open_questions": ["...", ...],                               1 to 4
           "sources": [{"n": 1, ...SRC, "kind": "primary|reporting|data|analysis"}],  by first citation
           "revisions": [{"date": "YYYY-MM-DD", "note": "how the story changed"}]},   newest first, 12 at most
 "summary":    [{"text": "...", "sources": [SRC]}],                       3 to 5 lines
 "indicators": [{"id": "kebab-id", "group": "...", "name": "...", "measures": "...",
                 "unit": "%|$|$B|bp|count|text",
                 "availability": "free, updated daily|weekly|monthly|reported only|no free public source",
                 "current": {"value": "...", "date": "YYYY-MM-DD", "source": SRC} | null,
                 "history": [{"date": "YYYY-MM-DD", "value": "...", "note": "...", "source": SRC}],  oldest first
                 "next":    {"date": "YYYY-MM-DD", "event": "...", "source": SRC} | null}],
 "updates":    [{"date": "YYYY-MM-DD", "text": "...", "sources": [SRC]}],  newest first
 "watch":      [{"date": "YYYY-MM-DD", "event": "...", "source": SRC}],
 "gaps":       ["what could not be sourced"]}

SRC = {"publisher": "...", "title": "...", "url": "https://...", "date": "YYYY-MM-DD" | null,
       "kind": "primary|reporting|data", "read": "full|search result only"}
```

A value is given exactly as its source gives it. `current: null` with an availability of
"no free public source" is the honest state for a measure nobody publishes for free.

The `story` is the page's running narrative and comes first on the page; everything else is the
record under it. It is revised in place as news comes in (EDITORIAL.md, "Narratives"; the daily
step is `ops/daily-desk.md` 1.4). A thread's narrative has the same fields at the top level of
`src/digest/context/<key>.json`, with `key_dates`, `conflicts`, `note` and `as_of` beside them,
and smaller limits (lead 50 words, two to four paragraphs, 380 words).
