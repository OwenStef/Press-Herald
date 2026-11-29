"""Pick today's long-read candidates from the digest. No network, no model.

Usage: python3 scripts/pick_story.py [--today YYYY-MM-DD] [--top 5]

Prints JSON: {"queue": <first open line of ops/longread-queue.txt or null>, "candidates": [...]}.
A candidate is a running story that has kept developing: items on several days, spread over
weeks, with news since its last deep dive. The daily desk (ops/daily-desk.md) takes the queue
line first, else the top candidate that passes its three-question test.
"""
import datetime as dt
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIGEST = ROOT / "src" / "digest"
DIVES = ROOT / "src" / "dives"
QUEUE = ROOT / "ops" / "longread-queue.txt"


def dive_dates():
    out = {}
    for p in DIVES.glob("*.md"):
        m = re.search(r"^date:\s*(\d{4}-\d\d-\d\d)", p.read_text(), re.M)
        if m:
            out[p.stem] = dt.date.fromisoformat(m.group(1))
    return out


def items_by_story():
    by = defaultdict(list)
    for p in sorted(DIGEST.glob("20*.json")):
        d = json.loads(p.read_text())
        day = dt.date.fromisoformat(d["date"])
        for sec in d.get("sections", []):
            for it in sec.get("items", []):
                if it.get("story"):
                    by[it["story"]].append((day, it.get("headline", "")))
    return by


def score(days, today, last_dive):
    """Higher when a story is active now, has run for weeks, and has news the last dive missed."""
    recent14 = sum(1 for d in days if (today - d).days <= 14)
    distinct30 = len({d for d in days if (today - d).days <= 30})
    span = (max(days) - min(days)).days if days else 0
    since = sum(1 for d in days if last_dive is None or d > last_dive)
    s = 2 * recent14 + distinct30 + min(span, 45) / 9 + since
    if last_dive and (today - last_dive).days < 14:
        s -= 15  # covered in the last two weeks: only a real turn justifies another
    if not days or (today - max(days)).days > 7:
        s -= 10  # gone quiet
    return round(s, 1), recent14, distinct30, span, since


def main(argv):
    today = dt.date.today()
    top = 5
    if "--today" in argv:
        today = dt.date.fromisoformat(argv[argv.index("--today") + 1])
    if "--top" in argv:
        top = int(argv[argv.index("--top") + 1])
    stories = json.loads((DIGEST / "stories.json").read_text())
    dives = dive_dates()
    rows = []
    for key, hits in items_by_story().items():
        if key not in stories:
            continue
        days = [d for d, _ in hits]
        dive = stories[key].get("dive")
        last = dives.get(dive) if dive else None
        s, r14, d30, span, since = score(days, today, last)
        if last and since == 0:
            continue  # nothing new since its deep dive
        rows.append({"story": key, "title": stories[key]["title"], "score": s, "items_14d": r14,
                     "days_30d": d30, "span_days": span, "items_since_last_dive": since,
                     "last_dive": dive, "last_dive_date": last.isoformat() if last else None,
                     "latest": max(days).isoformat(),
                     "recent_headlines": [h for d, h in sorted(hits, reverse=True)[:6]]})
    rows.sort(key=lambda r: -r["score"])
    queue = None
    if QUEUE.exists():
        for line in QUEUE.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                queue = line
                break
    print(json.dumps({"today": today.isoformat(), "queue": queue, "candidates": rows[:top]}, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
