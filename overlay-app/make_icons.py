"""Generate icon variants for the integration (512x512 + a labelled contact sheet)."""

import os
from PIL import Image, ImageDraw, ImageFont

S = 512
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons")
os.makedirs(OUT, exist_ok=True)

FONT = None
for candidate in (r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\arial.ttf"):
    if os.path.exists(candidate):
        FONT = candidate
        break


def tile(bg):
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, S - 1, S - 1], radius=112, fill=bg)
    return img, d


def tv(d, box, color, width=20):
    """Rounded TV screen outline + stand."""
    x0, y0, x1, y1 = box
    d.rounded_rectangle([x0, y0, x1, y1], radius=26, outline=color, width=width)
    cx = (x0 + x1) // 2
    d.line([cx, y1, cx, y1 + 30], fill=color, width=width)
    d.line([cx - 52, y1 + 30, cx + 52, y1 + 30], fill=color, width=width)


def text_lines(d, box, color, n=3, gap=26):
    x0, y0, x1, y1 = box
    step = (y1 - y0) // n
    for i in range(n):
        y = y0 + i * step + step // 2
        d.rounded_rectangle([x0, y - 7, x1 - (0 if i == n - 1 else 46), y + 7], radius=7, fill=color)


# 1 - navy tile, white TV, cyan notification card
img, d = tile("#102A43")
tv(d, (64, 168, 448, 360), "#FFFFFF")
d.rounded_rectangle([150, 96, 400, 224], radius=26, fill="#22D3EE")
text_lines(d, (180, 128, 370, 196), "#0E7490", 3)
img.save(os.path.join(OUT, "icon1.png"))

# 2 - teal tile, TV + speech bubble with dots
img, d = tile("#0F766E")
tv(d, (56, 190, 456, 374), "#FFFFFF")
d.rounded_rectangle([176, 80, 416, 208], radius=34, fill="#FFFFFF")
d.polygon([(224, 204), (224, 244), (272, 204)], fill="#FFFFFF")
for i, x in enumerate((214, 266, 318)):
    d.ellipse([x - 13, 131, x + 13, 157], fill="#0F766E")
img.save(os.path.join(OUT, "icon2.png"))

# 3 - violet tile, TV + photo card
img, d = tile("#4C1D95")
tv(d, (60, 200, 452, 376), "#FFFFFF")
d.rounded_rectangle([140, 84, 392, 232], radius=26, fill="#F5F3FF")
d.rounded_rectangle([168, 108, 364, 208], radius=14, fill="#C4B5FD")
d.polygon([(168, 208), (240, 140), (300, 208)], fill="#7C3AED")
d.ellipse([318, 126, 348, 156], fill="#FBBF24")
img.save(os.path.join(OUT, "icon3.png"))

# 4 - blue tile, white text card
img, d = tile("#1D4ED8")
tv(d, (64, 206, 448, 380), "#FFFFFF")
d.rounded_rectangle([128, 88, 384, 236], radius=24, fill="#FFFFFF")
text_lines(d, (164, 118, 348, 206), "#1D4ED8", 3)
img.save(os.path.join(OUT, "icon3b.png"))

# 5 - amber tile, picture-in-picture
img, d = tile("#B45309")
d.rounded_rectangle([56, 150, 456, 372], radius=30, outline="#FFFFFF", width=20)
d.rectangle([288, 240, 432, 350], fill="#FDE68A")
d.rectangle([288, 240, 432, 350], outline="#FFFFFF", width=14)
d.rounded_rectangle([88, 186, 260, 262], radius=18, fill="#FFFFFF")
img.save(os.path.join(OUT, "icon5.png"))

# 6 - crimson tile, TV + attention dot
img, d = tile("#9F1239")
tv(d, (56, 196, 456, 372), "#FFFFFF")
d.ellipse([352, 76, 456, 180], fill="#FDE047")
d.rounded_rectangle([398, 104, 414, 146], radius=8, fill="#9F1239")
d.ellipse([398, 154, 414, 170], fill="#9F1239")
img.save(os.path.join(OUT, "icon6.png"))

# contact sheet
names = ["icon1.png", "icon2.png", "icon3.png", "icon3b.png", "icon5.png", "icon6.png"]
labels = ["1", "2", "3", "4", "5", "6"]
cell, pad = 256, 16
cols, rows = 3, 2
sheet = Image.new("RGB", (cols * (cell + pad) + pad, rows * (cell + pad) + pad), "white")
dr = ImageDraw.Draw(sheet)
font = ImageFont.truetype(FONT, 30) if FONT else ImageFont.load_default()
for i, (name, label) in enumerate(zip(names, labels)):
    im = Image.open(os.path.join(OUT, name)).resize((cell, cell), Image.LANCZOS)
    x = pad + (i % cols) * (cell + pad)
    y = pad + (i // cols) * (cell + pad)
    sheet.paste(im, (x, y), im)
    dr.text((x + 10, y + 8), label, fill="#111111", font=font)
sheet.save(os.path.join(OUT, "preview.png"))
print("written:", ", ".join(names), "+ preview.png")
