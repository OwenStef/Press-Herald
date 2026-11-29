"""Check the running narrative of a Standing Story or a thread. Stdlib only.

Usage:
  python3 scripts/check_story.py FILE [FILE ...] [--today YYYY-MM-DD] [--fix-numbers]

FILE is a Standing Story (src/standing/<key>.json, the narrative is its "story" object) or a
thread's story file (src/digest/context/<key>.json, the narrative is the file itself).
The rules are EDITORIAL.md, "Narratives". --fix-numbers renumbers sources in order of first
citation, drops sources nothing cites, and rewrites every [n] to match. Exit code 1 on any ERROR.
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

REF = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
DASH = re.compile(r"\s[-–—]\s|—|–")
HYPE = re.compile(r"\b(massive|unprecedented|game-changing|seismic|staggering|stunning|skyrocket\w*|plummet\w*)\b", re.I)
URL = re.compile(r"https?://|www\.")
BAD_HOST = re.compile(r"wikipedia\.org|news\.google\.|ground\.news|newsbreak\.com|benzinga\.com|"
                      r"finance\.yahoo\.com|msn\.com|archive\.(org|ph|today|is)|webcache|utm_", re.I)
KINDS = {"primary", "reporting", "data", "analysis"}
READS = {"full", "snippet only", "search result only", "summary only"}

LIMITS = {  # lead words, body paragraphs (min, max), paragraph words (min, max), total words, revisions
    "standing": {"lead": 60, "paras": (3, 6), "para_words": (40, 110), "total": 650},
    "thread": {"lead": 50, "paras": (2, 4), "para_words": (30, 100), "total": 380},
}
MAX_REVISIONS = 12
MAX_OPEN = 4


def words(text: str) -> int:
    return len(REF.sub("", text).split())


def refs(text: str) -> list[int]:
    return [int(n) for m in REF.findall(text or "") for n in re.findall(r"\d+", m)]


def story_of(path: Path, data: dict):
    if path.parent.name == "standing":
        return data.get("story"), "standing"
    return data, "thread"


def cited_texts(s: dict):
    """Every place a [n] may appear, as (label, text)."""
    yield "lead", s.get("lead", "")
    for i, p in enumerate(s.get("body", []), 1):
        yield f"body {i}", p
    for i, q in enumerate(s.get("open_questions", []), 1):
        yield f"open question {i}", q
    for i, c in enumerate(s.get("conflicts", []), 1):
        yield f"conflict {i}", c


def check(path: Path, today: dt.date) -> tuple[list[str], list[str]]:
    errs, warns = [], []
    data = json.loads(path.read_text())
    s, kind = story_of(path, data)
    if s is None:
        return [f"{path}: no \"story\" object"], []
    lim = LIMITS[kind]

    lead = s.get("lead")
    body = s.get("body")
    if not isinstance(lead, str) or not lead.strip():
        errs.append("needs a lead")
        lead = ""
    if not isinstance(body, list) or not all(isinstance(p, str) and p.strip() for p in body):
        errs.append("body must be a list of paragraphs")
        body = []
    if lead and words(lead) > lim["lead"]:
        errs.append(f"lead is {words(lead)} words; at most {lim['lead']}")
    if lead and not refs(lead):
        errs.append("lead needs at least one [n]")
    lo, hi = lim["paras"]
    if not lo <= len(body) <= hi:
        errs.append(f"body has {len(body)} paragraphs; {lo} to {hi}")
    plo, phi = lim["para_words"]
    for i, p in enumerate(body, 1):
        w = words(p)
        if w > phi:
            errs.append(f"body {i} is {w} words; at most {phi}")
        elif w < plo:
            warns.append(f"body {i} is {w} words; usually at least {plo}")
        if not refs(p):
            errs.append(f"body {i} needs at least one [n]")
    oq = s.get("open_questions", [])
    if not isinstance(oq, list) or not 1 <= len(oq) <= MAX_OPEN:
        errs.append(f"open_questions: 1 to {MAX_OPEN} entries")
        oq = oq if isinstance(oq, list) else []
    total = words(lead) + sum(words(p) for p in body) + sum(words(q) for q in oq)
    if total > lim["total"]:
        errs.append(f"story is {total} words; at most {lim['total']}")

    for label, text in cited_texts(s):
        if URL.search(text or ""):
            errs.append(f"{label}: no URLs in the text")
        if DASH.search(text or ""):
            errs.append(f"{label}: no dashes as punctuation")
        if "!" in (text or ""):
            errs.append(f"{label}: no exclamation marks")
        if HYPE.search(text or ""):
            errs.append(f"{label}: avoid '{HYPE.search(text).group(0)}'")

    srcs = s.get("sources", [])
    nums = [x.get("n") for x in srcs]
    if nums != list(range(1, len(srcs) + 1)):
        errs.append("sources must be numbered 1, 2, 3 ... in order (try --fix-numbers)")
    for x in srcs:
        n = x.get("n")
        url = str(x.get("url", ""))
        if not url.startswith("https://"):
            errs.append(f"source {n}: needs an https url")
        elif BAD_HOST.search(url):
            errs.append(f"source {n}: {url.split('/')[2]} is not a citable source")
        if not x.get("publisher"):
            errs.append(f"source {n}: needs a publisher")
        if x.get("kind") not in KINDS:
            errs.append(f"source {n}: kind must be one of {sorted(KINDS)}")
        if x.get("read") not in READS:
            errs.append(f"source {n}: read must be one of {sorted(READS)}")
        if x.get("date"):
            try:
                if dt.date.fromisoformat(x["date"]) > today:
                    errs.append(f"source {n}: dated after today")
            except ValueError:
                errs.append(f"source {n}: date must be YYYY-MM-DD or null")

    used = set()
    for label, text in cited_texts(s):
        for n in refs(text):
            used.add(n)
            if n not in nums:
                errs.append(f"{label} cites [{n}] but there is no source {n}")
    for d in s.get("key_dates", []):
        used.add(d.get("src"))
        if d.get("src") not in nums:
            errs.append(f"key date {d.get('date')} cites a missing source")
    for n in nums:
        if n not in used:
            errs.append(f"source {n} is never cited (try --fix-numbers)")

    rev = s.get("revised")
    try:
        rev_d = dt.date.fromisoformat(rev)
        if rev_d > today:
            errs.append("revised is after today")
    except (TypeError, ValueError):
        errs.append("needs 'revised' as YYYY-MM-DD")
        rev_d = None
    revs = s.get("revisions")
    if not isinstance(revs, list) or not revs:
        errs.append("needs at least one entry in 'revisions'")
        revs = []
    if len(revs) > MAX_REVISIONS:
        errs.append(f"at most {MAX_REVISIONS} revisions; drop the oldest")
    dates = []
    for r in revs:
        try:
            dates.append(dt.date.fromisoformat(r.get("date", "")))
        except ValueError:
            errs.append("each revision needs a YYYY-MM-DD date")
        if not str(r.get("note", "")).strip():
            errs.append("each revision needs a note")
        elif len(r["note"].split()) > 30:
            warns.append(f"revision {r.get('date')}: keep the note to one short sentence")
    if dates and dates != sorted(dates, reverse=True):
        errs.append("revisions must be newest first")
    if dates and rev_d and dates[0] != rev_d:
        errs.append("the newest revision's date must equal 'revised'")
    return errs, warns


def fix_numbers(path: Path) -> None:
    raw = path.read_text()
    data = json.loads(raw)
    second = raw.split("\n", 2)[1] if raw.count("\n") > 1 else ""
    indent = (len(second) - len(second.lstrip(" "))) or 2  # keep the file's own indentation
    s, _ = story_of(path, data)
    if s is None:
        return
    order = []
    for _, text in cited_texts(s):
        for n in refs(text):
            if n not in order:
                order.append(n)
    for d in s.get("key_dates", []):
        if d.get("src") not in order:
            order.append(d.get("src"))
    old = {x["n"]: x for x in s.get("sources", [])}
    order = [n for n in order if n in old]
    new_of = {o: i for i, o in enumerate(order, 1)}

    def sub(text):
        return REF.sub(lambda m: "[" + ", ".join(str(new_of.get(int(n), n)) for n in re.findall(r"\d+", m.group(1))) + "]", text)

    s["lead"] = sub(s.get("lead", ""))
    s["body"] = [sub(p) for p in s.get("body", [])]
    for k in ("open_questions", "conflicts"):
        if k in s:
            s[k] = [sub(t) for t in s[k]]
    for d in s.get("key_dates", []):
        d["src"] = new_of.get(d.get("src"), d.get("src"))
    s["sources"] = [dict(old[o], n=new_of[o]) for o in order]
    for x in s["sources"]:  # keep "n" first
        x_items = [("n", x.pop("n"))] + list(x.items())
        x.clear()
        x.update(x_items)
    out = json.dumps(data, indent=indent, ensure_ascii=False) + "\n"
    if out != raw:
        path.write_text(out)


def main(argv: list[str]) -> int:
    today = dt.date.today()
    if "--today" in argv:
        today = dt.date.fromisoformat(argv[argv.index("--today") + 1])
    files = [Path(a) for i, a in enumerate(argv) if a.endswith(".json") and argv[i - 1] != "--today"]
    bad = 0
    for p in files:
        if p.name == "feeds.json":
            continue
        if "--fix-numbers" in argv:
            fix_numbers(p)
        errs, warns = check(p, today)
        for e in errs:
            print(f"ERROR {p}: {e}")
        for w in warns:
            print(f"WARN  {p}: {w}")
        print(f"{p}: {len(errs)} errors, {len(warns)} warnings")
        bad += bool(errs)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
