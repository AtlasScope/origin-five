#!/usr/bin/env python3
"""String-match every quote in a plant record against its source.

  audit.py research/plants/baobab.json [...]        report
  audit.py --write research/audit.json --all        audit all records and save the result
"""
import glob, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lit


def one(rec, cid):
    c = rec['claims'][cid]; s = rec['sources'].get(c['source'], {})
    try: r = lit.check(s['ref'], c['quote'])
    except SystemExit as e: r = {'ok': False, 'why': 'source did not open: ' + str(e)[:140]}
    except Exception as e: r = {'ok': False, 'why': f'{type(e).__name__}: {e}'[:160]}
    return cid, r


def main():
    a = sys.argv[1:]; out = None
    if '--write' in a: i = a.index('--write'); out = a[i + 1]; del a[i:i + 2]
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    files = sorted(glob.glob(os.path.join(root, 'plants', '*.json'))) if '--all' in a or not a else a
    total = ok = 0; report = {}; recs = [json.load(open(f, encoding='utf8')) for f in files]
    if '--all' in a or not a:  # the pigment readings behind the acidity exhibit carry their own quotes
        for k, v in json.load(open(os.path.join(root, 'color.json'), encoding='utf8')).items():
            recs.append({'id': 'color:' + k, 'claims': {c: {**q, 'source': q['ref']} for c, q in v['claims'].items()}, 'sources': {r: {'ref': r, 'title': s['title']} for r, s in v['sources'].items()}})
    if '--all' in a or not a:  # storage tests drawn on the color exhibits, where the record did not already quote them
        f = json.load(open(os.path.join(root, 'fading.json'), encoding='utf8'))
        for k, v in f['claims'].items():
            recs.append({'id': 'fading:' + k, 'claims': {c: {**q, 'source': q['ref']} for c, q in v.items()}, 'sources': {q['ref']: {'ref': q['ref'], 'title': f['sources'].get(q['ref'], {}).get('title', '')} for q in v.values()}})
    if '--all' in a or not a:  # tests that put several plants through one product
        f = json.load(open(os.path.join(root, 'side.json'), encoding='utf8'))
        recs.append({'id': 'side by side', 'claims': {c: {**q, 'source': q['ref']} for c, q in f['claims'].items()}, 'sources': {r: {'ref': r, 'title': s['title']} for r, s in f['sources'].items()}})
    for rec in recs:
        with ThreadPoolExecutor(6) as ex: res = dict(ex.map(lambda c: one(rec, c), rec['claims']))
        good = [c for c in res if res[c]['ok']]; total += len(res); ok += len(good)
        report[rec['id']] = {c: ({'ok': True, 'where': res[c]['where'], 'mode': res[c]['mode']} if res[c]['ok'] else {'ok': False, 'why': res[c].get('why', 'not found')}) for c in res}
        print(f"{rec['id']}: {len(good)}/{len(res)} quotes matched")
        for c in res:
            if not res[c]['ok']: print(f"   NO MATCH {c} [{rec['sources'].get(rec['claims'][c]['source'], {}).get('ref')}] “{rec['claims'][c]['quote'][:110]}” {res[c].get('why', '')} {res[c].get('near', '')}")
        # Citation metadata and retraction status for papers
        for sid, s in rec['sources'].items():
            if s['ref'].startswith(('PMC', '10.')) or s['ref'].isdigit():
                try: m = lit.cite(s['ref'])
                except SystemExit: print(f'   SOURCE {sid} {s["ref"]}: metadata not found'); continue
                if m['updates']: print(f"   UPDATE NOTICE {sid} {s['ref']}: {m['updates']}")
                if s['title'] and lit.norm(m['title'])[:40] != lit.norm(s['title'])[:40]: print(f"   TITLE DIFFERS {sid}: record “{s['title'][:80]}” source “{m['title'][:80]}”")
    print(f'TOTAL {ok}/{total}')
    if out: json.dump({'checked': time.strftime('%Y-%m-%d', time.gmtime()), 'matched': ok, 'total': total, 'plants': report}, open(out, 'w'), indent=1, ensure_ascii=False)
    sys.exit(0 if ok == total else 1)


if __name__ == '__main__': main()
