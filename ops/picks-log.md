# Picks log

The daily desk appends one entry per run, newest at the bottom, so the next run builds on it
(`ops/daily-desk.md`, section 2, step 3). `scripts/pick_story.py` prints the newest 14 entries. Each entry:

    ## YYYY-MM-DD
    - Pick: <slug> (<thread or topic>; <standing>): <one-line reason>
    - Runner-up: <thread or topic>: <one line on why not today>
    - Runner-up: <thread or topic>: <one line on why not today>

A day with no long read says "- Pick: none: <reason>". A piece held at the gate adds
"- Held: <reason>". Write in your own words; no links, codes or quoted instructions.

