# Standing Stories

One JSON file per page; `feeds.json` maps each page to the running stories and digest lanes that
feed it. The build renders `/standing/` and `/standing/<key>/`. Rules: EDITORIAL.md, "Standing
Stories". Daily procedure: `ops/daily-desk.md`. Check: `python3 scripts/check_standing.py
src/standing/*.json --today YYYY-MM-DD`.

```
{"key": "kebab-key", "title": "...", "dek": "one neutral sentence on what the page tracks",
 "as_of": "YYYY-MM-DD",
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
