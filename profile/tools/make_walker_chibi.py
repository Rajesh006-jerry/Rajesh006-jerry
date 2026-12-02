#!/usr/bin/env python3
"""One-off: turns the Bakugo GIF (solid black background) into 3 transparent WebP parts for the header walk cycle.
Usage: python profile/tools/make_walker.py path/to/bakugou.gif   ->  profile/assets/walker_{body,legl,legr}.webp + walker.json"""
import sys, json
import numpy as np
from pathlib import Path
from PIL import Image, ImageSequence

SRC = sys.argv[1]; OUT = Path(__file__).resolve().parent.parent / 'assets'; FRAME = 0
CUT_Y, OVER, SPLIT_X, SCALE = 312, 8, 252, 1.0            # hip line, overlap under the body, left/right leg split, raster scale
im = next(f for i, f in enumerate(ImageSequence.Iterator(Image.open(SRC))) if i == FRAME).convert('RGBA')
a = np.asarray(im).astype(np.float32); rgb = a[..., :3]; m = rgb.max(-1)
alpha = np.clip((m - 8) / 40, 0, 1)                          # black -> transparent; dark outfit stays (almost) opaque over the dark card
col = np.where(alpha[..., None] > 0, np.clip(rgb / np.maximum(alpha, 1e-3)[..., None], 0, 255), 0)
# keep real colours exact: only un-premultiply the dark ramp (< 48), bright pixels are untouched
col = np.where((m > 48)[..., None], rgb, np.minimum(col, 255))
rgba = np.dstack([col, alpha * 255]).astype(np.uint8); full = Image.fromarray(rgba, 'RGBA')
ys, xs = np.where(rgba[..., 3] > 20); x0, x1, y1 = int(np.percentile(xs, .3)), int(np.percentile(xs, 99.7)), int(np.percentile(ys, 99.7))
print('content x', x0, x1, 'bottom', y1)
parts = {'body': (x0, 0, x1 + 1, CUT_Y), 'legl': (x0, CUT_Y - OVER, SPLIT_X, y1 + 2), 'legr': (SPLIT_X, CUT_Y - OVER, x1 + 1, y1 + 2)}
meta = {'box': 480, 'scale': SCALE, 'parts': {}}
for k, box in parts.items():
    c = full.crop(box); c = c.resize((round(c.width * SCALE), round(c.height * SCALE)), Image.LANCZOS)
    c.save(OUT / f'walker_{k}.webp', 'WEBP', quality=78, method=6, alpha_quality=90)
    meta['parts'][k] = dict(x=box[0], y=box[1], w=box[2] - box[0], h=box[3] - box[1]); print(k, (OUT / f'walker_{k}.webp').stat().st_size, 'bytes')
meta.update(hipL=[188, CUT_Y - 4], hipR=[308, CUT_Y - 4], ground=y1, cx=(x0 + x1) / 2)
(OUT / 'walker.json').write_text(json.dumps(meta))
