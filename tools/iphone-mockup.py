"""Mount a real app screenshot in an iPhone 15 Pro frame built to Apple's
proportions (1179x2556 px screen, 55pt display corners, 126x37pt Dynamic
Island, ~1.5 mm bezel, titanium band, side buttons) and export a
transparent WebP. The screenshot itself is not altered: it is scaled to the
screen width; the status-bar band above it is the screenshot's own edge
colour, and iOS chrome (status bar, home indicator) is drawn on top.

usage: python3 iphone.py <screenshot> <out.webp> [crop_top_px] [out_width] [tabbar_y]

tabbar_y, or content_end:tabbar_y (screenshot px): for a capture shorter than the screen, keep the
content right under the status bar and the tab bar (from tabbar_y down) at
the bottom, stretching the row just above the tab bar in between, the way a
real phone shows a short scroll view. content_end cuts the content earlier
(after the last complete item) when the list runs on under the tab bar.
Without it the whole capture is
bottom-anchored.
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

S = 3                      # @3x
SW, SH = 393 * S, 852 * S  # screen 1179 x 2556
R_SCREEN = 55 * S          # display corner radius
BEZEL = 27                 # black border around the glass (px @3x)
BAND = 11                  # titanium band
BTN = 9                    # how far buttons stick out
PAD = BTN + 2
BW, BH = SW + 2 * (BEZEL + BAND), SH + 2 * (BEZEL + BAND)
W, H = BW + 2 * PAD, BH + 2 * PAD
STATUS_H = 54 * S          # status bar height on a Dynamic Island phone


def rr(draw, box, r, fill):
    draw.rounded_rectangle(box, radius=r, fill=fill)


def build(src, out, crop_top=0, out_w=620, tabbar_y=0, content_end=0):
    shot = Image.open(src).convert('RGB')
    if crop_top:
        shot = shot.crop((0, crop_top, shot.width, shot.height))
    scale = SW / shot.width
    shot = shot.resize((SW, round(shot.height * scale)), Image.LANCZOS)
    tab_at = round((tabbar_y - crop_top) * scale) if tabbar_y else 0
    cut_at = round((content_end - crop_top) * scale) if content_end else tab_at

    # ---- screen content: status band (edge colour) + screenshot + bottom extension
    screen = Image.new('RGB', (SW, SH), shot.getpixel((SW // 2, shot.height - 1)))
    row = list(shot.crop((0, 0, SW, 1)).getdata())
    med = tuple(sorted(c[i] for c in row)[len(row) // 2] for i in range(3))   # median: ignores stray columns
    top_row = Image.new('RGB', (SW, STATUS_H), med)
    SAFE_B = 34 * S            # home-indicator safe area under a tab bar
    if tab_at and STATUS_H + shot.height + SAFE_B <= SH:
        # short capture with a fixed tab bar: content top, tab bar bottom,
        # the last content row stretched between them
        content, tab = shot.crop((0, 0, SW, cut_at)), shot.crop((0, tab_at, SW, shot.height))
        screen.paste(top_row, (0, 0))
        screen.paste(content, (0, STATUS_H))
        gap_top, gap_bot = STATUS_H + content.height, SH - SAFE_B - tab.height
        filler = content.crop((0, content.height - 6, SW, content.height - 5)).resize((SW, max(1, gap_bot - gap_top)))
        screen.paste(filler, (0, gap_top))
        screen.paste(tab, (0, gap_bot))
    elif STATUS_H + shot.height + SAFE_B <= SH:
        # short capture: keep its tab bar at the bottom (as on a real phone) and
        # let the top edge colour fill the extra height above the content
        screen.paste(Image.new('RGB', (SW, SH - shot.height - SAFE_B), med), (0, 0))
        screen.paste(shot, (0, SH - SAFE_B - shot.height))
    else:
        screen.paste(top_row, (0, 0))
        screen.paste(shot.crop((0, 0, SW, min(shot.height, SH - STATUS_H))), (0, STATUS_H))
    d = ImageDraw.Draw(screen)

    # status bar ink colour from the band's luminance
    r, g, b = top_row.getpixel((SW // 4, STATUS_H // 2))
    ink = (0, 0, 0) if (0.299 * r + 0.587 * g + 0.114 * b) > 140 else (255, 255, 255)
    font = ImageFont.truetype('/System/Library/Fonts/SFNS.ttf', 17 * S)
    try:
        font.set_variation_by_name('Semibold')
    except Exception:
        pass
    cy = 11 * S + (37 * S) // 2   # vertically centred on the island
    # time, centred in the left ear
    t = '9:41'
    tw = d.textlength(t, font=font)
    left_c = (SW / 2 - 63 * S) / 2 + 8 * S
    d.text((left_c - tw / 2, cy), t, font=font, fill=ink, anchor='lm')
    # right ear: signal, wifi, battery
    right_c = SW - (SW / 2 - 63 * S) / 2 - 6 * S
    x = right_c - 42 * S
    for i, hgt in enumerate((4, 6.5, 9, 11.5)):   # signal bars (pt)
        bx = x + i * 4.6 * S
        rr(d, (bx, cy + 5.6 * S - hgt * S, bx + 3 * S, cy + 5.6 * S), 0.9 * S, ink)
    # wifi: three concentric wedges
    wx, wy = x + 30 * S, cy + 5.2 * S
    for k, rad in enumerate((11.5, 7.6, 3.6)):
        bbox = (wx - rad * S, wy - rad * S, wx + rad * S, wy + rad * S)
        d.pieslice(bbox, 225, 315, fill=ink)
        if k < 2:
            inner = rad - 2.3
            d.pieslice((wx - inner * S, wy - inner * S, wx + inner * S, wy + inner * S), 225, 315, fill=top_row.getpixel((int(wx), 0)))
    # battery
    bx0 = x + 44 * S
    bg = top_row.getpixel((int(bx0), 0))
    outline = tuple(int(0.4 * i + 0.6 * g) for i, g in zip(ink, bg))   # ink at ~40%
    d.rounded_rectangle((bx0, cy - 6 * S, bx0 + 25 * S, cy + 6 * S), radius=4 * S, outline=outline, width=int(1 * S))
    rr(d, (bx0 + 2 * S, cy - 4 * S, bx0 + 23 * S, cy + 4 * S), 2.5 * S, ink)
    rr(d, (bx0 + 26.3 * S, cy - 2 * S, bx0 + 27.8 * S, cy + 2 * S), 1 * S, ink)
    # home indicator
    hw, hh = 134 * S, 5 * S
    rr(d, (SW / 2 - hw / 2, SH - 8 * S - hh, SW / 2 + hw / 2, SH - 8 * S), hh / 2, (20, 20, 20) if ink == (0, 0, 0) else (240, 240, 240))
    # Dynamic Island
    iw, ih = 126 * S, 37.33 * S
    rr(d, (SW / 2 - iw / 2, 11 * S, SW / 2 + iw / 2, 11 * S + ih), ih / 2, (0, 0, 0))

    if os.environ.get('SCREEN_OUT'):
        # the bare screen as it sits in the frame (for wireframe overlays);
        # geometry: screen at (PAD+BAND+BEZEL) inside a W x H canvas
        screen.save(os.environ['SCREEN_OUT'])
        print('screen', SW, SH, 'offset', PAD + BAND + BEZEL, 'canvas', W, H, 'radius', R_SCREEN)

    # ---- device
    dev = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dev)
    ox, oy = PAD, PAD
    r_body = R_SCREEN + BEZEL + BAND
    # side buttons (behind the body)
    btn = (58, 60, 64, 255)
    def side(x0, y0, x1, y1):
        rr(dd, (x0, y0, x1, y1), 4, btn)
    side(ox - BTN, oy + 610, ox + 10, oy + 760)                                            # action
    side(ox - BTN, oy + 1050, ox + 10, oy + 1320)                                          # vol +
    side(ox - BTN, oy + 1390, ox + 10, oy + 1660)                                          # vol -
    side(ox + BW - 10, oy + 1180, ox + BW + BTN, oy + 1600)                                # power
    # titanium band with a soft vertical highlight
    band = Image.new('RGBA', (BW, BH))
    bd = ImageDraw.Draw(band)
    for yy in range(BH):
        t = yy / BH
        c = int(78 - 22 * abs(t - 0.35))
        bd.line([(0, yy), (BW, yy)], fill=(c, c + 2, c + 6, 255))
    mask = Image.new('L', (BW, BH), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, BW - 1, BH - 1), radius=r_body, fill=255)
    dev.paste(band, (ox, oy), mask)
    # thin outer highlight + inner dark edge
    dd.rounded_rectangle((ox, oy, ox + BW - 1, oy + BH - 1), radius=r_body, outline=(120, 124, 130, 255), width=3)
    dd.rounded_rectangle((ox + BAND - 2, oy + BAND - 2, ox + BW - BAND + 1, oy + BH - BAND + 1), radius=r_body - BAND + 2, fill=(28, 29, 32, 255))
    # black bezel
    dd.rounded_rectangle((ox + BAND, oy + BAND, ox + BW - BAND - 1, oy + BH - BAND - 1), radius=r_body - BAND, fill=(6, 6, 7, 255))
    # screen
    smask = Image.new('L', (SW, SH), 0)
    ImageDraw.Draw(smask).rounded_rectangle((0, 0, SW - 1, SH - 1), radius=R_SCREEN, fill=255)
    dev.paste(screen, (ox + BAND + BEZEL, oy + BAND + BEZEL), smask)
    out_h = round(H * out_w / W)
    dev.resize((out_w, out_h), Image.LANCZOS).save(out, 'WEBP', quality=90, method=6)
    print(out, out_w, out_h)


if __name__ == '__main__':
    a = sys.argv
    build(a[1], a[2], int(a[3]) if len(a) > 3 else 0, int(a[4]) if len(a) > 4 else 620,
          *([int(v) for v in a[5].split(':')][::-1] if len(a) > 5 else []))
