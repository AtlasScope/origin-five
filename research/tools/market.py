#!/usr/bin/env python3
"""Count US packaged foods whose ingredient list names each plant.

Source: USDA FoodData Central Branded Foods, release 2026-10-29, prepared as
$LIT_BULK/fdc.duckdb (see research/README.md). One barcode counts once, whatever
the number of versions. Writes research/market.json.

A low count is a floor, not proof of absence: a flavoring is often declared only
as "natural flavor", and a color only as "vegetable juice (color)".
"""
import json, os, re
import duckdb

PATTERNS = {
    'butterfly-pea': r'butterfly[ -]?pea|blue pea flower|clitoria',
    'baobab': r'baobab|adansonia',
    'finger-lime': r'finger ?lime|citrus australasica|caviar lime',
    'black-carrot': r'(black|purple) carrot',
    'sea-buckthorn': r'sea ?-?buck ?thorn|hippophae',
    'cacao-pulp': r'(cacao|cocoa) ?(fruit)? ?(pulp|juice)|(cacao|cocoa) ?fruit',
    'purple-sweet-potato': r'purple sweet ?potato|okinawan? sweet ?potato|sweet ?potato \(purple',
    'tart-cherry': r'(tart|sour|montmorency|red tart) (pitted )?(red )?cherr|cherr(y|ies) \((tart|sour|montmorency)',
    'jagua': r'jagua|genipa|genipin|huito',
    'grains-of-paradise': r'grains? of paradise|aframomum|guinea pepper|melegueta',
    'yerba-santa': r'yerba santa|eriodictyon',
    'miracle-fruit': r'miracle (fruit|berr)|miraculin|synsepalum',
    'water-lentil': r'water lentil|duckweed|lemna|wolffia|lentein|mankai',
    'breadfruit': r'bread ?fruit|artocarpus altilis|\bulu flour',
    'canary-seed': r'canary ?seed|phalaris canariensis',
    'kokum': r'kokum|garcinia indica',
    'gac': r'\bgac\b|momordica cochinchinensis|baby jackfruit',
    'haskap': r'haskap|honey ?berr(y|ies)|lonicera caerulea|blue honeysuckle',
    'roxburgh-rose': r'roxburgh|\bcili\b|chestnut rose|rosa roxb',
    'kakadu-plum': r'kakadu plum|terminalia ferdinandiana|gubinge',
    'sansho': r'sansho|japanese pepper|zanthoxylum piperitum|kinome',
    'waxflower': r'geraldton wax|wax ?flower|chamelaucium',
    'lucuma': r'lu[cú]c?uma|pouteria lucuma',
    'acerola': r'acerola|barbados cherry|malpighia',
}

if __name__ == '__main__':
    con = duckdb.connect(os.path.join(os.environ['LIT_BULK'], 'fdc.duckdb'), read_only=True)
    total = con.execute('select count(distinct gtin_upc) from b').fetchone()[0]
    # One pass over two million rows picks out candidates; Python then sorts them by plant.
    rows = con.execute('select distinct gtin_upc, brand_owner, cat, ing from b where regexp_matches(ing, ?)', ['|'.join(f'(?:{p})' for p in PATTERNS.values())]).fetchall()
    out = {}
    for pid, rx in PATTERNS.items():
        r = re.compile(rx); codes, owners, cats, words = set(), set(), {}, {}
        for code, owner, cat, ing in rows:
            m = r.search(ing)
            if not m: continue
            codes.add(code); owners.add(owner); cats.setdefault(cat or 'not stated', set()).add(code); words.setdefault(m.group(0), set()).add(code)
        top = lambda d, k: [[a, len(b)] for a, b in sorted(d.items(), key=lambda x: (-len(x[1]), x[0]))[:k]]
        out[pid] = {'pattern': rx, 'labels': len(codes), 'owners': len(owners), 'categories': top(cats, 5), 'matched': top(words, 6)}
        print(f'{pid:22} {len(codes):5} labels {len(owners):4} owners', out[pid]['matched'][:4], out[pid]['categories'][:2])
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    json.dump({'source': 'USDA FoodData Central Branded Foods', 'release': '2026-10-29', 'barcodes': total, 'plants': out}, open(os.path.join(root, 'market.json'), 'w'), indent=1, ensure_ascii=False)
