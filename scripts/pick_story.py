"""Pick today's long-read candidates from the digest. No network, no model.

Usage: python3 scripts/pick_story.py [--today YYYY-MM-DD] [--top 8]

Prints JSON: {"queue": <first open line of ops/longread-queue.txt or null>, "candidates": [...],
"context": {...}}. A candidate is a running story that has kept developing: items on several days,
spread over weeks, with news since its last deep dive. "context" is what the desk reads before it
picks (ops/daily-desk.md, step 2): the long-read archive, the last 7 days of digest headlines,
each Standing Story's watch list for the next 14 days and its updates from the last 7 days, and
the newest entries of ops/picks-log.md. The score only orders the list; the desk decides.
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
PICKS_LOG = ROOT / "ops" / "picks-log.md"
STANDING = ROOT / "src" / "standing"
STANDING_ORDER = ["ai-industry", "ai-safety", "politics", "geopolitics", "jobs-and-ai",
                  "san-francisco", "markets-economy"]
RECENT_DAYS = 7      # digest headlines and standing updates shown as context
WATCH_DAYS = 14      # how far ahead the watch lists are shown
LOG_ENTRIES = 14     # picks-log entries shown


def front_matter(text):
    out = {}
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    for line in (m.group(1).splitlines() if m else []):
        k, _, v = line.partition(":")
        if v.strip():
            out[k.strip()] = v.strip().strip('"')
    return out


def section_of_story(key, feeds):
    for k in STANDING_ORDER:
        if key in feeds.get(k, {}).get("stories", []):
            return k
    return None


def context(today, stories, feeds):
    """What the desk reads before it picks, in one place."""
    thread_of = {v["dive"]: k for k, v in stories.items() if v.get("dive")}
    archive = []
    for p in DIVES.glob("*.md"):
        fm = front_matter(p.read_text())
        archive.append({"slug": p.stem, "title": fm.get("title", ""), "date": fm.get("date", ""),
                        "standing": fm.get("standing"), "thread": thread_of.get(p.stem)})
    archive.sort(key=lambda a: a["date"], reverse=True)

    digest = []
    for p in sorted(DIGEST.glob("20*.json")):
        d = json.loads(p.read_text())
        day = dt.date.fromisoformat(d["date"])
        if 0 <= (today - day).days < RECENT_DAYS:
            for sec in d.get("sections", []):
                for it in sec.get("items", []):
                    digest.append({"date": d["date"], "lane": sec.get("lane"), "story": it.get("story"),
                                   "headline": it.get("headline", "")})
    digest.sort(key=lambda r: r["date"], reverse=True)

    watch, updates = [], []
    for key in STANDING_ORDER:
        path = STANDING / f"{key}.json"
        if not path.exists():
            continue
        st = json.loads(path.read_text())
        for w in st.get("watch", []):
            try:
                ahead = (dt.date.fromisoformat(w["date"]) - today).days
            except (KeyError, ValueError):
                continue
            if 0 <= ahead <= WATCH_DAYS:
                watch.append({"date": w["date"], "standing": key, "event": w.get("event", "")})
        for u in st.get("updates", []):
            try:
                age = (today - dt.date.fromisoformat(u["date"])).days
            except (KeyError, ValueError):
                continue
            if 0 <= age < RECENT_DAYS:
                updates.append({"date": u["date"], "standing": key, "text": u.get("text", "")})
    watch.sort(key=lambda w: w["date"])
    updates.sort(key=lambda u: u["date"], reverse=True)

    log = []
    if PICKS_LOG.exists():
        entries = re.split(r"\n(?=## \d{4}-\d\d-\d\d)", PICKS_LOG.read_text())
        log = [e.strip() for e in entries if re.match(r"## \d{4}-\d\d-\d\d", e.strip())][-LOG_ENTRIES:]
    return {"archive": archive, "digest_last_7_days": digest, "watch_next_14_days": watch,
            "standing_updates_last_7_days": updates, "picks_log_recent": log}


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
    top = 8
    if "--today" in argv:
        today = dt.date.fromisoformat(argv[argv.index("--today") + 1])
    if "--top" in argv:
        top = int(argv[argv.index("--top") + 1])
    stories = json.loads((DIGEST / "stories.json").read_text())
    feeds_path = STANDING / "feeds.json"
    feeds = json.loads(feeds_path.read_text()) if feeds_path.exists() else {}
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
        rows.append({"story": key, "title": stories[key]["title"], "standing": section_of_story(key, feeds),
                     "score": s, "items_14d": r14,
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
    print(json.dumps({"today": today.isoformat(), "queue": queue, "candidates": rows[:top],
                      "context": context(today, stories, feeds)}, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
