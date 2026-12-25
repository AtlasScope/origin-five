#!/usr/bin/env python3
"""Rerun the literature searches that the records log, and compare the counts.

Only searches written as a real query can be rerun: one with quotes or AND/OR, and a count
in "(N records". A new paper can add one or two, so a small rise is not a fault.

Usage: searches.py [plant ...]      exits 1 if a count is far off
"""
import glob, json, os, re, sys, time, urllib.parse, urllib.request

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
QUERY = re.compile(r'(PubMed|Europe PMC)(?:, [^:]*)?: (.+?)(?:\.)?(?: \((\d[\d,]*) records?\b.*\)| (\w+|\d+) records?, .*)?$')
WORD = {w: i for i, w in enumerate('No One Two Three Four Five Six Seven Eight Nine Ten'.split())}


def get(url):
    for i in range(5):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'literature-tool'}), timeout=30).read())
        except Exception as e: err = e; time.sleep(1.5 * (i + 1))
    raise RuntimeError(err)


def count(where, q):
    if where.startswith('PubMed'): return int(get('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?' + urllib.parse.urlencode({'db': 'pubmed', 'term': q, 'retmode': 'json', 'retmax': 0}))['esearchresult']['count'])
    return int(get('https://www.ebi.ac.uk/europepmc/webservices/rest/search?' + urllib.parse.urlencode({'query': q, 'format': 'json', 'pageSize': 1}))['hitCount'])


def logged(rec):
    """Every rerunnable search in a record: (where, query, count)."""
    for s in rec['searches']:
        m = QUERY.search(s)
        if not m or not re.search(r'"|\bAND\b|\bOR\b|\[', m[2]): continue
        n = m[3] or m[4]
        if n is None: continue
        n = WORD.get(n, n); n = int(str(n).replace(',', '')) if str(n).replace(',', '').isdigit() else None
        if n is not None: yield m[1], m[2], n
    x = rec.get('noHumanEvidence')
    if x and x.get('search'): yield 'PubMed (people)', x['search'], x.get('hits')


if __name__ == '__main__':
    want = sys.argv[1:]; same = near = far = 0
    for p in sorted(glob.glob(os.path.join(R, 'plants/*.json'))):
        rec = json.load(open(p))
        if want and rec['id'] not in want: continue
        for where, q, n in logged(rec):
            try: now = count(where, q)
            except Exception as e: print(f'{rec["id"]}  could not run: {q[:120]} ({e})'); continue
            time.sleep(0.4); d = None if n is None else now - n
            if d == 0: same += 1
            elif d is not None and abs(d) <= max(2, n * 0.05): near += 1
            else: far += 1; print(f'{rec["id"]}  {where}: logged {n}, now {now}\n    {q[:300]}')
    print(f'{same} searches gave the same count, {near} within a few, {far} far off'); sys.exit(1 if far else 0)
