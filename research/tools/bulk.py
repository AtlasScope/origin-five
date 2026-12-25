"""Bulk-file commands for lit.py: USDA branded labels, USDA analytic values, Kew ranges.

LIT_BULK must point to a folder holding fdc.duckdb (table b: gtin_upc, brand_owner,
ing, cat, description), sr/, foundation/, survey/ (FoodData Central CSV folders)
and wcvp/ (wcvp_names.csv, wcvp_distribution.csv). See research/README.md.
"""
import csv, glob, os, re, sys
ROOT = os.environ.get('LIT_BULK', '')


def need(p):
    if not ROOT or not glob.glob(os.path.join(ROOT, p)): raise SystemExit(f'Bulk file missing: {p}. Set LIT_BULK (see research/README.md).')
    return glob.glob(os.path.join(ROOT, p))[0]


def fdc(rx, a):
    import duckdb
    c = duckdb.connect(need('fdc.duckdb'), read_only=True)
    n, b = c.execute('select count(distinct gtin_upc), count(distinct brand_owner) from b where regexp_matches(ing, ?)', [rx.lower()]).fetchone()
    print(f'{n} distinct US barcodes, {b} brand owners name /{rx}/ in the ingredient list (USDA FoodData Central Branded, release 2026-10-29, 466,727 barcodes)')
    print('by category:', c.execute('select cat, count(distinct gtin_upc) n from b where regexp_matches(ing, ?) group by 1 order by 2 desc limit 8', [rx.lower()]).fetchall())
    for d, o, g in c.execute("select any_value(description), any_value(brand_owner), any_value(regexp_extract(ing, ?)) from b where regexp_matches(ing, ?) group by gtin_upc limit 14", ['.{0,45}(?:' + rx.lower() + ').{0,45}', rx.lower()]).fetchall(): print(f'  {d} | {o} | …{g}…')


def sr(q, a):
    words = q.lower().split()
    for name, pat in (('SR Legacy', 'sr/*'), ('Foundation', 'foundation/*'), ('FNDDS survey', 'survey/*')):
        base = need(pat)
        nut = {r['id']: r for r in csv.DictReader(open(os.path.join(base, 'nutrient.csv'), encoding='utf8'))} if os.path.exists(os.path.join(base, 'nutrient.csv')) else {}
        foods = [r for r in csv.DictReader(open(os.path.join(base, 'food.csv'), encoding='utf8')) if all(w in r['description'].lower() for w in words) and r['data_type'] in ('sr_legacy_food', 'foundation_food', 'survey_fndds_food')]
        print(f'## {name}: {len(foods)} foods'); keep = {f['fdc_id']: f for f in foods[:6]}
        if not keep: continue
        got = {}
        for r in csv.DictReader(open(os.path.join(base, 'food_nutrient.csv'), encoding='utf8')):
            if r['fdc_id'] in keep: got.setdefault(r['fdc_id'], []).append(r)
        for k, f in keep.items():
            print(f"- {f['description']} (FDC {k}, https://fdc.nal.usda.gov/food-details/{k}/nutrients) per 100 g:")
            vals = []
            for r in got.get(k, []):
                m = nut.get(r['nutrient_id'], {}); t = m.get('name', r['nutrient_id'])
                if re.search(r'^(Water|Protein|Fiber, total|Vitamin C|Potassium|Iron, Fe|Magnesium|Calcium, Ca|Vitamin A, RAE|Vitamin E \(alpha|Sugars, [Tt]otal|Total Sugars|Carotene, beta|Energy|Folate, DFE|Vitamin K \(phyll|Manganese|Copper|Caffeine|Theobromine|Vitamin B-12|Zinc|Total lipid)', t): vals.append(f"{t} {r['amount']} {m.get('unit_name','')}")
            print('   ' + '; '.join(vals))


def range(name, a):  # noqa: A001
    names, dist = need('wcvp/wcvp_names.csv'), need('wcvp/wcvp_distribution.csv')
    hit = [r for r in csv.DictReader(open(names, encoding='utf8'), delimiter='|', quoting=csv.QUOTE_NONE) if r['taxon_name'] == name]
    for r in hit: print(r['taxon_name'], r['taxon_authors'], '|', r['taxon_status'], '| accepted id', r['accepted_plant_name_id'], '| POWO', r['powo_id'], '|', r['geographic_area'], '|', r['lifeform_description'], '|', r['climate_description'])
    acc = {r['accepted_plant_name_id'] or r['plant_name_id'] for r in hit}
    rows = [r for r in csv.DictReader(open(dist, encoding='utf8'), delimiter='|', quoting=csv.QUOTE_NONE) if r['plant_name_id'] in acc]
    for lab, f in (('native', '0'), ('introduced', '1')): print(lab + ':', ', '.join(f"{r['area']} ({r['area_code_l3']})" + ('?' if r['location_doubtful'] == '1' else '') for r in rows if r['introduced'] == f and r['area_code_l3']))
