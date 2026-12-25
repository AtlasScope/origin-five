#!/usr/bin/env python3
"""Pack rendered maps for the web: one file per view and size.

  pack.py <folder with raw maps> [id ...]

Each packed WebP stacks equal tiles from top to bottom: wash (RGB), relief (RGB),
contour (gray), coverage (gray) and, for product plates, the liquid mask (gray).
Tiles are padded to multiples of 16 so lossy blocks never cross a tile edge.
Cast shadows fade out near the frame, so none ends in a straight line. The specimen itself is untouched.
Sheets go to public/plates and their true sizes to src/data/plates.json.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); src, dst = sys.argv[1], os.path.join(root, 'public/plates'); only = set(sys.argv[2:]); os.makedirs(dst, exist_ok=True)
man_path = os.path.join(root, 'src/data/plates.json'); man = json.load(open(man_path)) if os.path.exists(man_path) else {}
def soften(relief, cover, reach=0.09):
    r, c = np.array(relief).astype(np.float32), np.asarray(cover); h, w = c.shape; y, x = np.mgrid[0:h, 0:w]
    k = np.clip(np.minimum.reduce([x, w - 1 - x, y, h - 1 - y]) / (reach * w), 0, 1); k = k * k * (3 - 2 * k)
    r[..., 2] = np.where(c < 128, 255 - (255 - r[..., 2]) * k, r[..., 2]); return Image.fromarray(r.round().astype(np.uint8))


for f in sorted(os.listdir(src)):
    if not f.endswith('.wash.webp'): continue
    name = f[:-10]; pid = name.rsplit('-', 1)[0]
    if only and pid not in only: continue
    im = lambda k: Image.open(os.path.join(src, f'{name}.{k}.webp'))
    wash = im('wash').convert('RGBA'); tiles = [wash.convert('RGB'), soften(im('relief').convert('RGB'), wash.getchannel('A')), im('line').convert('L').convert('RGB'), wash.getchannel('A').convert('RGB')]
    if os.path.exists(os.path.join(src, f'{name}.tint.webp')): tiles.append(im('tint').convert('L').convert('RGB'))
    for tag, width, q in (('', wash.width, 82), ('.s', 380, 66)):
        w, h = width, round(wash.height * width / wash.width); W, H = -(-w // 16) * 16, -(-h // 16) * 16; sheet = Image.new('RGB', (W, H * len(tiles)))
        for i, t in enumerate(tiles):
            if tag and i == 2 and pid in ('sparkling', 'smoothie', 'snack'): t = t.filter(ImageFilter.MaxFilter(5))  # keep fine glass and cracker outlines at thumbnail size
            a = np.asarray(t.resize((w, h), Image.LANCZOS) if t.width != w else t); a = np.pad(a, ((0, H - h), (0, W - w), (0, 0)), mode='edge'); sheet.paste(Image.fromarray(a), (0, i * H))
        sheet.save(os.path.join(dst, f'{name}{tag}.webp'), quality=q, method=6)
    man[name] = {'w': wash.width, 'h': wash.height, 'tiles': len(tiles)}
json.dump(dict(sorted(man.items())), open(man_path, 'w'), indent=0)
print(len(man), 'plates')
