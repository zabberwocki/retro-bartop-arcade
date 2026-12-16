#!/usr/bin/env python3
"""Generates the default 1920x1080 custom arcade boot splash PNG at image build time."""
import sys
from PIL import Image, ImageDraw, ImageFont

out_path = sys.argv[1] if len(sys.argv) > 1 else "/boot/firmware/splash.png"
W, H = 1920, 1080
img = Image.new("RGB", (W, H), (8, 10, 20))
draw = ImageDraw.Draw(img)

# Subtle retro scanline & perspective grid aesthetic
for y in range(0, H, 4):
    draw.line([(0, y), (W, y)], fill=(12, 15, 30), width=1)

# Horizon glow
for i in range(120):
    c = (min(255, 18 + i * 2), min(255, 10 + i // 2), min(255, 45 + i * 2))
    y = H // 2 + 80 + i * 3
    if y < H:
        draw.line([(0, y), (W, y)], fill=c, width=2)

# Perspective floor grid
horizon_y = H // 2 + 80
for x_offset in range(-1600, 1601, 160):
    draw.line([(W // 2 + x_offset // 6, horizon_y), (W // 2 + x_offset, H)], fill=(0, 210, 255), width=2)
for step in range(1, 12):
    gy = horizon_y + int((step / 11.0) ** 1.8 * (H - horizon_y))
    draw.line([(0, gy), (W, gy)], fill=(180, 0, 255), width=2)

# Center arcade marquee frame
box = [W // 2 - 560, H // 2 - 220, W // 2 + 560, H // 2 + 60]
draw.rounded_rectangle(box, radius=24, fill=(14, 18, 36), outline=(0, 225, 255), width=5)
inner = [box[0] + 12, box[1] + 12, box[2] - 12, box[3] - 12]
draw.rounded_rectangle(inner, radius=18, outline=(255, 40, 180), width=3)

def load_font(size: int):
    for path in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    ]:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    return ImageFont.load_default()

title_font = load_font(92)
sub_font = load_font(34)
foot_font = load_font(24)

title = "BARTOP ARCADE"
tb = draw.textbbox((0, 0), title, font=title_font)
draw.text(((W - (tb[2] - tb[0])) // 2 + 4, H // 2 - 166), title, font=title_font, fill=(180, 0, 140))
draw.text(((W - (tb[2] - tb[0])) // 2, H // 2 - 170), title, font=title_font, fill=(0, 240, 255))

sub = "PLAYER 1  *  INSERT COIN  *  PLAYER 2"
sb = draw.textbbox((0, 0), sub, font=sub_font)
draw.text(((W - (sb[2] - sb[0])) // 2, H // 2 - 40), sub, font=sub_font, fill=(255, 215, 80))

foot = "LOADING SYSTEM CAROUSEL..."
fb = draw.textbbox((0, 0), foot, font=foot_font)
draw.text(((W - (fb[2] - fb[0])) // 2, H - 70), foot, font=foot_font, fill=(150, 175, 210))

img.save(out_path, "PNG", optimize=True)
