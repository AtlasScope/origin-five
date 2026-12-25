#!/usr/bin/env python3
"""Resolve every source used in research/plants/*.json to one citation in research/library.json.

Papers are looked up in Europe PMC and Crossref, which also report retractions, corrections
and expressions of concern. Everything else keeps the title the researcher wrote.
Run after the records change: LIT_CACHE=... library.py
"""
import glob, json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lit

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


RELINK = json.load(open(os.path.join(HERE, 'relinks.json'), encoding='utf8'))


def secure(url):
    """Prefer the encrypted page when the site has one."""
    if not url.startswith('http://'): return url
    try: urllib.request.urlopen(urllib.request.Request('https' + url[4:], headers={'User-Agent': 'Mozilla/5.0 (compatible; literature-tool)'}), timeout=25).close(); return 'https' + url[4:]
    except Exception: return url


def canon(ref):
    """A researcher may have read a record through a data service. Point at the paper or the page behind it."""
    u = urllib.parse.unquote(ref)
    for pattern in (r'https://api\.crossref\.org/works/(10\.\S+)', r'https://api\.semanticscholar\.org/graph/v1/paper/DOI:(10\.[^?\s]+)'):
        m = re.match(pattern, u)
        if m: return m.group(1)
    m = re.search(r'eutils\.ncbi\.nlm\.nih\.gov/.*[?&]db=(pubmed|pmc)\b', u); n = re.search(r'[?&]id=(?:PMC)?(\d+)', u)
    if m and n: return n.group(1) if m.group(1) == 'pubmed' else f'PMC{n.group(1)}'
    for pattern, page in ((r'https://api\.gbif\.org/v1/species/(\d+)', 'https://www.gbif.org/species/{}'), (r'https://api\.gbif\.org/v1/species\?name=([^&]+)', 'https://www.gbif.org/species/search?q={}'),
                          (r'https://api\.figshare\.com/v2/articles/(\d+)', 'https://figshare.com/articles/{}'), (r'https://api\.ods\.od\.nih\.gov/dsld/v\d+/label/(\d+)', 'https://dsld.od.nih.gov/label/{}'),
                          (r'https://www\.ebi\.ac\.uk/europepmc/webservices/rest/search\?.*ext_id:(IND\d+)', 'https://europepmc.org/article/AGR/{}')):
        m = re.match(pattern, u)
        if m: return page.format(urllib.parse.quote(m.group(1)))
    return ref


def link(ref, m=None):
    """The page a reader should land on."""
    if ref in RELINK: return RELINK[ref]
    if ref.startswith('cfr:'): t, s = ref[4:].split('/'); return f'https://www.ecfr.gov/current/title-{t}/section-{s}'
    if ref.startswith('grn:'): return f'https://www.hfpappexternal.fda.gov/scripts/fdcc/index.cfm?set=GRASNotices&id={ref[4:]}'
    if ref.startswith('http'): return secure(ref)
    m = m or {}
    if m.get('pmcid'): return f"https://pmc.ncbi.nlm.nih.gov/articles/{m['pmcid']}/"
    if m.get('doi'): return f"https://doi.org/{m['doi']}"
    if m.get('pmid'): return f"https://pubmed.ncbi.nlm.nih.gov/{m['pmid']}/"
    raise SystemExit(f'No link for {ref}')


def authors(text):
    a = [x.strip().rstrip('.') for x in (text or '').split(',') if x.strip()]
    return '' if not a else a[0] if len(a) == 1 else ' and '.join(a) if len(a) == 2 else f'{a[0]} and others'


def one(item):
    given, s = item; ref = given if given in RELINK else canon(given); key, row = look(ref, s); return given, row


def look(ref, s):
    paper = ref.startswith(('PMC', '10.')) or ref.isdigit()
    if not paper: return ref, {'title': s['title'], 'by': '', 'where': '', 'year': s.get('year'), 'url': link(ref), 'type': s['type']}
    try: m = lit.cite(ref)
    except SystemExit as e: return ref, {'title': s['title'], 'by': '', 'where': '', 'year': s.get('year'), 'url': f'https://doi.org/{ref}' if ref.startswith('10.') else link(ref, {'pmcid': ref} if ref.startswith('PMC') else {'pmid': ref}), 'type': s['type'], 'unresolved': str(e)[:120]}
    out = {'title': m['title'] or s['title'], 'by': authors(m['authors']), 'where': m['journal'], 'year': int(m['year']) if str(m['year']).isdigit() else s.get('year'), 'url': link(ref, m), 'type': s['type'], 'doi': m['doi'], 'pmid': m['pmid'], 'pmcid': m['pmcid']}
    bad = [u for u in m['updates'] if re.search('retract|withdraw', u, re.I)]
    if m['updates']: out['updates'] = m['updates']
    if bad: out['retracted'] = True
    return ref, {k: v for k, v in out.items() if v not in (None, '')} | {'by': out['by'], 'where': out['where']}


if __name__ == '__main__':
    path = os.path.join(HERE, 'library.json'); old = json.load(open(path))['sources'] if os.path.exists(path) else {}
    want = {}
    for f in sorted(glob.glob(os.path.join(HERE, 'plants', '*.json'))):
        for s in json.load(open(f, encoding='utf8'))['sources'].values(): want.setdefault(s['ref'], s)
    for v in json.load(open(os.path.join(HERE, 'color.json'), encoding='utf8')).values():
        for r, s in v['sources'].items(): want.setdefault(r, s)
    for r, s in json.load(open(os.path.join(HERE, 'fading.json'), encoding='utf8'))['sources'].items(): want.setdefault(r, s)
    for r, s in json.load(open(os.path.join(HERE, 'side.json'), encoding='utf8'))['sources'].items(): want.setdefault(r, s)
    fresh = '--fresh' in sys.argv; todo = [(r, s) for r, s in want.items() if fresh or r not in old or 'unresolved' in old[r]]
    with ThreadPoolExecutor(5) as ex: got = dict(ex.map(one, todo))
    lib = {r: got.get(r) or old[r] for r in sorted(want)}
    json.dump({'checked': time.strftime('%Y-%m-%d', time.gmtime()), 'sources': lib}, open(path, 'w'), indent=1, ensure_ascii=False)
    print(len(lib), 'sources,', len(todo), 'looked up,', sum('unresolved' in v for v in lib.values()), 'unresolved')
    for r, v in lib.items():
        if v.get('retracted') or v.get('updates'): print('NOTICE', r, v.get('updates'), v['title'][:90])
