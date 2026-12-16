"""usage: python3 tools/wireframe-from-screen.py <screen.png> <out.json> <preview.png>
(screen.png from SCREEN_OUT=... python3 tools/iphone-mockup.py ...)

Derive a wireframe (containers + text bars + icon marks) from a real
screen image, aligned 1:1 to it. Output: JSON of shapes + PNG preview."""
import sys, json, cv2, numpy as np
src, out_json, out_png = sys.argv[1:4]
img = cv2.imread(src); H, W = img.shape[:2]
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

# --- text / glyph blobs: morphological gradient, threshold, join letters into lines
grad = cv2.morphologyEx(gray, cv2.MORPH_GRADIENT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
_, bw = cv2.threshold(grad, 38, 255, cv2.THRESH_BINARY)
joined = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (21, 5)))
cnts, _ = cv2.findContours(joined, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
texts, icons = [], []
for c in cnts:
    x, y, w, h = cv2.boundingRect(c)
    if h < 12 or w < 12: continue
    fill = cv2.countNonZero(bw[y:y+h, x:x+w]) / float(w*h)
    if h <= 95 and w >= 1.6*h and fill > 0.12: texts.append([x, y, w, h])
# icons: compact square glyph clusters (closed with a square kernel, not a wide one)
sq = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9)))
for c in cv2.findContours(sq, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]:
    x, y, w, h = cv2.boundingRect(c)
    if 36 <= h <= 130 and 0.7 < w/float(h) < 1.4 and cv2.countNonZero(bw[y:y+h, x:x+w]) / float(w*h) > 0.10:
        icons.append([x, y, w, h])

# --- containers: flatten text away, then find boxes of distinct tone
flat = cv2.medianBlur(img, 41)
fl = cv2.cvtColor(flat, cv2.COLOR_BGR2LAB)
edges = cv2.Canny(cv2.GaussianBlur(fl, (5,5), 0), 3, 9)
edges = cv2.dilate(edges, np.ones((5,5), np.uint8))
cnts, _ = cv2.findContours(edges, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
boxes = []
for c in cnts:
    x, y, w, h = cv2.boundingRect(c)
    if w < 140 or h < 70 or w*h > 0.9*W*H: continue
    area = cv2.contourArea(c)
    if area / float(w*h) < 0.75: continue
    boxes.append([x, y, w, h])
# drop near-duplicates (inner/outer edge of the same stroke)
boxes.sort(key=lambda b: -b[2]*b[3]); keep = []
for b in boxes:
    if any(abs(b[0]-k[0]) < 18 and abs(b[1]-k[1]) < 18 and abs(b[2]-k[2]) < 36 and abs(b[3]-k[3]) < 36 for k in keep): continue
    keep.append(b)
def dedupe(lst):
    lst = sorted(lst, key=lambda b: -b[2]*b[3]); out = []
    for b in lst:
        if any(b[0] >= k[0]-4 and b[1] >= k[1]-4 and b[0]+b[2] <= k[0]+k[2]+4 and b[1]+b[3] <= k[1]+k[3]+4 for k in out): continue
        out.append(b)
    return out
texts, icons = dedupe(texts), dedupe(icons)
def inside(a, b, m=6): return a[0] >= b[0]-m and a[1] >= b[1]-m and a[0]+a[2] <= b[0]+b[2]+m and a[1]+a[3] <= b[1]+b[3]+m
icons = [i for i in icons if not any(inside(i, t) for t in texts)]
texts = [t for t in texts if not any(inside(t, i) for i in icons)]
circles = [b for b in keep if 0.85 < b[2]/float(b[3]) < 1.18 and b[2] < 260]
keep = [b for b in keep if b not in circles]
json.dump({'w': W, 'h': H, 'circles': circles, 'boxes': keep, 'texts': texts, 'icons': icons}, open(out_json, 'w'))

prev = np.full_like(img, (27, 21, 16))
def rrect(im, x, y, w, h, r, col, t):
    r = int(min(r, w/2, h/2))
    for (a, b), (c, d) in [((x+r, y), (x+w-r, y)), ((x+r, y+h), (x+w-r, y+h)), ((x, y+r), (x, y+h-r)), ((x+w, y+r), (x+w, y+h-r))]: cv2.line(im, (a, b), (c, d), col, t)
    for cx, cy, a0 in [(x+r, y+r, 180), (x+w-r, y+r, 270), (x+w-r, y+h-r, 0), (x+r, y+h-r, 90)]: cv2.ellipse(im, (cx, cy), (r, r), 0, a0, a0+90, col, t)
for x, y, w, h in keep: rrect(prev, x, y, w, h, 42, (233, 240, 241), 3)
for x, y, w, h in circles: cv2.circle(prev, (x+w//2, y+h//2), w//2, (233, 240, 241), 3)
for x, y, w, h in texts: cv2.rectangle(prev, (x, y+h//4), (x+w, y+h-h//4), (201, 183, 165), -1)
for x, y, w, h in icons: cv2.circle(prev, (x+w//2, y+h//2), min(w, h)//2, (233, 240, 241), 3)
cv2.imwrite(out_png, np.hstack([img, prev]))
print(len(keep), 'boxes', len(texts), 'texts', len(icons), 'icons')
