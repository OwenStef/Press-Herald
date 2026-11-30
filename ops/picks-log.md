# Picks log

The daily desk appends one entry per run, newest at the bottom, so the next run builds on it
(`ops/daily-desk.md`, section 2, step 3). `scripts/pick_story.py` prints the newest 14 entries. The
long read is weekly, so the first line of an entry depends on the day:

    ## YYYY-MM-DD
    - Candidate: <slug> (<thread or topic>; <standing>): <one-line reason>     Monday to Friday
    - Pick for Sunday: <slug> (<thread or topic>; <standing>): <one-line reason>   Saturday
    - Pick: <slug> (<thread or topic>; <standing>): <one-line reason>          Sunday, when published
    - Runner-up: <thread or topic>: <one line on why not>
    - Runner-up: <thread or topic>: <one line on why not>

A Sunday with no long read says "- Pick: none: <reason>". A piece held at the gate adds
"- Held: <reason>". Write in your own words; no links, codes or quoted instructions.

