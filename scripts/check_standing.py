"""Check Standing Story files before they are published.

Usage: python3 scripts/check_standing.py src/standing/*.json [--today YYYY-MM-DD]
Exit 1 on any ERROR. The shape is in src/standing/README.md; the rules are EDITORIAL.md.
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sitecheck import text_problems, url_problems, weak  # noqa: E402


URL_IN_TEXT = re.compile(r"https?://|www\.", re.I)
PARTIAL_DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")


def check(st, today=None):
    errs, warns = [], []
    for k in ("title", "dek", "as_of", "summary", "indicators", "updates"):
        if k not in st:
            errs.append(f"missing {k}")
    try:
        as_of = dt.date.fromisoformat(st.get("as_of", ""))
        if today and (today - as_of).days > 3:
            warns.append(f"as_of {as_of} is more than 3 days old")
    except ValueError:
        errs.append("as_of must be YYYY-MM-DD")
        as_of = None

    def src(s, where):
        if not isinstance(s, dict) or not s.get("url") or not s.get("publisher"):
            errs.append(f"{where}: needs a source with publisher and url")
            return
        errs.extend(f"{where}: {p}" for p in url_problems(s["url"]))
        if " via " in str(s.get("publisher", "")):
            warns.append(f"{where}: syndicated copy ({s['publisher']}); replace with the original when it can be opened")
        if weak(s["url"]):
            errs.append(f"{where}: not a citable source (aggregator, relay or encyclopedia): {s['url']}")

    def date(d, where):
        try:
            x = dt.date.fromisoformat(str(d))
            if as_of and x > as_of + dt.timedelta(days=400):
                errs.append(f"{where}: date {d} is implausible")
        except ValueError:
            errs.append(f"{where}: date must be YYYY-MM-DD, got {d}")

    texts = [("title", st.get("title", "")), ("dek", st.get("dek", ""))]
    for n, x in enumerate(st.get("summary", [])):
        texts.append(("summary", x.get("text", "")))
        if not x.get("sources"):
            errs.append(f"summary {n + 1} has no source")
        for s in x.get("sources", []):
            src(s, f"summary {n + 1}")
    ids = set()
    for ind in st.get("indicators", []):
        i = ind.get("id", "?")
        if i in ids:
            errs.append(f"duplicate indicator id {i}")
        ids.add(i)
        for k in ("name", "measures", "availability"):
            if not ind.get(k):
                errs.append(f"indicator {i} needs {k}")
        texts += [("indicator", ind.get("name", "")), ("indicator", ind.get("measures", ""))]
        pts = ([("current", ind["current"])] if ind.get("current") else []) + [("history", h) for h in ind.get("history", [])]
        for kind, p in pts:
            if p.get("value") in (None, ""):
                errs.append(f"indicator {i} {kind}: empty value")
            date(p.get("date"), f"indicator {i} {kind}")
            src(p.get("source"), f"indicator {i} {kind}")
        hist = [h.get("date", "") for h in ind.get("history", [])]
        if hist != sorted(hist):
            warns.append(f"indicator {i}: history should be oldest first")
        if ind.get("current") and hist and ind["current"].get("date", "") < max(hist):
            errs.append(f"indicator {i}: current is older than its newest history entry")
        if ind.get("next"):
            date(ind["next"].get("date"), f"indicator {i} next")
            src(ind["next"].get("source"), f"indicator {i} next")
    # Optional fields: state, explainer, indicator headline flags.
    if "state" in st:
        t = st["state"]
        if not isinstance(t, str) or not t.strip():
            errs.append("state must be a non-empty string")
        else:
            texts.append(("state", t))
            if len(t.split()) > 30:
                errs.append(f"state is {len(t.split())} words; the limit is 30")
            if URL_IN_TEXT.search(t):
                errs.append("state must not contain a URL")
    ex = st.get("explainer")
    if ex is not None:
        if not isinstance(ex, dict):
            errs.append("explainer must be an object with what, why and how")
            ex = {}
        for part, lo, hi in (("what", 1, 3), ("why", 1, 3), ("how", 3, 10)):
            entries = ex.get(part)
            if not isinstance(entries, list) or not lo <= len(entries) <= hi:
                errs.append(f"explainer.{part} must be a list of {lo} to {hi} entries")
                continue
            for n, e in enumerate(entries):
                where = f"explainer.{part} {n + 1}"
                if not isinstance(e, dict) or not e.get("text"):
                    errs.append(f"{where}: needs text")
                    continue
                texts.append((where, e["text"]))
                if not e.get("sources"):
                    errs.append(f"{where} has no source")
                for s in e.get("sources", []):
                    src(s, where)
                if part == "how":
                    d = str(e.get("date", ""))
                    if not PARTIAL_DATE.match(d):
                        errs.append(f"{where}: date must be YYYY, YYYY-MM or YYYY-MM-DD, got {d}")
                    else:
                        try:
                            dt.date.fromisoformat((d + "-01-01")[:10])
                        except ValueError:
                            errs.append(f"{where}: not a real date: {d}")
            if part == "how":
                ds = [str(e.get("date", "")) for e in entries if isinstance(e, dict)]
                if ds != sorted(ds):
                    errs.append("explainer.how must be oldest first")
    heads = [i for i in st.get("indicators", []) if i.get("headline")]
    for ind in heads:
        if ind["headline"] is not True:
            errs.append(f"indicator {ind.get('id', '?')}: headline must be true or absent")
        if not ind.get("current"):
            errs.append(f"indicator {ind.get('id', '?')}: a headline figure needs a current value")
    if len(heads) > 2:
        errs.append(f"{len(heads)} headline indicators; the limit is 2")
    for n, u in enumerate(st.get("updates", [])):
        date(u.get("date"), f"update {n + 1}")
        texts.append(("update", u.get("text", "")))
        if not u.get("sources"):
            errs.append(f"update {n + 1} ({u.get('date')}) has no source")
        for s in u.get("sources", []):
            src(s, f"update {n + 1}")
    for n, w in enumerate(st.get("watch", [])):
        date(w.get("date"), f"watch {n + 1}")
        src(w.get("source"), f"watch {n + 1}")
        texts.append(("watch", w.get("event", "")))
    for where, t in texts:
        e, w = text_problems(t, where)
        errs += e
        warns += w
    return errs, warns


def main(argv):
    today = None
    if "--today" in argv:
        i = argv.index("--today")
        today = dt.date.fromisoformat(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    worst = 0
    for path in argv:
        if path.endswith("feeds.json"):
            continue
        try:
            st = json.loads(Path(path).read_text())
        except (OSError, ValueError) as e:
            print(f"ERROR {path}: not valid JSON: {e}")
            worst = 1
            continue
        errs, warns = check(st, today)
        for e in errs:
            print(f"ERROR {path}: {e}")
        for w in warns:
            print(f"WARN  {path}: {w}")
        print(f"{path}: {len(errs)} errors, {len(warns)} warnings")
        worst = max(worst, 1 if errs else 0)
    return worst


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
