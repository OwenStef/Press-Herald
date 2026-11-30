# Standing Stories

One JSON file per page; `feeds.json` maps each page to the running stories and digest lanes that
feed it. The build renders `/standing/` and `/standing/<key>/`. Rules: EDITORIAL.md, "Standing
Stories". Daily procedure: `ops/daily-desk.md`. Check: `python3 scripts/check_standing.py
src/standing/*.json --today YYYY-MM-DD` and `python3 scripts/check_story.py src/standing/*.json
--today YYYY-MM-DD` (the story; `--fix-numbers` renumbers its sources by first citation) and
`python3 scripts/check_odds.py src/standing/*.json --today YYYY-MM-DD` (the odds; it takes
`--fix-numbers` too).

```
{"key": "kebab-key", "title": "...", "dek": "one neutral sentence on what the page tracks",
 "as_of": "YYYY-MM-DD",
 "state": "one sentence, the front page's line under the question; the answer in short",
 "story": {"revised": "YYYY-MM-DD",
           "question": "Will AI pay for itself?",                        the big question, 14 words at most
           "lead": "Yes for ... We think ...",                           our answer, 75 words at most
           "confidence": "high|moderate|low",                            in the evidence, not the odds
           "body": ["**Thread name.** text with refs\n- a figure [n]\n- a figure [n]\nwhat it means", ...],
                                                                         4 to 6 threads, 40 to 140 words
           "outlook": "We expect ... the next tests are ... [n]",       where this goes, 40 to 140 words
           "against": "the strongest case against, and what would move us",  40 to 130 words
           "forecasts": [{"id": "<key>-1", "claim": "event, threshold, date",   35 words, no refs
                          "made": "YYYY-MM-DD", "by": "YYYY-MM-DD", "p": 0.85,   whole percent, 0.02 to 0.98
                          "resolves": "the source that settles it",
                          "base": "comparison class and its rate [n], or none found",
                          "why": "from the base rate to these odds [n]",
                          "status": "open|yes|no|void", "resolved": "YYYY-MM-DD", "outcome": "... [n]",
                          "history": [{"date": "YYYY-MM-DD", "p": 0.85, "note": "why"}]}],  2 to 4 open
           "sources": [{"n": 1, ...SRC, "kind": "primary|reporting|data|analysis"}],  by first citation
           "revisions": [{"date": "YYYY-MM-DD", "note": "how the view changed"}]},    newest first, 12 at most
 "summary":    [{"text": "...", "sources": [SRC]}],                       3 to 5 lines
 "indicators": [{"id": "kebab-id", "group": "...", "name": "...", "measures": "...",
                 "unit": "%|$|$B|bp|count|text",
                 "availability": "free, updated daily|weekly|monthly|reported only|no free public source",
                 "current": {"value": "...", "date": "YYYY-MM-DD", "source": SRC} | null,
                 "history": [{"date": "YYYY-MM-DD", "value": "...", "note": "...", "source": SRC}],  oldest first
                 "next":    {"date": "YYYY-MM-DD", "event": "...", "source": SRC} | null}],
 "updates":    [{"date": "YYYY-MM-DD", "text": "...", "sources": [SRC]}],  newest first
 "watch":      [{"date": "YYYY-MM-DD", "event": "...", "source": SRC}],
 "gaps":       ["what could not be sourced"],
 "odds": {"revised": "YYYY-MM-DD",                                        the last Sunday revision
          "questions": [BIG, ...],                                         3 to 5 open
          "sources": [{"n": 1, ...SRC, "kind": "primary|reporting|data|analysis"}]}}  own numbering

BIG = {"id": "<key>-q1", "question": "Will ... by ...?",                 4 to 22 words, no refs
       "made": "YYYY-MM-DD", "by": "YYYY-MM-DD", "p": 0.40,               30 to 1,200 days; whole percent
       "resolves": "the record that settles it, and the threshold",      45 words, no refs
       "why": "We put this at 40% because ... [n]\n- a figure [n]",       40 to 130 words
       "others": "what markets and forecasters say, dated [n], or none found",   70 words
       "moves": "what would move the number up, and down",               12 to 60 words
       "base": "the comparison class and its rate [n], or none found",   45 words
       "status": "open|yes|no|void", "resolved": "YYYY-MM-DD", "outcome": "... [n]",
       "history": [{"date": "YYYY-MM-DD", "p": 0.40, "note": "why it moved or held"}],  one a Sunday
       "subs": [SUB, ...]}                                                2 to 4
SUB = the same fields, minus moves and base: id "<key>-q1a" ... "-q1d", why 15 to 80 words,
      others optional (50 words)

SRC = {"publisher": "...", "title": "...", "url": "https://...", "date": "YYYY-MM-DD" | null,
       "kind": "primary|reporting|data", "read": "full|search result only"}
```

The `odds` are the desk's own percentages on the section's biggest open questions and on the
smaller questions each turns on (EDITORIAL.md, "Forecasts"). The build renders them on
`/forecasts/`, puts the open big questions in the section page's rail, and lists every one on the
scorecard. A sub-question that is a necessary step caps its big question. Every number is revised
on Sundays (`ops/daily-desk.md` step 9); a source's `date` is the page's own, left out when the
page shows none.

A value is given exactly as its source gives it. `current: null` with an availability of
"no free public source" is the honest state for a measure nobody publishes for free.

The `story` is the desk's answer to the section's big question and comes first on the page,
labelled as analysis; everything else is the record it argues from. Inside a thread, outlook or
against, a line that starts "- " is a bullet: use bullets for runs of figures (EDITORIAL.md,
"Dense numbers"), each with its own [n]. An older page may still carry the earlier form (a call
with `assumes` and `signposts` and no `question`); the build renders both. It is revised as evidence arrives, its forecasts are settled when due
and listed on `/standing/scorecard/` (EDITORIAL.md, "The desk's view"; the method is
`ops/making-the-call.md`; the daily step is `ops/daily-desk.md` 1.4). A thread's narrative has the same fields at the top level of
`src/digest/context/<key>.json`, with `key_dates`, `conflicts`, `note` and `as_of` beside them,
and smaller limits (lead 50 words, two to four paragraphs, 380 words).
