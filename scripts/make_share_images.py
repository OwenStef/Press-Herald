"""Draw the link-preview card and the site icons into src/assets/.

    python3 scripts/make_share_images.py FONT_DIR

FONT_DIR holds the site's own Google Fonts (SIL Open Font License), saved as:
  plate.woff        UnifrakturMaguntia
  news-italic.woff  Newsreader Italic 400
  archivo-600.woff  Archivo SemiBold
  archivo-700.woff  Archivo Bold
Run it again only when the card's wording or the site's colours change; the PNGs are committed.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "src" / "assets"

PAPER, PAPER_2 = "#f6f6f1", "#ecede5"
INK, INK_2, INK_3 = "#17191a", "#4d524b", "#6f746c"
RULE, ACCENT = "#d3d6cc", "#0a6a4a"

SECTIONS = ["AI Industry", "AI Safety", "Politics", "Geopolitics", "Jobs & AI", "San Francisco", "Markets"]
STRIP_LEFT = "The Daily Digest  ·  Long Reads  ·  Standing Stories"
STRIP_RIGHT = "Every morning"
TAGLINE = "A morning paper on AI, politics, markets and San Francisco"


def font(d: Path, name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(d / name), size)


def tracked_width(f, text: str, track: float) -> float:
    return sum(f.getlength(c) for c in text) + track * (len(text) - 1)


def draw_tracked(dr, x: float, y: float, text: str, f, fill, track: float) -> None:
    for c in text:
        dr.text((x, y), c, font=f, fill=fill)
        x += f.getlength(c) + track


def card(fd: Path) -> Image.Image:
    W, H, M = 1200, 630, 64
    S = 2  # draw at 2x, then downsample for clean edges
    im = Image.new("RGB", (W * S, H * S), PAPER)
    dr = ImageDraw.Draw(im)

    def hline(y, x0=M, x1=W - M, w=1, fill=INK):
        dr.rectangle([x0 * S, y * S, x1 * S - 1, y * S + w * S - 1], fill=fill)

    dr.rectangle([0, 0, W * S, 10 * S], fill=ACCENT)

    lab = font(fd, "archivo-600.woff", 19 * S)
    y = 56
    draw_tracked(dr, M * S, y * S, STRIP_LEFT.upper(), lab, INK_3, 2.2 * S)
    rw = tracked_width(lab, STRIP_RIGHT.upper(), 2.2 * S)
    draw_tracked(dr, (W - M) * S - rw, y * S, STRIP_RIGHT.upper(), lab, INK_3, 2.2 * S)
    hline(92, fill=INK)

    plate = font(fd, "plate.woff", 178 * S)
    text = "The Deep Dive"
    l, t, r, b = dr.textbbox((0, 0), text, font=plate)
    px = (W * S - (r - l)) / 2 - l
    py = 136 * S - t
    dr.text((px, py), text, font=plate, fill=INK)
    plate_bottom = (py + b) / S

    yr = round(plate_bottom + 34)
    hline(yr, w=2)
    hline(yr + 5, w=2)

    ital = font(fd, "news-italic.woff", 38 * S)
    tw = dr.textlength(TAGLINE, font=ital)
    dr.text(((W * S - tw) / 2, (yr + 34) * S), TAGLINE, font=ital, fill=INK_2)

    # Section row, as the site's nav: small caps between rules, thin separators.
    sec = font(fd, "archivo-700.woff", 18 * S)
    track = 1.6 * S
    words = [w.upper() for w in SECTIONS]
    widths = [tracked_width(sec, w, track) for w in words]
    gap = ((W - 2 * M) * S - sum(widths)) / (len(words) - 1)
    yb = H - 108
    hline(yb, fill=INK)
    hline(yb + 58, fill=RULE)
    x = M * S
    for i, (w, wd) in enumerate(zip(words, widths)):
        draw_tracked(dr, x, (yb + 19) * S, w, sec, INK, track)
        x += wd
        if i < len(words) - 1:
            sx = x + gap / 2
            dr.rectangle([sx - S / 2, (yb + 18) * S, sx + S / 2, (yb + 40) * S], fill=RULE)
            x += gap
    return im.resize((W, H), Image.LANCZOS)


def icon(fd: Path, size: int) -> Image.Image:
    S = 4
    n = size * S
    im = Image.new("RGB", (n, n), INK)
    dr = ImageDraw.Draw(im)
    f = font(fd, "plate.woff", round(n * 0.86))
    l, t, r, b = dr.textbbox((0, 0), "D", font=f)
    dr.text(((n - (r - l)) / 2 - l, (n - (b - t)) / 2 - t - n * 0.02), "D", font=f, fill=PAPER)
    if size >= 64:
        dr.rectangle([0, n - round(n * 0.07), n, n], fill=ACCENT)
    return im.resize((size, size), Image.LANCZOS)


def main() -> None:
    fd = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / ".fonts"
    card(fd).save(OUT / "share-card.png", optimize=True)
    icon(fd, 180).save(OUT / "apple-touch-icon.png", optimize=True)
    icon(fd, 32).save(OUT / "favicon-32.png", optimize=True)
    big = icon(fd, 256)
    big.save(OUT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    print("wrote share-card.png, apple-touch-icon.png, favicon-32.png, favicon.ico")


if __name__ == "__main__":
    main()
