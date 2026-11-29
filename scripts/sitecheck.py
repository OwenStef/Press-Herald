"""Shared rules for the site's checkers. No network, no model."""
import re
from urllib.parse import parse_qsl, urlsplit

TRACKING_HOSTS = ("google.com/url", "news.google.", "list-manage.com", "mailchi.mp", "sendgrid.net",
                  "beehiiv.com/redirect", "substack.com/redirect", "nl.nytimes.com", "web.archive.org",
                  "archive.ph", "archive.today", "webcache.", "mail.google.com")
TOKEN_PARAMS = {"rc", "token", "jwt", "auth", "access_token", "sig", "signature", "key", "login", "magic",
                "unlock", "gift", "sharetoken", "authuser"}
# Sites the standards treat as never citable: encyclopedias, aggregators, rewrite and relay sites.
WEAK_HOSTS = ("wikipedia.org", "fourweekmba.com", "journalarta", "newslantern", "bitsminds", "benzinga.com",
              "yahoo.com", "msn.com", "ground.news", "newsbreak.com")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
HYPE = re.compile(r"\b(massive|stunning|game[- ]chang\w*|unprecedented|bombshell|skyrocket\w*|"
                  r"jaw[- ]dropping|staggering|seismic|groundbreaking|revolutionary)\b", re.I)
PERSONAL = re.compile(r"\b(you|your|you're|yours|owen|job search|job-search|cold email|referral|(?:my|your) resume|"
                      r"reach out|coffee chat)\b", re.I)


def url_problems(u):
    """ERROR strings for one link."""
    out = []
    low = str(u or "").lower()
    if not low.startswith("https://"):
        out.append(f"link must be https: {u}")
    if any(h in low for h in TRACKING_HOSTS):
        out.append(f"tracking, redirect, archive or mailbox link: {u}")
    q = dict(parse_qsl(urlsplit(str(u)).query))
    if any(k.startswith(("utm_", "mc_")) for k in q) or any(k.lower() in TOKEN_PARAMS for k in q):
        out.append(f"tracking or token parameter in {u}")
    if "@" in low or "%40" in low:
        out.append(f"email address in link {u}")
    return out


# Price tables are market data, not copies of someone else's story.
DATA_PAGES = ("finance.yahoo.com/quote/",)


def weak(u):
    low = str(u).lower()
    return not any(d in low for d in DATA_PAGES) and any(h in low for h in WEAK_HOSTS)


def text_problems(t, where):
    """(errors, warnings) for one piece of published text."""
    errs, warns = [], []
    t = str(t)
    if EMAIL.search(t):
        errs.append(f"email address in {where}: {t[:70]}")
    for rx, msg in ((HYPE, "hype word"), (PERSONAL, "personal or second-person wording, rewrite neutrally")):
        for m in rx.finditer(t):
            line = t[max(0, m.start() - 40):m.end() + 30].replace("\n", " ")
            if '"' in line or "\u201c" in line:
                continue  # inside a quotation: the speaker's words, not ours
            warns.append(f"{msg} in {where}: ...{line}...")
    return errs, warns
