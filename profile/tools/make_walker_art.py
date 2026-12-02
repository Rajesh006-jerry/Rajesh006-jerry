#!/usr/bin/env python3
"""One-off (needs opencv-python): cuts the front-facing Bakugo art out of its street background and splits it into
3 transparent WebP parts (body + 2 legs) for the header walk-towards-you cycle.
Usage: python profile/tools/make_walker.py path/to/bakugo.png   ->  profile/assets/walker_{body,legl,legr}.webp + walker.json"""
import sys, json
import numpy as np, cv2
from pathlib import Path
from PIL import Image

SRC = sys.argv[1]; OUT = Path(__file__).resolve().parent.parent / 'assets'
CUT_Y, OVER, SPLIT_X, RASTER = 1195, 16, 580, .34        # hip line, overlap under the body, left/right leg split, raster scale
im = cv2.imread(SRC)[..., :3].copy(); h, w = im.shape[:2]
hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); Hh, S, V = [hsv[..., i].astype(int) for i in range(3)]
yy, xx = np.mgrid[:h, :w]
# 1) GrabCut with hand-placed seeds (this art is 1120x1696: street background, car on the right, white road lines)
m = np.full((h, w), cv2.GC_PR_BGD, np.uint8); m[100:1660, 150:1000] = cv2.GC_PR_FGD
for sl in [np.s_[:, :150], np.s_[:, 1000:], np.s_[1665:, :], np.s_[:60, :], np.s_[:430, :360], np.s_[:630, 790:], np.s_[1150:1600, 500:612],
           np.s_[1180:1560, 150:268], np.s_[1180:1560, 880:1000], np.s_[1300:1700, 100:230], np.s_[1300:1700, 890:1000]]: m[sl] = cv2.GC_BGD
for x0, y0, x1, y1 in [(500, 260, 680, 400), (430, 440, 730, 820), (300, 870, 520, 1090), (640, 870, 840, 1090), (300, 1380, 420, 1500),
                       (710, 1380, 820, 1500), (260, 1590, 400, 1640), (750, 1590, 860, 1640), (520, 60, 660, 300), (560, 860, 640, 1080)]: m[y0:y1, x0:x1] = cv2.GC_FGD
hook = np.zeros((h, w), bool)
for x0, y0, x1, y1 in [(165, 630, 290, 1200), (880, 630, 990, 1200)]: hook[y0:y1, x0:x1] = ((V > 185) & (S < 60))[y0:y1, x0:x1]
m[cv2.dilate(hook.astype(np.uint8), np.ones((3, 3))) > 0] = cv2.GC_FGD
cv2.grabCut(im, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 8, cv2.GC_INIT_WITH_MASK)
a = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.float32)
# 2) wipe the remaining background scraps
rm = (xx > 470) & (xx < 790) & (yy < 320) & (S < 75) & (V > 80) & ~((Hh > 12) & (Hh < 38) & (S > 35))    # pole behind the hair (hair is kept)
rm |= (xx > 775) & (xx < 880) & (yy > 580) & (yy < 810); rm |= xx > 985                                    # road line, right edge
box = ((xx > 140) & (xx < 300) & (yy > 590) & (yy < 1230)) | ((xx > 870) & (xx < 1000) & (yy > 590) & (yy < 1230))
rm |= box & ~(cv2.dilate(((V > 150) & (S < 70)).astype(np.uint8), np.ones((5, 5))) > 0)                      # hooks: keep the white metal only
rm |= (yy > 1350) & (V > 85) & (V < 190) & (S < 90) & ((xx < 345) | ((xx > 705) & (xx < 760)) | ((xx > 500) & (xx < 640)) | (xx > 830))
a[rm] = 0; a = (a > .5).astype(np.uint8)
n, lab, st, _ = cv2.connectedComponentsWithStats(a); keep = np.zeros_like(a)
for i in range(1, n):
    if st[i, 4] > 900: keep[lab == i] = 1
keep = cv2.erode(keep, np.ones((3, 3))); alpha = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 1.0)
full = Image.fromarray(np.dstack([im[..., ::-1], (alpha * 255).astype(np.uint8)]), 'RGBA')
ys, xs = np.where(keep > 0); x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max()); print('content', x0, x1, y0, y1)
parts = {'body': (x0, y0, x1 + 1, CUT_Y), 'legl': (x0 + 60, CUT_Y - OVER, SPLIT_X, y1 + 2), 'legr': (SPLIT_X, CUT_Y - OVER, x1 - 60, y1 + 2)}
meta = {'box': 0, 'scale': RASTER, 'parts': {}}
for k, b in parts.items():
    c = full.crop(b); c = c.resize((round(c.width * RASTER), round(c.height * RASTER)), Image.LANCZOS)
    c.save(OUT / f'walker_{k}.webp', 'WEBP', quality=80, method=6, alpha_quality=92)
    meta['parts'][k] = dict(x=b[0], y=b[1], w=b[2] - b[0], h=b[3] - b[1]); print(k, (OUT / f'walker_{k}.webp').stat().st_size, 'bytes')
meta.update(hipL=[390, CUT_Y - 6], hipR=[760, CUT_Y - 6], ground=y1, cx=(x0 + x1) / 2, top=y0,
            hands=[[385, 1090], [745, 1090]])                      # where the flames start (the grenade gauntlets), in source pixels
(OUT / 'walker.json').write_text(json.dumps(meta))
