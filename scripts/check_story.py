"""Check the running narrative of a Standing Story or a thread. Stdlib only.

Usage:
  python3 scripts/check_story.py FILE [FILE ...] [--today YYYY-MM-DD] [--fix-numbers]

FILE is a Standing Story (src/standing/<key>.json, the narrative is its "story" object) or a
thread's story file (src/digest/context/<key>.json, the narrative is the file itself).
The rules are EDITORIAL.md, "Narratives" and, for a Standing Story, "The desk's view": its lead is
the desk's call, and it carries a case against, signposts and two to four open dated forecasts. --fix-numbers renumbers sources in order of first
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
    "standing": {"lead": 60, "paras": (3, 5), "para_words": (40, 110), "total": 760},
    "question": {"lead": 75, "paras": (4, 6), "para_words": (40, 140), "total": 1000},
    "thread": {"lead": 50, "paras": (2, 4), "para_words": (30, 100), "total": 380},
}
MAX_REVISIONS = 12
MAX_OPEN = 4
CALL = re.compile(r"\b[Ww]e (think|expect|judge|doubt|believe|see|estimate|put|reckon|bet)\b|\b[Oo]ur (call|view|read|bet)\b")
CONFIDENCE = {"low", "moderate", "high"}
SETTLED = {"yes", "no", "void"}


def words(text: str) -> int:
    return len(REF.sub("", text).split())


def refs(text: str) -> list[int]:
    return [int(n) for m in REF.findall(text or "") for n in re.findall(r"\d+", m)]


FIGURE = re.compile(r"\$\d[\d,.]*(\s*(billion|million|trillion|[BMKT]\b))?|\d[\d,.]*\s*(%|percent\b|bps\b|basis points|billion|million|trillion)|\b\d{1,3}(,\d{3})+\b|\b\d+\.\d+\b")
DATE = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)[a-z]*\.? \d{1,2}\b")
SENT = re.compile(r"(?<=[.?!])\s+(?=[A-Z\"(*])")


def dense(text: str) -> list[str]:
    """Sentences that pack in too many figures. Rule (EDITORIAL.md, "Length and structure"):
    dense stats and money get short sentences, or bullets."""
    out = []
    for line in (text or "").split("\n"):
        line = DATE.sub("", REF.sub("", re.sub(r"^\s*-\s+|\*\*[^*]+\*\*\s*", "", line)))
        for sent in SENT.split(line):
            if len(FIGURE.findall(sent)) >= 3 and len(sent.split()) > 22:
                out.append(sent.strip()[:70])
    return out


def nodash(text: str) -> str:
    """Bullet markers at the start of a line are not dashes."""
    return re.sub(r"(^|\n)\s*- ", r"\1", text or "")


def story_of(path: Path, data: dict):
    if path.parent.name == "standing":
        st = data.get("story")
        return st, ("question" if isinstance(st, dict) and st.get("question") else "standing")
    return data, "thread"


def cited_texts(s: dict):
    """Every place a [n] may appear, as (label, text)."""
    yield "lead", s.get("lead", "")
    if s.get("assumes"):
        yield "assumption", s["assumes"]
    for i, p in enumerate(s.get("body", []), 1):
        yield f"body {i}", p
    for i, q in enumerate(s.get("open_questions", []), 1):
        yield f"open question {i}", q
    for i, c in enumerate(s.get("conflicts", []), 1):
        yield f"conflict {i}", c
    if s.get("outlook"):
        yield "where this goes", s["outlook"]
    if s.get("against"):
        yield "case against", s["against"]
    for i, q in enumerate(s.get("signposts", []), 1):
        yield f"signpost {i}", q
    for f in s.get("forecasts", []):
        yield f"forecast {f.get('id')} base", f.get("base", "")
        yield f"forecast {f.get('id')} why", f.get("why", "")
        if f.get("outcome"):
            yield f"forecast {f.get('id')} outcome", f["outcome"]


def check_view(s: dict, today: dt.date, errs: list[str], warns: list[str]) -> int:
    """The desk's call on a Standing Story. Returns the words it adds to the story's total."""
    lead = s.get("lead") or ""
    if lead and not CALL.search(lead):
        errs.append("lead must state the desk's call in its own voice ('We expect ...', 'We think ...')")
    qform = bool(s.get("question"))
    am = s.get("assumes")
    if qform and am is None:
        pass
    elif not isinstance(am, str) or not am.strip() or words(am) > 40:
        errs.append("needs 'assumes': the one assumption the call rests on, at most 40 words")
    if s.get("confidence") not in CONFIDENCE:
        errs.append(f"confidence must be one of {sorted(CONFIDENCE)}")
    ag = s.get("against")
    extra = 0
    if not isinstance(ag, str) or not ag.strip():
        errs.append("needs 'against': the strongest case against the call, and what the desk makes of it")
    else:
        w = words(ag)
        extra += w
        if not (40 if qform else 50) <= w <= (130 if qform else 120):
            errs.append(f"against is {w} words; {'40 to 130' if qform else '50 to 120'}")
        if not refs(ag):
            errs.append("against needs at least one [n]")
    sp = s.get("signposts")
    if qform and sp is None:
        sp = []
    elif not isinstance(sp, list) or not (0 if qform else 1) <= len(sp) <= 4:
        errs.append("signposts: 1 to 4 entries, each saying what would change the call")
        sp = sp if isinstance(sp, list) else []
    for i, q in enumerate(sp, 1):
        extra += words(q)
        if words(q) > 40:
            errs.append(f"signpost {i} is {words(q)} words; at most 40")
    if qform:
        q = s.get("question")
        if not isinstance(q, str) or not q.strip().endswith("?") or len(q.split()) > 14:
            errs.append("question: one big question, ending in '?', at most 14 words")
        ol = s.get("outlook")
        if not isinstance(ol, str) or not ol.strip():
            errs.append("needs 'outlook': where this goes, in the desk's voice")
        else:
            w = words(ol)
            extra += w
            if not 40 <= w <= 140:
                errs.append(f"outlook is {w} words; 40 to 140")
            if not CALL.search(ol):
                errs.append("outlook must say in the desk's voice where this goes ('We expect ...')")
        for i, p in enumerate(s.get("body", []) or [], 1):
            if not re.match(r"\*\*[^*]{2,70}\.\*\*\s", p):
                errs.append(f"body {i} must open with its thread in bold, e.g. '**The customers are arriving.** '")
            for line in p.split("\n"):
                if line.strip().startswith("- ") and not refs(line):
                    errs.append(f"body {i}: every bullet needs its [n]")
    fcs = s.get("forecasts")
    if not isinstance(fcs, list):
        errs.append("needs 'forecasts'")
        return extra
    ids = [f.get("id") for f in fcs]
    if len(set(ids)) != len(ids):
        errs.append("forecast ids must be unique")
    opened = [f for f in fcs if f.get("status", "open") == "open"]
    if not 2 <= len(opened) <= 4:
        errs.append(f"{len(opened)} open forecasts; keep 2 to 4 open")
    soon = 0
    for f in fcs:
        fid = f.get("id", "?")
        claim = str(f.get("claim", ""))
        if not claim or words(claim) > 35:
            errs.append(f"forecast {fid}: claim needs 1 to 35 words")
        if refs(claim) or URL.search(claim) or DASH.search(claim):
            errs.append(f"forecast {fid}: the claim carries no [n], URL or dash; put evidence in 'why'")
        res = str(f.get("resolves", ""))
        if refs(res):
            errs.append(f"forecast {fid}: 'resolves' carries no [n]; it names the settling source in words")
        if not res or words(res) > 35:
            errs.append(f"forecast {fid}: 'resolves' must say in at most 35 words what settles it")
        why = str(f.get("why", ""))
        if not refs(why) or words(why) > 60:
            errs.append(f"forecast {fid}: 'why' needs a [n] and at most 60 words")
        base = str(f.get("base", ""))
        if not base.strip() or words(base) > 45:
            errs.append(f"forecast {fid}: 'base' must give the comparison class and its rate (or say none was found) in at most 45 words")
        p = f.get("p")
        if not isinstance(p, (int, float)) or not 0.02 <= p <= 0.98 or abs(p * 100 - round(p * 100)) > 1e-9:
            errs.append(f"forecast {fid}: p must be a whole percent from 0.02 to 0.98")
            p = None
        try:
            made = dt.date.fromisoformat(f.get("made", ""))
            by = dt.date.fromisoformat(f.get("by", ""))
        except (TypeError, ValueError):
            errs.append(f"forecast {fid}: 'made' and 'by' must be YYYY-MM-DD")
            continue
        if made > today:
            errs.append(f"forecast {fid}: made after today")
        if by <= made or (by - made).days > 400:
            errs.append(f"forecast {fid}: 'by' must fall 1 to 400 days after 'made'")
        status = f.get("status", "open")
        if status == "open":
            if by < today:
                errs.append(f"forecast {fid}: its date has passed; settle it (status yes, no or void)")
            if (by - today).days <= 45:
                soon += 1
        elif status in SETTLED:
            if not f.get("resolved") or not refs(f.get("outcome", "")):
                errs.append(f"forecast {fid}: a settled forecast needs 'resolved' and a sourced 'outcome'")
        else:
            errs.append(f"forecast {fid}: status must be open, yes, no or void")
        hist = f.get("history")
        if not isinstance(hist, list) or not hist:
            errs.append(f"forecast {fid}: needs 'history', starting with the odds it was made at")
            continue
        if len(hist) > 12:
            errs.append(f"forecast {fid}: at most 12 history entries")
        if hist[0].get("date") != f.get("made"):
            errs.append(f"forecast {fid}: the first history entry's date must equal 'made'")
        hd = [h.get("date", "") for h in hist]
        if hd != sorted(hd):
            errs.append(f"forecast {fid}: history must be oldest first")
        if p is not None and hist[-1].get("p") != p:
            errs.append(f"forecast {fid}: p must equal the newest history entry's p")
        for h in hist:
            if not str(h.get("note", "")).strip():
                errs.append(f"forecast {fid}: every history entry needs a note saying why the odds are what they are")
    if opened and not soon:
        warns.append("no open forecast settles within 45 days; add a near one so the scorecard fills")
    return extra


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
    if lead and not refs(lead) and kind != "question":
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
    extra = 0
    if kind in ("standing", "question"):
        extra = check_view(s, today, errs, warns)
        oq = s.get("open_questions", []) or []
    else:
        oq = s.get("open_questions", [])
        if not isinstance(oq, list) or not 1 <= len(oq) <= MAX_OPEN:
            errs.append(f"open_questions: 1 to {MAX_OPEN} entries")
            oq = oq if isinstance(oq, list) else []
    total = words(lead) + sum(words(p) for p in body) + sum(words(q) for q in oq) + extra
    if total > lim["total"]:
        errs.append(f"story is {total} words; at most {lim['total']}")

    for label, text in cited_texts(s):
        for d in ([] if label.startswith("forecast") else dense(text)):
            warns.append(f"{label}: three or more figures in one long sentence; split it or use bullets: '{d}...'")
        if URL.search(text or ""):
            errs.append(f"{label}: no URLs in the text")
        if DASH.search(nodash(text)):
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
    for k in ("open_questions", "conflicts", "signposts"):
        if k in s:
            s[k] = [sub(t) for t in s[k]]
    for k in ("against", "assumes", "outlook"):
        if k in s:
            s[k] = sub(s[k])
    for f in s.get("forecasts", []):
        for k in ("base", "why", "outcome"):
            if k in f:
                f[k] = sub(f[k])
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
