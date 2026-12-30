#!/usr/bin/env python3
"""Render assets/og-cover.png (1200x630) for the 2027 Freelance Tax Tool.

Uses the OFL fonts already vendored in the sibling Payhip kit (Inter + Liberation Serif).
Run: python3 build/make_og_cover.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = ROOT.parent / "payhip-2027-freelancer-kit" / "fonts"
OUT = ROOT / "assets" / "og-cover.png"

FOREST = (22, 66, 60)
FOREST_BAND = (27, 79, 72)
FOREST_DEEP = (15, 49, 44)
PAPER = (248, 245, 238)
TERRA = (196, 92, 62)
TERRA_SOFT = (227, 155, 123)
LINE = (221, 212, 195)

W, H = 1200, 630
img = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(img)


def serif(size, bold=False, italic=False):
    name = "LiberationSerif-" + ("BoldItalic" if bold and italic else "Bold" if bold else "Italic" if italic else "Regular") + ".ttf"
    return ImageFont.truetype(str(FONT_DIR / name), size)


def sans(size, weight="Regular"):
    return ImageFont.truetype(str(FONT_DIR / f"Inter-{weight}.ttf"), size)


def spaced(draw, xy, text, font, fill, tracking=3):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking
    return x


def fit_font(text, maker, size, max_w):
    """Shrink the font size until the line fits max_w."""
    while size > 10:
        f = maker(size)
        if d.textlength(text, font=f) <= max_w:
            return f
        size -= 1
    return maker(size)


# paper grain: faint horizontal rules
for y in range(0, H, 48):
    d.line([(0, y), (W, y)], fill=(244, 240, 231), width=1)

# top rule + brand
d.rectangle([0, 0, W, 10], fill=FOREST)
spaced(d, (64, 46), "NEWWAVE PICK  ·  FREE TOOL", sans(20, "Bold"), TERRA, tracking=4)

# headline (left column is 64 .. 716)
LEFT, MAXW = 62, 668
h1a = "What do you"
h1b = "really owe in 2027?"
f1 = fit_font(max(h1a, h1b, key=len), lambda s: serif(s, bold=True), 84, MAXW)
d.text((LEFT, 92), h1a, font=f1, fill=FOREST)
d.text((LEFT, 178), h1b, font=f1, fill=FOREST)

# italic deck
deck = ["Self-employment tax, set-aside and", "invoice fees — one free calculator."]
fd = fit_font(max(deck, key=len), lambda s: serif(s, italic=True), 42, MAXW)
d.text((LEFT, 288), deck[0], font=fd, fill=TERRA)
d.text((LEFT, 340), deck[1], font=fd, fill=TERRA)

# chips (drop any that would run under the card)
chips = ["2027 IRS brackets", "Monthly set-aside", ".ics tax deadlines", "PayPal vs Stripe vs Wise"]
x, y = LEFT + 2, 424
chip_font = sans(18, "SemiBold")
for c in chips:
    tw = d.textlength(c, font=chip_font)
    if x + tw + 30 > LEFT + MAXW:
        break
    d.rounded_rectangle([x, y, x + tw + 30, y + 40], radius=20, fill=(232, 239, 235), outline=(190, 211, 203), width=2)
    d.text((x + 15, y + 9), c, font=chip_font, fill=FOREST)
    x += tw + 30 + 10
# second chip row
chips2 = ["$192,300 wage base", "Works offline", "No sign-up"]
x, y = LEFT + 2, 474
for c in chips2:
    tw = d.textlength(c, font=chip_font)
    if x + tw + 30 > LEFT + MAXW:
        break
    d.rounded_rectangle([x, y, x + tw + 30, y + 40], radius=20, fill=PAPER, outline=LINE, width=2)
    d.text((x + 15, y + 9), c, font=chip_font, fill=(60, 74, 69))
    x += tw + 30 + 10

# right: dark result card mockup
cx0, cy0, cx1, cy1 = 760, 84, 1136, 548
d.rounded_rectangle([cx0 + 10, cy0 + 14, cx1 + 10, cy1 + 14], radius=34, fill=(228, 221, 207))
d.rounded_rectangle([cx0, cy0, cx1, cy1], radius=34, fill=FOREST)
# header band
d.rounded_rectangle([cx0, cy0, cx1, cy0 + 60], radius=34, fill=FOREST_BAND)
d.rectangle([cx0, cy0 + 34, cx1, cy0 + 60], fill=FOREST_BAND)

spaced(d, (cx0 + 34, cy0 + 30), "ESTIMATED 2027 TAX BILL", sans(16, "Bold"), (239, 182, 158), tracking=3)
d.text((cx0 + 32, cy0 + 68), "$14,406.97", font=serif(66, bold=True), fill=PAPER)

pill_text = "24.0% effective rate"
pf = sans(18, "SemiBold")
pw = d.textlength(pill_text, font=pf)
d.rounded_rectangle([cx0 + 34, cy0 + 156, cx0 + 34 + pw + 32, cy0 + 194], radius=19, fill=(35, 92, 84), outline=(70, 118, 110), width=2)
d.text((cx0 + 50, cy0 + 163), pill_text, font=pf, fill=PAPER)

stats = [("MONTHLY SET-ASIDE", "$1,200.58"), ("PER PAYCHECK", "$554.11"), ("TAKE-HOME AFTER TAX", "$40,593.03")]
sy = cy0 + 212
for label, val in stats:
    d.rounded_rectangle([cx0 + 28, sy, cx1 - 28, sy + 54], radius=13, fill=FOREST_BAND)
    d.text((cx0 + 44, sy + 19), label, font=sans(12, "Bold"), fill=(170, 199, 191))
    vw = d.textlength(val, font=serif(27, bold=True))
    d.text((cx1 - 44 - vw, sy + 11), val, font=serif(27, bold=True), fill=PAPER)
    sy += 64

# mini stacked bar: take-home / federal / SE / state
bar_x0, bar_y = cx0 + 28, cy1 - 44
bar_w, bar_h = (cx1 - 28) - (cx0 + 28), 12
parts = [(0.6766, (248, 245, 238)), (0.0648, TERRA), (0.1295, TERRA_SOFT), (0.0458, (110, 156, 143))]
d.rounded_rectangle([bar_x0, bar_y, bar_x0 + bar_w, bar_y + bar_h], radius=6, fill=(40, 94, 86))
cx = bar_x0
for frac, col in parts:
    seg_w = int(bar_w * frac)
    d.rectangle([cx, bar_y, cx + seg_w, bar_y + bar_h], fill=col)
    cx += seg_w
# round the ends visually
d.rounded_rectangle([bar_x0, bar_y, bar_x0 + bar_w, bar_y + bar_h], radius=6, outline=FOREST, width=0)
d.text((bar_x0, bar_y - 26), "Where your $60,000 goes", font=sans(13, "SemiBold"), fill=(170, 199, 191))

# bottom strip
d.rectangle([0, H - 56, W, H], fill=FOREST_DEEP)
d.text((64, H - 42), "superlaja50.github.io/freelance-tax-tool", font=sans(20, "Medium"), fill=(205, 224, 218))
right_text = "No sign-up · no tracking · runs in your browser"
rw = d.textlength(right_text, font=sans(19, "Regular"))
d.text((W - 64 - rw, H - 41), right_text, font=sans(19, "Regular"), fill=(150, 182, 173))

img.save(OUT, "PNG", optimize=True)
print("wrote", OUT, OUT.stat().st_size, "bytes")
