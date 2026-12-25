#!/usr/bin/env python3
"""Place the part names of every cut-open plate on blank paper.

  labels.py [id ...] [--proof <folder>]

Reads atelier/captions.json: for each plant the captions, the true width of the frame and the named
structures, each with its point as a fraction of the frame. Writes src/data/labels.json, where every
structure also has the spot for its name (ax, ay) and the side the text runs to. Names avoid the
specimen, its shadow, each other and other leader lines. The search is seeded, so a rerun gives the same page.
"""
import json, os, random, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); OUT = os.path.join(ROOT, 'src/data/labels.json')
args = sys.argv[1:]; proof = args[args.index('--proof') + 1] if '--proof' in args else None; only = {a for i, a in enumerate(args) if not a.startswith('--') and args[i - 1] != '--proof'}
cap = json.load(open(os.path.join(HERE, 'captions.json'), encoding='utf8')); plates = json.load(open(os.path.join(ROOT, 'src/data/plates.json'))); out = json.load(open(OUT, encoding='utf8')) if os.path.exists(OUT) else {}
# Sizes in thousandths of the frame width. CHAR is the widest a letter gets, on the 400 px plate of a small laptop.
# Names may run a little past the frame, where the page is blank. Their anchors stay inside it, because a phone
# prints a number disc on the anchor instead of the name.
CHAR, H, PAD, EDGE, INSET, STEP = 13, 50, 12, -70, 38, 10


def boxes(ii):  # summed area table
    return np.pad(ii.cumsum(0).cumsum(1), ((1, 0), (1, 0)))


def cross(a, b, c, d):
    s = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return s(a, b, c) * s(a, b, d) < 0 and s(c, d, a) * s(c, d, b) < 0


def seg_box(p, q, box):  # does a segment pass through a box
    t = np.linspace(0, 1, 40); x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
    return bool(((x > box[0]) & (x < box[2]) & (y > box[1]) & (y < box[3])).any())


def solve(pid, rec):
    info = plates[f'{pid}-section']; w, h = info['w'], info['h']; k = 1000 / w; TW, TH = -(-w // 16) * 16, -(-h // 16) * 16
    sheet = Image.open(os.path.join(ROOT, f'public/plates/{pid}-section.webp')).convert('RGB'); tile = lambda i: np.asarray(sheet.crop((0, i * TH, w, i * TH + h)).resize((1000, round(h * k)), Image.BILINEAR)).astype(np.float32)
    cover = tile(3)[..., 0] / 255; shade = np.clip((255 - tile(1)[..., 2]) / 255, 0, 1) * (cover < 0.5); HH = cover.shape[0]; A, B = boxes(cover), boxes(shade)
    area = lambda S, x0, y0, x1, y1: (S[y1, x1] - S[y0, x1] - S[y1, x0] + S[y0, x0]) / np.maximum(1, (x1 - x0) * (y1 - y0))
    parts = [{'t': p['text'], 'p': (p['x'] * 1000, p['y'] * HH), 'W': len(p['text']) * CHAR + 2 * PAD} for p in rec['parts']]
    for q in parts:
        c = []
        for side in (1, -1):  # 1: text runs right of the anchor
            ax, ay = np.meshgrid(np.arange(INSET, 1000 - INSET, STEP), np.arange(INSET, HH - INSET, STEP)); ax, ay = ax.ravel(), ay.ravel()
            x0 = np.where(side == 1, ax - 25, ax - q['W'] + 25); x1 = x0 + q['W']; ok = (x0 >= EDGE) & (x1 <= 1000 - EDGE); ax, ay, x0, x1 = ax[ok], ay[ok], x0[ok], x1[ok]
            i = lambda v, m: np.clip(np.round(v), 0, m).astype(int); y0, y1 = i(ay - H / 2, HH), i(ay + H / 2, HH); cv = area(A, i(x0, 1000), y0, i(x1, 1000), y1); sh = area(B, i(x0, 1000), y0, i(x1, 1000), y1); past = np.maximum(0, -x0) + np.maximum(0, x1 - 1000)
            d = np.hypot(ax - q['p'][0], ay - q['p'][1]); toward = side * (ax - q['p'][0])  # text should run away from the structure
            cost = d / 300 + past / 60 + 60 * cv + 2.2 * sh + np.where(d < 60, 3, 0) + np.where(toward < 0, 0.5 + np.abs(toward) / 260, 0)
            c += [(float(cost[j]), float(ax[j]), float(ay[j]), side, (float(x0[j]), float(ay[j] - H / 2), float(x1[j]), float(ay[j] + H / 2))) for j in np.argsort(cost)[:700]]
        q['c'] = sorted(c)[:900]
    dots = [q['p'] for q in parts]
    def clash(i, a, pick):
        s = 0.0; me = parts[i]['p']; end = (a[1], a[2])
        for j, b in enumerate(pick):
            if j == i: continue
            if seg_box(me, end, (dots[j][0] - 13, dots[j][1] - 13, dots[j][0] + 13, dots[j][1] + 13)): s += 4
            if a[4][0] - 8 < dots[j][0] < a[4][2] + 8 and a[4][1] - 8 < dots[j][1] < a[4][3] + 8: s += 6
            if b is None: continue
            p, q = a[4], b[4]
            if p[0] < q[2] + 14 and q[0] < p[2] + 14 and p[1] < q[3] + 4 and q[1] < p[3] + 4: s += 40
            if (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2 < 88 ** 2: s += 9  # number discs must not touch on a small plate
            if cross(me, end, dots[j], (b[1], b[2])): s += 12
            if seg_box(me, end, b[4]): s += 12
            if seg_box(dots[j], (b[1], b[2]), a[4]): s += 12
        return s
    rnd = random.Random(pid); best = (1e9, None)
    for _ in range(14):
        pick = [None] * len(parts); order = list(range(len(parts))); rnd.shuffle(order)
        for sweep in range(4):
            for i in order:
                b = (1e9, None)
                for a in q_iter(parts[i]['c'], rnd, sweep):
                    if a[0] >= b[0]: break
                    v = a[0] + clash(i, a, pick)
                    if v < b[0]: b = (v, a)
                pick[i] = b[1]
        total = sum(a[0] + clash(i, a, pick) / 2 for i, a in enumerate(pick))
        if total < best[0]: best = (total, pick)
    rows = [{'text': q['t'], 'x': round(q['p'][0] / 1000, 4), 'y': round(q['p'][1] / HH, 4), 'ax': round(a[1] / 1000, 4), 'ay': round(a[2] / HH, 4), 'side': 'r' if a[3] == 1 else 'l'} for q, a in zip(parts, best[1])]
    # Numbers run clockwise from the top left, so the key reads in order around the plate.
    cx, cy = 0.5, 0.5; rows.sort(key=lambda r: (np.arctan2(r['ay'] - cy, r['ax'] - cx) + 0.75 * np.pi) % (2 * np.pi)); return best[0], rows, cover


q_iter = lambda c, rnd, sweep: c
for pid, rec in cap.items():
    if only and pid not in only: continue
    if f'{pid}-section' not in plates: print('no plate', pid); continue
    if proof and not rec.get('parts'): continue
    score, rows, cover = solve(pid, rec) if rec.get('parts') else (0, [], None); out[pid] = {'whole': rec['whole'], 'section': rec['section'], 'width': rec['width'], 'note': rec.get('note', ''), 'parts': rows}
    worst = [r['text'] for r in rows if cover[max(0, round(r['ay'] * cover.shape[0]) - 20):round(r['ay'] * cover.shape[0]) + 20, max(0, round(r['ax'] * 1000) - 20):round(r['ax'] * 1000) + 20].mean() > 0.12]
    print(f'{pid:22} cost {score:6.1f}', 'on the specimen: ' + ', '.join(worst) if worst else '')
    if proof:  # the plate as a picture, with the names drawn as the site draws them on a desk
        from PIL import ImageFont
        info = plates[f'{pid}-section']; W, HT = -(-info['w'] // 16) * 16, -(-info['h'] // 16) * 16; sheet = Image.open(os.path.join(ROOT, f'public/plates/{pid}-section.webp')).convert('RGB'); a = sheet.crop((0, 3 * HT, info['w'], 3 * HT + info['h'])).convert('L')
        M = 90; im = Image.new('RGB', (info['w'] + 2 * M, info['h']), '#e9e5d8'); im.paste(sheet.crop((0, 0, info['w'], info['h'])), (M, 0), a); d = ImageDraw.Draw(im); F = ImageFont.load_default(size=round(0.0252 * info['w']))
        for r in rows:
            p, q = (M + r['x'] * info['w'], r['y'] * info['h']), (M + r['ax'] * info['w'], r['ay'] * info['h']); d.line([q, p], fill='#e9e5d8', width=5); d.line([q, p], fill='#211d1a', width=2); d.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], fill='#211d1a', outline='#e9e5d8', width=1)
            tw = d.textlength(r['text'], font=F); x = q[0] + 5 if r['side'] == 'r' else q[0] - 5 - tw; d.rectangle([x - 4, q[1] - 17, x + tw + 4, q[1] + 17], fill='#e9e5d8'); d.text((x, q[1] - 16), r['text'], fill='#211d1a', font=F)
        os.makedirs(proof, exist_ok=True); im.save(os.path.join(proof, f'{pid}.png'))
json.dump(dict(sorted(out.items())), open(OUT, 'w', encoding='utf8'), ensure_ascii=False, indent=0)
