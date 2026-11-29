#!/usr/bin/env python3
"""Draw the archive's charts as theme-aware inline SVG figure snippets in src/charts/.

Each chart is written twice (a wide and a narrow drawing, swapped by CSS) so text stays
legible on a phone. Colors come from CSS variables in style.css (--s1, --s2, --s3, --ink-3),
so the charts follow light and dark mode. Every figure carries its source line and a
"Show the data" table. Run: python3 charts.py
"""
from __future__ import annotations

import html
from pathlib import Path

OUT = Path(__file__).resolve().parent / "src" / "charts"
OUT.mkdir(parents=True, exist_ok=True)
esc = lambda s: html.escape(str(s), quote=True)

SIZES = {"wide": (680, 330, 46, 92, 18, 34), "narrow": (380, 300, 40, 64, 16, 32)}


def fmt_num(v: float, unit: str) -> str:
    s = f"{v:.1f}".rstrip("0").rstrip(".") if v != int(v) else f"{int(v)}"
    return f"{s}{unit}"


def svg_chart(kind: str, cfg: dict) -> str:
    W, H, L, R, T, B = SIZES[kind]
    x0, x1 = cfg["x"]
    y0, y1 = cfg["y"]
    sx = lambda x: L + (x - x0) / (x1 - x0) * (W - L - R)
    sy = lambda y: T + (1 - (y - y0) / (y1 - y0)) * (H - T - B)
    unit = cfg.get("unit", "")
    parts = [f'<svg class="v-{kind}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(cfg["aria"])}">']
    # grid and y labels
    parts.append('<g class="viz-grid">')
    for yt in cfg["yticks"]:
        parts.append(f'<line x1="{L}" x2="{W - R + 8}" y1="{sy(yt):.1f}" y2="{sy(yt):.1f}"/>')
    parts.append("</g><g class=\"viz-axis\">")
    for yt in cfg["yticks"]:
        parts.append(f'<text x="{L - 8}" y="{sy(yt) + 4:.1f}" text-anchor="end">{esc(cfg.get("ylab", lambda v: fmt_num(v, unit))(yt))}</text>')
    parts.append(f'<line class="base" x1="{L}" x2="{W - R + 8}" y1="{sy(y0):.1f}" y2="{sy(y0):.1f}"/>')
    xticks = cfg["xticks"] if kind == "wide" else cfg.get("xticks_narrow", cfg["xticks"])
    for xt in xticks:
        parts.append(f'<text x="{sx(xt):.1f}" y="{H - B + 20}" text-anchor="middle">{xt}</text>')
    parts.append("</g>")
    # bands (e.g. ranges)
    for band in cfg.get("bands", []):
        bx0, bx1, by0, by1 = band
        parts.append(f'<rect class="viz-band" x="{sx(bx0):.1f}" y="{sy(by1):.1f}" width="{sx(bx1) - sx(bx0):.1f}" height="{sy(by0) - sy(by1):.1f}" rx="2"/>')
    # notes behind marks
    for note in cfg.get("notes", []):
        if kind == "narrow" and note.get("wide_only"):
            continue
        nx, ny, text = note["x"], note["y"], note["text"]
        tx, ty = sx(nx) + note.get("dx", 0), sy(ny) + note.get("dy", -18)
        anchor = note.get("anchor", "middle")
        parts.append(f'<line class="viz-note-line" x1="{sx(nx):.1f}" y1="{sy(ny):.1f}" x2="{sx(nx) + note.get("dx", 0) * 0.6:.1f}" y2="{ty + 4:.1f}"/>')
        for i, line in enumerate(text.split("\n")):
            parts.append(f'<text class="viz-note" x="{tx:.1f}" y="{ty - 12 * (len(text.split(chr(10))) - 1 - i):.1f}" text-anchor="{anchor}">{esc(line)}</text>')
    # series
    for s in cfg["series"]:
        pts = s["points"]
        cls = s["cls"]
        if s.get("line", True) and len(pts) > 1:
            segs, cur = [], [pts[0]]
            for p in pts[1:]:
                if any(cur[-1][0] < g < p[0] for g in s.get("breaks", [])):
                    segs.append(cur)
                    cur = [p]
                else:
                    cur.append(p)
            segs.append(cur)
            for seg in segs:
                if len(seg) < 2:
                    continue
                if s.get("step"):
                    d = f"M{sx(seg[0][0]):.1f},{sy(seg[0][1]):.1f}"
                    for (xa, ya), (xb, yb) in zip([(p[0], p[1]) for p in seg], [(p[0], p[1]) for p in seg[1:]]):
                        d += f" H{sx(xb):.1f} V{sy(yb):.1f}"
                    d += f" H{sx(s.get('step_end', seg[-1][0])):.1f}"
                else:
                    d = "M" + " L".join(f"{sx(p[0]):.1f},{sy(p[1]):.1f}" for p in seg)
                parts.append(f'<path class="viz-line {cls}" d="{d}"/>')
            for a, b in zip(pts, pts[1:]):
                if any(a[0] < g < b[0] for g in s.get("breaks", [])):
                    parts.append(f'<path class="viz-note-line" d="M{sx(a[0]):.1f},{sy(a[1]):.1f} L{sx(b[0]):.1f},{sy(b[1]):.1f}"/>')
        show_dots = s.get("dots", "all")
        for i, p in enumerate(pts):
            tip = f'{p[2] if len(p) > 2 and p[2] else p[0]}: {cfg.get("tipfmt", lambda v: fmt_num(v, unit))(p[1])} ({s["label"]})'
            visible = show_dots == "all" or (show_dots == "last" and i == len(pts) - 1)
            r = 4.5 if visible else 3
            parts.append(f'<circle class="viz-hit" cx="{sx(p[0]):.1f}" cy="{sy(p[1]):.1f}" r="11" data-tip="{esc(tip)}" tabindex="0"/>')
            parts.append(f'<circle class="viz-dot {cls}" cx="{sx(p[0]):.1f}" cy="{sy(p[1]):.1f}" r="{r if visible else 0}"/>')
        lab = s.get("direct")
        if lab:
            lx, ly = lab.get("at", pts[-1][:2])
            text = lab["text"] if kind == "wide" else lab.get("narrow", lab["text"])
            lines = text.split("\n")
            ox, oy = lab.get("dx", 8), lab.get("dy", 4)
            if kind == "narrow":
                ox, oy = lab.get("ndx", ox), lab.get("ndy", oy)
            for i, line in enumerate(lines):
                parts.append(f'<text class="viz-direct" x="{sx(lx) + ox:.1f}" y="{sy(ly) + oy + 13 * i:.1f}" text-anchor="{lab.get("anchor", "start")}">{esc(line)}</text>')
    parts.append("</svg>")
    return "".join(parts)


def table_html(cfg: dict) -> str:
    unit = cfg.get("unit", "")
    rows = []
    for s in cfg["series"]:
        for p in s["points"]:
            label = p[2] if len(p) > 2 and p[2] else p[0]
            note = p[3] if len(p) > 3 else ""
            rows.append(f"<tr><td>{esc(s['label'])}</td><td>{esc(label)}</td>"
                        f"<td>{esc(cfg.get('tipfmt', lambda v: fmt_num(v, unit))(p[1]))}</td><td>{esc(note)}</td></tr>")
    return ("<details><summary>Show the data</summary><div class=\"table-wrap\"><table><thead><tr><th>Series</th><th>Date</th>"
            "<th>Value</th><th>Note</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div></details>")


def legend_html(cfg: dict) -> str:
    keys = {"s1": "k1", "s2": "k2", "s3": "k3", "gray": "kg"}
    items = [f'<span class="{keys[s["cls"]]}">{esc(s["label"])}</span>' for s in cfg["series"] if s.get("legend", True)]
    return f'<div class="legend">{"".join(items)}</div>' if len(items) >= 2 else ""


def figure(name: str, title: str, sub: str, panels: list[dict], caption: str) -> None:
    body = []
    for cfg in panels:
        if cfg.get("panel_title"):
            body.append(f'<p class="chart-panel">{esc(cfg["panel_title"])}</p>')
        body.append(legend_html(cfg))
        body.append(f'<div class="chart-box">{svg_chart("wide", cfg)}{svg_chart("narrow", cfg)}</div>')
    tables = "".join(table_html(c) for c in panels)
    snippet = (f'<figure class="chart" id="fig-{name}"><p class="chart-title">{esc(title)}</p>'
               f'<p class="chart-sub">{esc(sub)}</p>{"".join(body)}'
               f'<figcaption>{caption}</figcaption>{tables}</figure>\n')
    (OUT / f"{name}.html").write_text(snippet)


def stat_figure(name: str, title: str, sub: str, stats: list[tuple[str, str, str]], caption: str) -> None:
    tiles = "".join(f'<div class="stat"><span class="stat-num">{esc(n)}</span><span class="stat-what">{esc(w)}</span>'
                    f'<span class="stat-detail">{esc(d)}</span></div>' for n, w, d in stats)
    (OUT / f"{name}.html").write_text(
        f'<figure class="chart stat-figure" id="fig-{name}"><p class="chart-title">{esc(title)}</p>'
        f'<p class="chart-sub">{esc(sub)}</p><div class="stat-row">{tiles}</div><figcaption>{caption}</figcaption></figure>\n')


pct = lambda v: f"{v:g}%"

# 1. Top 1% share of household wealth, 1774 to 2026 ------------------------------------
figure(
    "top1-wealth-share",
    "The richest 1% held a third of the wealth in 2026, down from about half in 1929",
    "Top 1% share of household wealth, by estimate method",
    [{
        "aria": "Line chart of the top 1 percent share of US household wealth from 1774 to 2026, by method",
        "x": (1770, 2030), "y": (0, 55), "unit": "%",
        "yticks": [0, 10, 20, 30, 40, 50], "xticks": [1774, 1820, 1860, 1900, 1940, 1980, 2026],
        "xticks_narrow": [1774, 1860, 1940, 2026],
        "series": [
            {"label": "Probate and census records", "cls": "gray", "line": False,
             "points": [(1774, 12.6, "1774", "Jones, free wealth-holders"), (1860, 29, "1860", "Soltow; enslaved people counted as assets")],
             "direct": {"at": (1774, 12.6), "text": "Probate records", "narrow": "Probate", "dx": 0, "dy": -12, "anchor": "start", "ndx": 0}},
            {"label": "Estate-tax method (Kopczuk-Saez)", "cls": "s3",
             "points": [(1922, 40, "1916-1929", "close to 40%, approx"), (1949, 22.5, "1949"), (1965, 25, "mid-1960s", "approx"),
                        (1976, 19.5, "1976", "under 20%, approx"), (1995, 21.5, "1990s", "21-22%, approx")],
             "dots": "all"},
            {"label": "Capitalized income (Saez-Zucman)", "cls": "s2",
             "points": [(1929, 50.6, "1929"), (1978, 23, "1978", "approx"), (2012, 41.8, "2012")]},
            {"label": "Fed survey accounts (DFA)", "cls": "s1", "dots": "last",
             "points": [(1989, 22.8, "1989"), (1992, 23.0), (1995, 27.3), (2000, 27.3), (2003, 25.5), (2007, 29.0, "2007"),
                        (2010, 28.4), (2013, 29.4), (2016, 30.7), (2019, 30.1), (2022, 29.3), (2024, 30.7),
                        (2025, 31.5), (2026.4, 32.5, "Q2 2026", "series high")],
             "direct": {"text": "32.5%\nQ2 2026", "dx": 8, "dy": 4}},
        ],
        "notes": [
            {"x": 1929, "y": 50.6, "text": "1929 peak", "dx": -40, "dy": -2, "anchor": "end"},
            {"x": 1978, "y": 23, "text": "Late-1970s low", "dx": 0, "dy": 26, "anchor": "middle", "wide_only": True},
        ],
    }],
    "Methods disagree on levels, so read each line on its own. Pre-1913 points count enslaved people as property and are not comparable with the tax-based series. "
    "Sources: Alice Hanson Jones and Lee Soltow via Lindert and Williamson; Kopczuk and Saez (2004); Saez and Zucman (2016); Federal Reserve Distributional Financial Accounts via FRED (Q3 values, latest Q2 2026).",
)

# 2. White-to-Black wealth per person ------------------------------------------------
figure(
    "racial-wealth-ratio",
    "The racial wealth gap closed fast after emancipation, then nearly stopped closing",
    "White wealth per person for every $1 of Black wealth per person",
    [{
        "aria": "Line chart of the white to Black per capita wealth ratio from 1860 to 2020",
        "x": (1855, 2025), "y": (0, 60), "unit": "", "ylab": lambda v: f"{v:g}x", "tipfmt": lambda v: f"{v:g} to 1",
        "yticks": [0, 10, 20, 30, 40, 50, 60], "xticks": [1860, 1900, 1940, 1980, 2020], "xticks_narrow": [1860, 1920, 1980, 2020],
        "series": [{"label": "White-to-Black ratio", "cls": "s1",
                    "points": [(1860, 56, "1860"), (1870, 23, "1870"), (1920, 10, "1920"), (1950, 7, "1950", "about 7 to 1"),
                               (2019, 6.6, "2019"), (2020, 6, "2020", "about 6 to 1")],
                    "direct": {"text": "About 6 to 1\nin 2020", "dx": -6, "dy": -26, "anchor": "end", "ndx": -4, "ndy": -30}}],
        "notes": [{"x": 1860, "y": 56, "text": "56 to 1 in 1860", "dx": 18, "dy": 4, "anchor": "start"},
                  {"x": 1870, "y": 23, "text": "23 to 1 in 1870", "dx": 18, "dy": 4, "anchor": "start"}],
    }],
    "Ratio of mean wealth per person, not medians; 1980 is not shown because it was not retrieved. Source: Derenoncourt, Kim, Kuhn and Schularick, \"Wealth of Two Nations\" (NBER WP 30101; QJE 2024).",
)

# 3. Largest fortune as share of GDP --------------------------------------------------
stat_figure(
    "richest-share-gdp",
    "The biggest fortune is as large against the economy as Rockefeller's was",
    "Largest American fortune as a share of GDP",
    [("2.3%", "John D. Rockefeller, 1913", "About $900 million, roughly 1/44 of US GDP"),
     ("2.7%", "Elon Musk, March 2026", "$839 billion on the Forbes list against $31.5 trillion GDP")],
    "Wealth is a stock and GDP a yearly flow, so treat this as an order-of-magnitude comparison; Musk's fortune is mostly listed and private-company stock marked at recent prices. "
    "Sources: American Heritage study via CNN Money (1998); Forbes 2026 billionaires list; BEA GDP via FRED (Q4 2025, annualized).",
)

# 4. Top tax rate and top income share -----------------------------------------------
TAX = [(1913, 7), (1916, 15), (1918, 77), (1920, 73), (1925, 25), (1932, 63), (1936, 79), (1944, 94), (1952, 92), (1964, 77),
       (1965, 70), (1981, 69.125), (1982, 50), (1987, 38.5), (1988, 28), (1991, 31), (1993, 39.6), (2001, 39.1), (2003, 35), (2013, 39.6),
       (2018, 37)]
figure(
    "tax-and-top-income",
    "Top tax rates and top incomes moved in opposite directions for a century",
    "Two panels on the same timeline, 1913 to 2026",
    [{
        "panel_title": "Top federal income tax rate",
        "aria": "Step chart of the top federal marginal income tax rate from 1913 to 2026",
        "x": (1910, 2030), "y": (0, 100), "unit": "%",
        "yticks": [0, 25, 50, 75, 100], "xticks": [1913, 1930, 1950, 1970, 1990, 2010, 2026],
        "xticks_narrow": [1913, 1950, 1990, 2026],
        "series": [{"label": "Top marginal rate", "cls": "s1", "dots": "all",
                    "points": [(x, y, str(x)) for x, y in TAX] + [(2026, 37, "2026")],
                    "direct": {"at": (2026, 37), "text": "37%", "dx": 8, "dy": 4}}],
        "notes": [{"x": 1944, "y": 94, "text": "94% in 1944", "dx": 26, "dy": 4, "anchor": "start"},
                  {"x": 1988, "y": 28, "text": "28% in 1988", "dx": 0, "dy": -26, "anchor": "middle"}],
    }, {
        "panel_title": "Top 1% share of pre-tax income",
        "aria": "Line chart of the top 1 percent share of national income at selected years from 1913 to 2024",
        "x": (1910, 2030), "y": (0, 30), "unit": "%",
        "yticks": [0, 10, 20, 30], "xticks": [1913, 1930, 1950, 1970, 1990, 2010, 2026],
        "xticks_narrow": [1913, 1950, 1990, 2026],
        "series": [{"label": "Top 1% income share", "cls": "s2",
                    "points": [(1913, 18, "before WWI", "about 18%"), (1928, 24, "late 1920s", "about 24%, peak"),
                               (1965, 8.5, "1960s", "8-9%"), (1975, 8.5, "1970s", "8-9%"), (2000, 17, "2000", "almost 17%"),
                               (2007, 23.5, "2007"), (2024, 22.4, "2024")],
                    "direct": {"text": "22.4%\nin 2024", "dx": 8, "dy": 0}}],
    }],
    "Dots are the years with a sourced rate; lines join them and skip the changes in between. Statutory top rates on ordinary income; the brackets they applied to were far higher in the 1940s and 1950s, and few people paid them. Income shares are approximate points from Piketty and Saez's published updates; some of them count realized capital gains, which is why the late-1920s peak here (about 24%) sits above the 19.6% excluding gains quoted in the text. "
    "Sources: Tax Policy Center and FRED (IITTRHB); Tax Foundation (2026 brackets); Piketty and Saez (2003); Saez (2024 update).",
)

# 5. CEO-to-worker pay ratio ----------------------------------------------------------
figure(
    "ceo-pay-ratio",
    "CEO pay went from about 20 times a typical worker's to hundreds of times",
    "CEO-to-typical-worker compensation ratio, realized pay, top 350 US firms",
    [{
        "aria": "Line chart of the CEO to worker pay ratio from 1965 to 2024",
        "x": (1962, 2028), "y": (0, 450), "unit": "", "ylab": lambda v: f"{v:g}x", "tipfmt": lambda v: f"{v:g} to 1",
        "yticks": [0, 100, 200, 300, 400], "xticks": [1965, 1978, 1989, 2000, 2010, 2024], "xticks_narrow": [1965, 1989, 2024],
        "series": [{"label": "CEO-to-worker ratio", "cls": "s1", "breaks": [2010],
                    "points": [(1965, 21, "1965"), (1978, 31, "1978"), (1989, 60, "1989"), (1995, 117, "1995"), (2000, 381, "2000"),
                               (2020, 351, "2020"), (2021, 399, "2021"), (2024, 281, "2024")],
                    "direct": {"text": "281 to 1\nin 2024", "dx": -4, "dy": 26, "anchor": "end", "ndy": 28}}],
        "notes": [{"x": 1965, "y": 21, "text": "21 to 1 in 1965", "dx": 10, "dy": -30, "anchor": "start"},
                  {"x": 2000, "y": 381, "text": "381 to 1 in 2000", "dx": -10, "dy": -12, "anchor": "end"}],
    }],
    "The dotted segment marks years not shown (2001 to 2019). Ratios come from different editions of EPI's series, which it revises. "
    "Sources: Economic Policy Institute CEO pay reports (2019 edition for 1965 to 2000; 2021 and 2024 reports).",
)

# 6. DFA top 1% vs bottom 50% ---------------------------------------------------------
DFA = [(1989, 22.8, 3.5), (1990, 22.4, 3.5), (1991, 23.1, 3.7), (1992, 23.0, 4.1), (1993, 24.5, 3.8), (1994, 25.6, 3.5), (1995, 27.3, 3.7),
       (1996, 27.1, 3.5), (1997, 27.3, 3.4), (1998, 27.1, 3.5), (1999, 27.3, 3.2), (2000, 27.3, 3.2), (2001, 25.5, 3.1), (2002, 24.7, 3.0),
       (2003, 25.5, 2.7), (2004, 26.8, 2.5), (2005, 27.2, 2.5), (2006, 27.8, 2.4), (2007, 29.0, 2.0), (2008, 28.4, 1.2), (2009, 27.9, 0.7),
       (2010, 28.4, 0.5), (2011, 28.8, 0.5), (2012, 29.7, 0.6), (2013, 29.4, 0.9), (2014, 30.2, 1.1), (2015, 30.3, 1.1), (2016, 30.7, 1.3),
       (2017, 30.5, 1.4), (2018, 30.5, 1.6), (2019, 30.1, 1.7), (2020, 29.8, 2.1), (2021, 30.7, 2.4), (2022, 29.3, 2.7), (2023, 29.8, 2.6),
       (2024, 30.7, 2.4), (2025, 31.5, 2.4)]
figure(
    "dfa-shares",
    "The top 1% own about 14 times as much as the entire bottom half",
    "Share of US household net worth, Federal Reserve Distributional Financial Accounts",
    [{
        "aria": "Line chart of the top 1 percent and bottom 50 percent shares of household net worth from 1989 to 2026",
        "x": (1988, 2027.5), "y": (0, 35), "unit": "%",
        "yticks": [0, 5, 10, 15, 20, 25, 30, 35], "xticks": [1989, 1995, 2000, 2005, 2010, 2015, 2020, 2026],
        "xticks_narrow": [1989, 2000, 2010, 2026],
        "series": [
            {"label": "Top 1%", "cls": "s1", "dots": "last",
             "points": [(x, a, f"Q3 {x}") for x, a, _ in DFA] + [(2026.4, 32.5, "Q2 2026")],
             "direct": {"text": "Top 1%\n32.5%", "dx": 8, "dy": 0}},
            {"label": "Bottom 50%", "cls": "s2", "dots": "last",
             "points": [(x, b, f"Q3 {x}") for x, _, b in DFA],
             "direct": {"text": "Bottom 50%\n2.4%", "dx": 8, "dy": -4}},
        ],
        "notes": [{"x": 2010, "y": 0.5, "text": "0.5% in 2010", "dx": 0, "dy": -22, "anchor": "middle"}],
    }],
    "Third-quarter values, except the latest top 1% point (Q2 2026, the series high). The bottom half held about 2.3% in Q2 2026. "
    "Source: Federal Reserve Board, Distributional Financial Accounts, via FRED (WFRBST01134, WFRBSB50215).",
)

# 7. Labor share -----------------------------------------------------------------------
figure(
    "labor-share",
    "Workers' share of business output is at its lowest since records began",
    "Labor share of output, nonfarm business sector, index (2017 = 100)",
    [{
        "aria": "Line chart of the labor share index from 1950 to 2026",
        "x": (1947, 2030), "y": (85, 120), "unit": "", "ylab": lambda v: f"{v:g}", "tipfmt": lambda v: f"{v:g}",
        "yticks": [85, 90, 95, 100, 105, 110, 115, 120], "xticks": [1950, 1970, 1990, 2010, 2026], "xticks_narrow": [1950, 1990, 2026],
        "series": [{"label": "Labor share index", "cls": "s1", "dots": "all",
                    "points": [(1950, 111.0, "Q4 1950"), (1960, 117.1, "Q4 1960"), (1970, 113.7, "Q4 1970"), (1980, 112.2, "Q4 1980"),
                               (1990, 111.6, "Q4 1990"), (2000, 111.2, "Q4 2000"), (2010, 99.1, "Q4 2010"), (2020, 102.8, "Q4 2020"),
                               (2024, 96.4, "Q4 2024"), (2026.5, 93.7, "Q3 2026")],
                    "direct": {"text": "93.7", "dx": 8, "dy": 4}}],
        "notes": [{"x": 2000, "y": 111.2, "text": "Flat for 50 years", "dx": -40, "dy": -16, "anchor": "middle", "wide_only": True},
                  {"x": 2010, "y": 99.1, "text": "Falls after 2000", "dx": 6, "dy": 30, "anchor": "start"}],
    }],
    "Fourth-quarter values each decade, plus the latest quarter. In percentage terms BLS puts the share at 52.8% in Q2 2026, the lowest since its series began in 1947. "
    "Sources: BLS via FRED (PRS85006173); BLS, The Economics Daily (2026).",
)

print("charts written:", ", ".join(sorted(p.stem for p in OUT.glob("*.html"))))
