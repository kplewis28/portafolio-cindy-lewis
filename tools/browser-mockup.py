"""Mount a real desktop screenshot in a plain browser window (title bar with
window controls and the site's address) and export a WebP with a transparent
margin. The screenshot itself is not altered, only scaled.

usage: python3 tools/browser-mockup.py <screenshot> <out.webp> <address> [out_width]
"""
import sys
from PIL import Image, ImageDraw, ImageFont

def build(src, out, address, out_w=1400):
    shot = Image.open(src).convert('RGB')
    W = 2400                                   # working width (2x of 1200)
    shot = shot.resize((W, round(shot.height * W / shot.width)), Image.LANCZOS)
    BAR, R = 88, 22
    win = Image.new('RGB', (W, BAR + shot.height), (232, 231, 226))
    d = ImageDraw.Draw(win)
    for i, c in enumerate(((255, 95, 87), (254, 188, 46), (40, 200, 64))):
        cx = 44 + i * 40; d.ellipse((cx - 12, BAR / 2 - 12, cx + 12, BAR / 2 + 12), fill=c)
    fw = 900; fx = (W - fw) // 2
    d.rounded_rectangle((fx, 18, fx + fw, BAR - 18), radius=14, fill=(250, 250, 248))
    font = ImageFont.truetype('/System/Library/Fonts/SFNS.ttf', 27)
    d.text((W / 2, BAR / 2), address, font=font, fill=(70, 72, 76), anchor='mm')
    d.line((0, BAR - 1, W, BAR - 1), fill=(205, 204, 198), width=2)
    win.paste(shot, (0, BAR))
    mask = Image.new('L', win.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, win.width - 1, win.height - 1), radius=R, fill=255)
    out_img = Image.new('RGBA', win.size, (0, 0, 0, 0))
    out_img.paste(win, (0, 0), mask)
    ImageDraw.Draw(out_img).rounded_rectangle((0, 0, win.width - 1, win.height - 1), radius=R, outline=(16, 21, 27, 60), width=2)
    h = round(out_img.height * out_w / out_img.width)
    out_img.resize((out_w, h), Image.LANCZOS).save(out, 'WEBP', quality=90, method=6)
    print(out, out_w, h)

if __name__ == '__main__':
    a = sys.argv
    build(a[1], a[2], a[3], int(a[4]) if len(a) > 4 else 1400)
