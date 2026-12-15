#!/usr/bin/env python3
"""Numbered contact sheet of a car's photos, used to pick photos for Facebook posts.
    python3 fb_lapas.py <car id> [output.jpg]
Each thumbnail is labelled with its number (01.jpg -> 1)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont

cid = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else f'/tmp/lapas_{cid}.jpg'
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'foto', cid)
names = sorted(f for f in os.listdir(d) if f.endswith('.jpg'))
W, H, COLS = 300, 225, 6
rows = (len(names) + COLS - 1) // COLS
sheet = Image.new('RGB', (COLS * W, rows * H), 'white')
try:
    font = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 34)
except OSError:
    font = ImageFont.load_default()
for k, n in enumerate(names):
    im = Image.open(os.path.join(d, n)).convert('RGB')
    im.thumbnail((W - 6, H - 6))
    x, y = (k % COLS) * W, (k // COLS) * H
    sheet.paste(im, (x + 3 + (W - 6 - im.width) // 2, y + 3 + (H - 6 - im.height) // 2))
    dr = ImageDraw.Draw(sheet)
    label = str(int(n[:2]))
    dr.rectangle([x + 3, y + 3, x + 58, y + 44], fill='#c00')
    dr.text((x + 8, y + 4), label, fill='white', font=font)
sheet.save(out, quality=80)
print(out, len(names))
