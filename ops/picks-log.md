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


## 2026-11-30
- Candidate: bay-area-layoffs (Bay Area tech layoffs; jobs-and-ai): five issues in three weeks and nine items with no long read yet, and the Dec 4 jobs report gives it a dated hook.
- Runner-up: US chip limits on China: two long reads ran Nov 29, so a follow-up should wait for what Huang's Dec 1 to 3 sessions in Congress produce.
- Runner-up: Data-center backlash: six items since, but the permitting bill's House vote is still open, so the piece would end on an unknown.
