"""Check a deep dive before it is published.

Usage: python3 scripts/check_dive.py src/dives/<slug>.md [--longread] [--report <check.json>]
Exit 1 on any ERROR. --longread applies the weekly long-read shape in ops/longread-brief.md.
--report is the independent fact-check's JSON; any "unresolved" entry is an ERROR.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sitecheck import text_problems, url_problems, weak  # noqa: E402

HYPE_OK = re.compile(r"^\s*(\d+\.|-|\|)")


def check(text, longread=False, report=None):
    errs, warns = [], []
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        return ["no front matter"], []
    front, body = m.groups()
    for k in ("title", "dek", "date", "section"):
        if not re.search(rf"^{k}:\s*\S", front, re.M):
            errs.append(f"front matter needs {k}")
    if "## Sources" not in body:
        return errs + ["no ## Sources section"], warns
    main, sources = body.split("## Sources", 1)
    entries = re.findall(r"^(\d+)\.\s+(.*)$", sources, re.M)
    nums = {int(n) for n, _ in entries}
    if [int(n) for n, _ in entries] != list(range(1, len(entries) + 1)):
        errs.append("sources must be numbered 1..N in order")
    for n, line in entries:
        urls = re.findall(r"<(https?://[^>]+)>", line) or [u.rstrip(".,;)") for u in re.findall(r"https?://\S+", line)]
        if not urls:
            errs.append(f"source {n} has no https link")
        for u in urls:
            errs += [f"source {n}: {p}" for p in url_problems(u)]
            if weak(u):
                errs.append(f"source {n}: not a citable source (aggregator, relay or encyclopedia): {u}")
    cited = set()
    for grp in re.findall(r"\[([\d,\s]+)\]", main):
        cited |= {int(x) for x in re.findall(r"\d+", grp)}
    for n in sorted(cited - nums):
        errs.append(f"cites [{n}] but there is no source {n}")
    for n in sorted(nums - cited):
        warns.append(f"source {n} is never cited")
    paras = [p.strip() for p in re.split(r"\n\s*\n", main) if p.strip()]
    for p in paras:
        if p.startswith("#") or p.startswith("|") or p.startswith("<"):
            continue
        if len(p.split()) > 25 and not re.search(r"\[\d", p):
            warns.append(f"paragraph with no citation: {p[:70]}")
    for where, t in [("title", front), ("body", main)]:
        e, w = text_problems(t, where)
        errs += e
        warns += w
    words = len(re.sub(r"\[[\d,\s]+\]", "", main).split())
    if longread:
        if not 1500 <= words <= 2500:
            warns.append(f"body is {words} words; a long read is 1,500 to 2,500")
        if "## Gaps" not in main:
            errs.append("long read needs a ## Gaps section")
        if "## What happens next" not in main and "## What to watch" not in main:
            errs.append("long read needs a ## What happens next section")
        if len(re.findall(r"^## ", main, re.M)) < 5:
            warns.append("a long read has 3 to 6 titled sections before What happens next")
        for sent in re.split(r"(?<=[.?!])\s+", re.sub(r"^\s*[-|].*$", "", main, flags=re.M)):
            figs = re.findall(r"\$[\d.,]+|\d[\d.,]*\s?(?:%|percent|billion|million|trillion)", sent)
            if len(figs) >= 3 and len(sent.split()) > 22:
                warns.append(f"dense figures; use short sentences or bullets: {sent.strip()[:70]}")
        n_primary = sum(1 for _, line in entries if "(primary)" in line)
        if len(entries) < 12:
            warns.append(f"{len(entries)} sources; a long read aims for 12 or more")
        if n_primary < 4:
            warns.append(f"{n_primary} primary sources; a long read aims for 4 or more")
    if report is not None:
        if report.get("unresolved"):
            errs += [f"fact-check left unresolved: {u}" for u in report["unresolved"]]
        if not report.get("checked"):
            errs.append("fact-check report shows no claims checked")
    return errs, warns


def main(argv):
    longread = "--longread" in argv
    report = None
    if "--report" in argv:
        i = argv.index("--report")
        report = json.loads(Path(argv[i + 1]).read_text())
        argv = argv[:i] + argv[i + 2:]
    paths = [a for a in argv if not a.startswith("--")]
    worst = 0
    for path in paths:
        errs, warns = check(Path(path).read_text(), longread, report)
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
