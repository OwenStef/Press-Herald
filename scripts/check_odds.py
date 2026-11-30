"""Check a Standing Story's big questions and the desk's odds on them ("odds"). Stdlib only.

Usage:
  python3 scripts/check_odds.py FILE [FILE ...] [--today YYYY-MM-DD] [--fix-numbers]

FILE is a Standing Story (src/standing/<key>.json, checked: its "odds" object) or a file that is
just an odds object. The rules are EDITORIAL.md, "Forecasts": three to five open big questions
per section, each with the desk's own percentage, the evidence, what markets and forecasters say,
what would move the number, a weekly history, and two to four sub-questions (the things the big
question turns on), each with its own percentage and history. --fix-numbers renumbers the odds'
sources in order of first citation, drops sources nothing cites, and rewrites every [n].
Exit 1 on any ERROR.
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_story import (BAD_HOST, CALL, DASH, HYPE, KINDS, READS, REF, SETTLED, URL,  # noqa: E402
                         dense, nodash, refs, words)

MIN_OPEN, MAX_OPEN = 3, 5       # open big questions per section
SUBS = (2, 4)                   # sub-questions per big question
MAX_HISTORY = 160               # about three years of Sundays
HORIZON = (30, 1200)            # days from 'made' to 'by'
WHY = {"big": (40, 130), "sub": (15, 80)}
OTHERS = {"big": 70, "sub": 50}


def cited(q: dict, subs=True):
    """(owner, key, text) for every field of a question, and of its sub-questions, that may cite."""
    for k in ("why", "others", "base", "outcome"):
        if q.get(k):
            yield q, k, q[k]
    if subs:
        for sq in q.get("subs", []) or []:
            yield from cited(sq, subs=False)


def check_text(label, text, errs, warns, need_ref=False, dense_ok=False):
    text = text or ""
    if URL.search(text):
        errs.append(f"{label}: no URLs in the text")
    if DASH.search(nodash(text)):
        errs.append(f"{label}: no dashes as punctuation")
    if "!" in text:
        errs.append(f"{label}: no exclamation marks")
    if HYPE.search(text):
        errs.append(f"{label}: avoid '{HYPE.search(text).group(0)}'")
    if need_ref and not refs(text):
        errs.append(f"{label}: needs at least one [n]")
    for line in text.split("\n"):
        if line.lstrip().startswith("- ") and not refs(line):
            errs.append(f"{label}: every bullet needs its own [n]: '{line.strip()[:60]}'")
    if not dense_ok:
        for d in dense(text):
            warns.append(f"{label}: three or more figures in one long sentence; split it or use bullets: '{d}...'")


def date(s):
    try:
        return dt.date.fromisoformat(str(s))
    except ValueError:
        return None


def check_question(q, key, today, errs, warns, parent=None):
    tier = "sub" if parent else "big"
    qid = q.get("id") or "?"
    pat = rf"{re.escape(parent)}[a-d]" if parent else rf"{re.escape(key)}-q\d+"
    if key and not re.fullmatch(pat, str(qid)):
        errs.append(f"{qid}: id must be " + (f"'{parent}a', '{parent}b' ..." if parent else f"'{key}-q<number>'"))
    text = q.get("question", "")
    if not text.endswith("?") or not 4 <= len(text.split()) <= 22:
        errs.append(f"{qid}: 'question' must be one question of 4 to 22 words ending in '?'")
    if refs(text) or URL.search(text) or DASH.search(text):
        errs.append(f"{qid}: the question carries no [n], URL or dash")
    res = q.get("resolves", "")
    if not res or words(res) > 45 or refs(res):
        errs.append(f"{qid}: 'resolves' says in at most 45 words, with no [n], what settles it and where")
    why = q.get("why", "")
    lo, hi = WHY[tier]
    if not lo <= words(why) <= hi:
        errs.append(f"{qid}: 'why' is {words(why)} words; {lo} to {hi}")
    if tier == "big" and not CALL.search(why):
        errs.append(f"{qid}: 'why' gives the desk's reasoning in its own voice ('We think', 'We put')")
    check_text(f"{qid} why", why, errs, warns, need_ref=True)
    oth = q.get("others", "")
    if tier == "big" and not oth:
        errs.append(f"{qid}: 'others' says what markets and forecasters put it at, or that none was found")
    if oth:
        if words(oth) > OTHERS[tier]:
            errs.append(f"{qid}: 'others' is {words(oth)} words; at most {OTHERS[tier]}")
        elif not refs(oth) and "found" not in oth:
            errs.append(f"{qid}: 'others' cites its market or forecaster, or says none was found")
        check_text(f"{qid} others", oth, errs, warns)
    if tier == "big":
        mv = q.get("moves", "")
        if not 12 <= words(mv) <= 60:
            errs.append(f"{qid}: 'moves' says in 12 to 60 words what would move the number up or down")
        check_text(f"{qid} moves", mv, errs, warns)
        base = q.get("base", "")
        if not base or words(base) > 45:
            errs.append(f"{qid}: 'base' gives the comparison class and its rate (or says none was found) in at most 45 words")
        check_text(f"{qid} base", base, errs, warns)
    p = q.get("p")
    if not isinstance(p, (int, float)) or not 0.02 <= p <= 0.98 or abs(p * 100 - round(p * 100)) > 1e-9:
        errs.append(f"{qid}: p must be a whole percent from 0.02 to 0.98")
    made, by = date(q.get("made")), date(q.get("by"))
    st = q.get("status")
    if not made or not by:
        errs.append(f"{qid}: 'made' and 'by' must be YYYY-MM-DD")
    else:
        if made > today:
            errs.append(f"{qid}: made after today")
        if not HORIZON[0] <= (by - made).days <= HORIZON[1]:
            errs.append(f"{qid}: 'by' must fall {HORIZON[0]} to {HORIZON[1]} days after 'made'")
        if st == "open" and by < today:
            errs.append(f"{qid}: its date has passed; settle it (status yes, no or void)")
    if st in SETTLED:
        if not date(q.get("resolved")) or not refs(q.get("outcome", "")):
            errs.append(f"{qid}: a settled question needs 'resolved' and a sourced 'outcome'")
    elif st != "open":
        errs.append(f"{qid}: status must be open, yes, no or void")
    hist = q.get("history")
    if not isinstance(hist, list) or not hist:
        errs.append(f"{qid}: needs 'history', starting with the odds it was made at")
        return
    if len(hist) > MAX_HISTORY:
        errs.append(f"{qid}: at most {MAX_HISTORY} history entries")
    if made and date(hist[0].get("date")) != made:
        errs.append(f"{qid}: the first history entry's date must equal 'made'")
    ds = [date(h.get("date")) for h in hist]
    if None in ds or ds != sorted(ds) or len(set(ds)) != len(ds):
        errs.append(f"{qid}: history dates must be YYYY-MM-DD, oldest first, one entry a date")
    elif st == "open" and any((b - a).days < 6 for a, b in zip(ds, ds[1:])):
        warns.append(f"{qid}: odds change once a week, on Sundays; two history entries are under 6 days apart")
    if p is not None and hist[-1].get("p") != p:
        errs.append(f"{qid}: p must equal the newest history entry's p")
    if not all(isinstance(h.get("p"), (int, float)) and str(h.get("note", "")).strip() for h in hist):
        errs.append(f"{qid}: every history entry needs p and a note saying why the odds are what they are")
    for h in hist:
        check_text(f"{qid} history {h.get('date')}", h.get("note", ""), errs, warns, dense_ok=True)


def check_odds(o: dict, key: str, today: dt.date):
    errs, warns = [], []
    if not isinstance(o, dict):
        return ["needs an 'odds' object"], []
    if not date(o.get("revised")):
        errs.append("odds: 'revised' must be YYYY-MM-DD")
    qs = o.get("questions")
    if not isinstance(qs, list):
        return errs + ["odds: needs 'questions'"], warns
    ids = [q.get("id") for q in qs]
    if len(set(ids)) != len(ids):
        errs.append("odds: question ids must be unique")
    opened = [q for q in qs if q.get("status") == "open"]
    if not MIN_OPEN <= len(opened) <= MAX_OPEN:
        errs.append(f"odds: {len(opened)} open big questions; keep {MIN_OPEN} to {MAX_OPEN} open")
    for q in qs:
        check_question(q, key, today, errs, warns)
        subs = q.get("subs")
        if not isinstance(subs, list) or not SUBS[0] <= len(subs) <= SUBS[1]:
            errs.append(f"{q.get('id')}: needs {SUBS[0]} to {SUBS[1]} sub-questions in 'subs'")
            continue
        sids = [sq.get("id") for sq in subs]
        if len(set(sids)) != len(sids):
            errs.append(f"{q.get('id')}: sub-question ids must be unique")
        for sq in subs:
            check_question(sq, key, today, errs, warns, parent=q.get("id"))

    srcs = o.get("sources", [])
    nums = [x.get("n") for x in srcs]
    if nums != list(range(1, len(srcs) + 1)):
        errs.append("odds sources must be numbered 1, 2, 3 ... in order (try --fix-numbers)")
    for x in srcs:
        n = x.get("n")
        url = str(x.get("url", ""))
        if not url.startswith("https://"):
            errs.append(f"odds source {n}: needs an https url")
        elif BAD_HOST.search(url):
            errs.append(f"odds source {n}: {url.split('/')[2]} is not a citable source")
        if not x.get("publisher") or not x.get("title"):
            errs.append(f"odds source {n}: needs a publisher and a title")
        if x.get("kind") not in KINDS:
            errs.append(f"odds source {n}: kind must be one of {sorted(KINDS)}")
        if x.get("read") not in READS:
            errs.append(f"odds source {n}: read must be one of {sorted(READS)}")
        if x.get("date") and not date(x.get("date")):
            errs.append(f"odds source {n}: 'date' is the page's own date as YYYY-MM-DD; leave it out when the page shows none")
    used = {n for q in qs for _, _, t in cited(q) for n in refs(t)}
    for n in sorted(used - set(nums)):
        errs.append(f"odds cite [{n}] but there is no odds source {n}")
    for n in sorted(set(nums) - used):
        warns.append(f"odds source {n} is never cited")
    return errs, warns


def fix_numbers(o: dict) -> None:
    order = []
    for q in o.get("questions", []):
        for _, _, t in cited(q):
            for n in refs(t):
                if n not in order:
                    order.append(n)
    old = {x["n"]: x for x in o.get("sources", [])}
    new_of = {n: i for i, n in enumerate([n for n in order if n in old], 1)}

    def sub(text):
        def one(m):
            ns = sorted({new_of[int(n)] for n in re.findall(r"\d+", m.group(1)) if int(n) in new_of})
            return "[" + ", ".join(map(str, ns)) + "]" if ns else ""
        return REF.sub(one, text)

    for q in o.get("questions", []):
        for owner, k, t in list(cited(q)):
            owner[k] = sub(t)
    o["sources"] = [dict(old[n], n=new_of[n]) for n in order if n in new_of]


def main(argv):
    today = dt.date.today()
    if "--today" in argv:
        i = argv.index("--today")
        today = dt.date.fromisoformat(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    fix = "--fix-numbers" in argv
    worst = 0
    for a in [a for a in argv if not a.startswith("--")]:
        path = Path(a)
        raw = path.read_text()
        data = json.loads(raw)
        if "odds" in data or "story" in data:
            o = data.get("odds")
        elif "questions" in data:
            o = data
        else:
            continue  # not a section page (src/standing/feeds.json)
        key = data.get("key") or ""
        if fix and isinstance(o, dict):
            fix_numbers(o)
            m = re.match(r"[{\[]\n( +)", raw)
            path.write_text(json.dumps(data, indent=len(m.group(1)) if m else 2, ensure_ascii=False) + "\n")
        errs, warns = check_odds(o, key, today)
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
