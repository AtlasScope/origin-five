#!/usr/bin/env python3
"""lit: one evidence tool for the Origin Five research record.

Every number in research/plants/*.json carries a verbatim quote. This tool finds
sources, reads full text (tables included), and answers one question strictly:
does this exact quote occur in this source?  Standard library only, except the
optional `fdc`, `sr` and `range` commands, which read bulk files prepared
separately (see research/README.md).

  lit.py search "clitoria ternatea AND anthocyanin AND pH" [-n 15]
  lit.py epmc   "Garcinia indica garcinol stability" [-n 15]
  lit.py cite   PMID|PMCID|DOI            ids, citation, retraction check
  lit.py abs    PMID|PMCID|DOI
  lit.py full   PMID|PMCID|DOI [--grep RE] [--ctx 240] [--tables] [--table 2] [--outline]
  lit.py web    URL [--grep RE] [--ctx 240]      HTML or PDF, as text
  lit.py oa     DOI                       open copies of a paper
  lit.py cfr    21 73.69                  current eCFR text of a section
  lit.py grn    273                       GRAS notice row and FDA response letter
  lit.py check  SOURCE "verbatim quote"   SOURCE = PMID|PMCID|DOI|URL|cfr:21/73.69|grn:273
                For a table cell use tokens split by " | ": "Ascorbic acid | 283"
  lit.py fdc    "finger lime"             US branded labels naming it (regex)
  lit.py sr     "sweet potato"            USDA analytic nutrient values
  lit.py range  "Clitoria ternatea"       Kew WCVP native and introduced regions
"""
import argparse, fcntl, functools, gzip, hashlib, html, json, os, re, subprocess, sys, time, unicodedata
import urllib.error, urllib.parse, urllib.request, zlib
import xml.etree.ElementTree as ET

CACHE = os.environ.get('LIT_CACHE', os.path.expanduser('~/.cache/lit'))
BULK = os.environ.get('LIT_BULK', '')
UA = 'Mozilla/5.0 (compatible; lit-research-client/1.0)'
os.makedirs(CACHE, exist_ok=True)
GAP = {'eutils.ncbi.nlm.nih.gov': 0.45, 'pubchem.ncbi.nlm.nih.gov': 1.2, 'www.ncbi.nlm.nih.gov': 0.5}


def _throttle(host):
    path = os.path.join(CACHE, 'lock-' + re.sub(r'\W', '_', host))
    with open(path, 'a+') as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        fh.seek(0)
        try: last = float(fh.read() or 0)
        except ValueError: last = 0
        wait = last + GAP.get(host, 0.15) - time.time()
        if wait > 0: time.sleep(wait)
        fh.seek(0); fh.truncate(); fh.write(str(time.time()))


def fetch(url, accept='*/*', tries=4, fresh=False):
    """GET with a disk cache. Returns (bytes, content_type, final_url)."""
    key = os.path.join(CACHE, hashlib.sha256((url + accept).encode()).hexdigest()[:32])
    if not fresh and os.path.exists(key + '.body'):
        meta = json.load(open(key + '.json'))
        return open(key + '.body', 'rb').read(), meta['type'], meta['final']
    # Remember for six hours that a server has nothing at this address, so audits do not ask again for every quote.
    if not fresh and os.path.exists(key + '.miss') and time.time() - os.path.getmtime(key + '.miss') < 21600: raise SystemExit(f"FETCH FAILED {url}: {open(key + '.miss').read()} (remembered)")
    err = None
    for i in range(tries):
        _throttle(urllib.parse.urlparse(url).netloc)
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': accept, 'Accept-Encoding': 'gzip, deflate', 'Accept-Language': 'en-US,en;q=0.8'})
            with urllib.request.urlopen(req, timeout=45) as r:
                body = r.read(); enc = (r.headers.get('Content-Encoding') or '').lower()
                if enc == 'gzip' or body[:2] == b'\x1f\x8b': body = gzip.decompress(body)
                elif enc == 'deflate':
                    try: body = zlib.decompress(body)
                    except zlib.error: body = zlib.decompress(body, -15)
                ctype = r.headers.get('Content-Type') or ''
                with open(key + '.body', 'wb') as fh: fh.write(body)
                json.dump({'type': ctype, 'final': r.geturl(), 'url': url, 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}, open(key + '.json', 'w'))
                return body, ctype, r.geturl()
        except urllib.error.HTTPError as e:
            err = e
            if e.code in (400, 401, 403, 404, 410): break
        except Exception as e:  # network hiccup: back off and retry
            err = e
        if i < tries - 1: time.sleep(1.2 * (2 ** i))
    if isinstance(err, urllib.error.HTTPError) and err.code not in (408, 429, 502, 503, 504):
        with open(key + '.miss', 'w') as fh: fh.write(str(err))
    raise SystemExit(f'FETCH FAILED {url}: {err}')


def jget(url): return json.loads(fetch(url, 'application/json')[0].decode('utf8', 'replace'))


def ids(ref):
    """Resolve any identifier to {pmid, pmcid, doi} using Europe PMC, then NCBI."""
    ref = ref.strip().rstrip('.')
    ref = re.sub(r'^https?://(dx\.)?doi\.org/', '', ref)
    ref = re.sub(r'^https?://pubmed\.ncbi\.nlm\.nih\.gov/(\d+).*', r'\1', ref)
    m = re.search(r'(PMC\d+)', ref, re.I)
    if m: q = 'PMCID:' + m.group(1).upper(); out = {'pmcid': m.group(1).upper()}
    elif re.fullmatch(r'(pmid:?\s*)?\d{4,9}', ref, re.I):
        n = re.sub(r'\D', '', ref); q = f'EXT_ID:{n} AND SRC:MED'; out = {'pmid': n}
    elif ref.startswith('10.'): q = f'DOI:"{ref}"'; out = {'doi': ref}
    else: raise SystemExit(f'Not a PMID, PMCID or DOI: {ref}')
    try:
        r = jget('https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&resultType=core&query=' + urllib.parse.quote(q))
        for x in r.get('resultList', {}).get('result', []):
            if out.get('doi') and (x.get('doi') or '').lower() != out['doi'].lower(): continue
            for a, b in (('pmid', 'pmid'), ('pmcid', 'pmcid'), ('doi', 'doi')):
                if x.get(b): out.setdefault(a, x[b])
            out['_core'] = x; break
    except SystemExit: pass
    return out


def cite(ref):
    i = ids(ref); x = i.get('_core') or {}
    cr = {}
    if i.get('doi'):
        try: cr = jget('https://api.crossref.org/works/' + urllib.parse.quote(i['doi']))['message']
        except SystemExit: pass
    au = x.get('authorString') or ', '.join(f"{a.get('family','')} {''.join(w[0] for w in a.get('given','').split())}".strip() for a in cr.get('author', []))
    j = (x.get('journalInfo') or {}).get('journal', {}).get('title') or (cr.get('container-title') or [''])[0]
    yr = x.get('pubYear') or str(((cr.get('issued') or {}).get('date-parts') or [['']])[0][0])
    types = (x.get('pubTypeList') or {}).get('pubType', [])
    types = [types] if isinstance(types, str) else types
    flags = [t for t in types if re.search('retract|expression of concern', t, re.I)]
    for u in cr.get('updated-by', []) or []: flags.append(f"{u.get('type')} ({u.get('DOI')})")
    if re.match(r'\s*(retracted|withdrawn)', (x.get('title') or (cr.get('title') or [''])[0]), re.I): flags.append('title says retracted')
    return {'title': re.sub(r'<[^>]+>', '', html.unescape(x.get('title') or (cr.get('title') or [''])[0])).strip().rstrip('.'), 'authors': au, 'journal': html.unescape(j), 'year': yr,
            'doi': i.get('doi') or cr.get('DOI'), 'pmid': i.get('pmid'), 'pmcid': i.get('pmcid'), 'types': types or [cr.get('type')], 'updates': flags,
            'openAccess': x.get('isOpenAccess') == 'Y', 'license': x.get('license')}


def _clean(s): return re.sub(r'[ \t\r\f\v\u00a0\u2009\u202f\u2002\u2003]+', ' ', s)


def _text(el):
    return _clean(''.join(el.itertext())).replace('\n', ' ').strip()


def jats(ref):
    """Full text as [(section, text)] and tables as [{label, caption, rows, foot}]."""
    i = ids(ref) if not re.fullmatch(r'PMC\d+', ref) else {'pmcid': ref}
    pmc = i.get('pmcid')
    if not pmc: return None
    root = None
    for url in (f'https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc}/fullTextXML', f'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id={pmc[3:]}&rettype=xml'):
        try:
            raw = fetch(url, 'application/xml', tries=3)[0].decode('utf8', 'replace')
            raw = re.sub(r'<!DOCTYPE[^>]*(\[[^\]]*\])?[^>]*>', '', raw)
            root = ET.fromstring(raw)
            if root.find('.//body') is not None: break
        except (SystemExit, ET.ParseError): root = None
    if root is None or root.find('.//body') is None: return None
    secs, tables = [], []
    for t in root.iter('table-wrap'):
        rows = []
        for tr in t.iter('tr'):
            cells = []
            for c in list(tr):
                if c.tag in ('td', 'th'):
                    cells.append(_text(c)); cells += [''] * (int(re.sub(r'\D', '', c.get('colspan') or '1') or 1) - 1)
            rows.append(cells)
        cap = t.find('caption'); foot = t.find('table-wrap-foot'); lab = t.find('label')
        tables.append({'label': _text(lab) if lab is not None else '', 'caption': _text(cap) if cap is not None else '', 'rows': rows, 'foot': _text(foot) if foot is not None else ''})
    ab = root.find('.//abstract')
    if ab is not None: secs.append(('Abstract', _text(ab)))
    def walk(sec, path):
        ti = sec.find('title'); name = path + ([_text(ti)] if ti is not None and _text(ti) else [])
        buf = []
        for ch in list(sec):
            if ch.tag == 'sec': 
                if buf: secs.append((' > '.join(name) or 'Body', '\n'.join(buf))); buf = []
                walk(ch, name)
            elif ch.tag in ('title', 'table-wrap'): continue
            elif ch.tag == 'fig': buf.append('[Figure] ' + _text(ch))
            else:
                t = _text(ch)
                if t: buf.append(t)
        if buf: secs.append((' > '.join(name) or 'Body', '\n'.join(buf)))
    walk(root.find('.//body'), [])
    return {'pmcid': pmc, 'sections': secs, 'tables': tables}


def abstract(ref):
    i = ids(ref); x = i.get('_core') or {}
    t = x.get('abstractText')
    if not t and i.get('pmid'):
        t = fetch(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id={i['pmid']}&rettype=abstract&retmode=text")[0].decode('utf8', 'replace')
    return re.sub(r'<[^>]+>', '', html.unescape(t or ''))


def webtext(url):
    body, ctype, final = fetch(url)
    if body[:5] == b'%PDF-' or 'pdf' in ctype.lower():
        # Threads read the same PDF at once, so the file on disk is never touched: the bytes go in through stdin.
        try: txt = subprocess.run(['pdftotext', '-layout', '-', '-'], input=body, capture_output=True, timeout=90).stdout.decode('utf8', 'replace')
        except FileNotFoundError: raise SystemExit('pdftotext is not installed')
        return re.sub(r'(\w)-\n\s*(\w)', r'\1\2', txt)
    t = body.decode('utf8', 'replace')
    t = re.sub(r'(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>', ' ', t)
    t = re.sub(r'(?i)</?(p|div|tr|li|h\d|br|table|section|dt|dd)[^>]*>', '\n', t); t = re.sub(r'(?i)</t[dh]>', ' | ', t)
    return re.sub(r'\n\s*\n+', '\n', _clean(html.unescape(re.sub(r'<[^>]+>', '', t))))


def cfr(title, section):
    part = section.split('.')[0]
    date = [t for t in jget('https://www.ecfr.gov/api/versioner/v1/titles.json')['titles'] if t['number'] == int(title)][0]['up_to_date_as_of']
    raw = fetch(f'https://www.ecfr.gov/api/versioner/v1/full/{date}/title-{title}.xml?part={part}&section={section}', 'application/xml')[0].decode('utf8', 'replace')
    return date, _clean(re.sub(r'\n+', '\n', html.unescape(re.sub(r'<[^>]+>', ' ', raw)))).strip()


def grn(n):
    page = fetch(f'https://www.hfpappexternal.fda.gov/scripts/fdcc/index.cfm?set=GRASNotices&id={n}')[0].decode('utf8', 'replace')
    letter = [html.unescape(u) for u, x in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', page, re.S) if re.search(r'no questions|ceased|does not provide|response', re.sub('<[^>]+>', '', x), re.I)]
    txt = webtext(f'https://www.hfpappexternal.fda.gov/scripts/fdcc/index.cfm?set=GRASNotices&id={n}')
    m = re.search(r'GRAS Notice \(GRN\) No\..*?(?=Page Last Updated|Links on this page|Note: If you need|$)', txt, re.S)
    out = '[Inventory row]\n' + (m.group(0) if m else txt)[:4000]
    for u in letter[:1]:
        try: out += f'\n\n[FDA letter {u}]\n' + webtext(u)
        except SystemExit as e: out += f'\n\n[FDA letter {u}] not readable: {e}'
    return out


SUBS = {'\u2212': '-', '\u2013': '-', '\u2014': '-', '\u2010': '-', '\u2011': '-', '\u2019': "'", '\u2018': "'", '\u201c': '"', '\u201d': '"', '\u00d7': 'x', '\u03bc': 'u', '\u00b5': 'u', '\u2032': "'", '\u2033': '"', '\u00b7': '.', '\u22c5': '.', '\u2215': '/', '\u2044': '/'}


def norm(s):
    s = unicodedata.normalize('NFKC', ''.join(SUBS.get(c, c) for c in s)).lower()
    s = ''.join(SUBS.get(c, c) for c in s)
    return re.sub(r'\s+', '', s)


@functools.lru_cache(maxsize=48)
def corpus(source):
    """[(where, text)] for a source reference, plus parsed tables."""
    s = source.strip()
    if s.startswith('cfr:'):
        t, sec = s[4:].split('/'); d, x = cfr(t, sec); return [(f'{t} CFR {sec} as of {d}', x)], []
    if s.startswith('grn:'): return [(f'GRN {s[4:]}', grn(s[4:]))], []
    if re.match(r'https?://', s) and not re.search(r'doi\.org/10\.|pubmed\.ncbi|/PMC\d+', s): return [(s, webtext(s))], []
    out, tabs = [], []
    j = jats(s)
    if j: out = [(f'full text: {a}', b) for a, b in j['sections']]; tabs = j['tables']
    a = abstract(s)
    if a: out.append(('abstract', a))
    c = cite(s)
    if c['title']: out.append(('title', c['title']))
    return out, tabs


def check(source, quote):
    texts, tabs = corpus(source)
    if ' | ' in quote:
        toks = [norm(t) for t in quote.split(' | ') if t.strip()]
        for t in tabs:
            head = norm(t['label'] + t['caption'] + t['foot'] + ''.join(''.join(r) for r in t['rows'][:3]))
            for r in t['rows']:
                cells = [norm(c) for c in r]
                hits = [any(k == c or (len(k) > 2 and k in c) for c in cells) for k in toks]
                if hits and hits[0] is not None and sum(hits) >= max(1, len(toks) - 2) and all(h or k in head for h, k in zip(hits, toks)):
                    return {'ok': True, 'where': 'table: ' + (t['label'] or t['caption'][:60]), 'mode': 'table row'}
        for w, x in texts:
            for line in x.split('\n'):
                n = norm(line)
                if all(k in n for k in toks): return {'ok': True, 'where': w, 'mode': 'row of text'}
        return {'ok': False}
    parts = [norm(p) for p in re.split(r'\s*(?:\[\u2026\]|\[\.\.\.\]|\u2026|\.\.\.)\s*', quote) if norm(p)]
    if not parts or sum(len(p) for p in parts) < 12: return {'ok': False, 'why': 'quote too short to be evidence'}
    for w, x in texts:
        n = norm(x); pos = 0
        for p in parts:
            pos = n.find(p, pos)
            if pos < 0: break
            pos += len(p)
        else: return {'ok': True, 'where': w, 'mode': 'verbatim'}
    allt = norm('\n'.join(x for _, x in texts))
    if all(p in allt for p in parts): return {'ok': True, 'where': 'across sections', 'mode': 'verbatim'}
    for t in tabs:
        blob = norm(t['label'] + t['caption'] + t['foot'])
        if all(p in blob for p in parts): return {'ok': True, 'where': 'table note: ' + t['label'], 'mode': 'verbatim'}
    k = parts[0][:24]; near = [x[max(0, i - 60):i + 200] for _, x in texts for i in [norm(x).find(k)] if i >= 0]
    return {'ok': False, 'why': 'not found', 'near': near[:1]}


def grep(texts, rx, ctx):
    n = 0
    for w, x in texts:
        for m in re.finditer(rx, x, re.I):
            a, b = max(0, m.start() - ctx), min(len(x), m.end() + ctx)
            print(f'[{w}] …{x[a:b]}…\n'.replace('\n\n', '\n')); n += 1
            if n >= 25: print('(first 25 hits)'); return
    if not n: print('no hits')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('cmd'); p.add_argument('args', nargs='*')
    p.add_argument('-n', type=int, default=15); p.add_argument('--grep'); p.add_argument('--ctx', type=int, default=240)
    p.add_argument('--tables', action='store_true'); p.add_argument('--table', type=int); p.add_argument('--outline', action='store_true'); p.add_argument('--max', type=int, default=14000)
    p.add_argument('--sort', default='relevance')
    a = p.parse_args(); c, x = a.cmd, a.args
    if c == 'search':
        r = jget(f'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax={a.n}&sort={a.sort}&term=' + urllib.parse.quote(x[0]))['esearchresult']
        print(f"{r['count']} PubMed records")
        if r['idlist']:
            s = jget('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&retmode=json&id=' + ','.join(r['idlist']))['result']
            for i in r['idlist']:
                d = s[i]; pmc = next((z['value'] for z in d.get('articleids', []) if z['idtype'] == 'pmc'), '')
                print(f"PMID {i} {pmc or '(no PMC)'} | {d['pubdate'][:4]} | {d['source']} | {html.unescape(d['title'])} [{', '.join(t for t in d.get('pubtype', []) if t != 'Journal Article')}]")
    elif c == 'epmc':
        r = jget(f'https://www.ebi.ac.uk/europepmc/webservices/rest/search?format=json&pageSize={a.n}&query=' + urllib.parse.quote(x[0]))
        print(r['hitCount'], 'Europe PMC records')
        for d in r['resultList']['result']: print(f"{d.get('source')}:{d.get('id')} {d.get('pmcid','(no PMC)')} | {d.get('pubYear')} | {d.get('journalTitle','')} | {d.get('title','')} | doi:{d.get('doi','')}")
    elif c == 'cite': print(json.dumps(cite(x[0]), indent=1, ensure_ascii=False))
    elif c == 'abs': print(abstract(x[0]) or 'no abstract')
    elif c == 'full':
        j = jats(x[0])
        if not j: raise SystemExit('No machine-readable full text in PMC. Try `oa DOI`, then `web URL`. Otherwise cite the abstract and say so.')
        if a.outline:
            for s, t in j['sections']: print(f'{len(t):6d}  {s}')
            for k, t in enumerate(j['tables'], 1): print(f"table {k}: {t['label']} {t['caption'][:140]}")
        elif a.tables or a.table:
            for k, t in enumerate(j['tables'], 1):
                if a.table and k != a.table: continue
                print(f"### table {k}: {t['label']} {t['caption']}")
                for r in t['rows'][:90]: print(' | '.join(r))
                if t['foot']: print('note:', t['foot'])
        elif a.grep: grep(j['sections'] + [(f"table: {t['label']}", '\n'.join(' | '.join(r) for r in t['rows'])) for t in j['tables']], a.grep, a.ctx)
        else: print('\n\n'.join(f'## {s}\n{t}' for s, t in j['sections'])[:a.max])
    elif c == 'web':
        t = webtext(x[0]); grep([(x[0][-60:], t)], a.grep, a.ctx) if a.grep else print(t[:a.max])
    elif c == 'oa':
        d = jget('https://api.openalex.org/works/https://doi.org/' + re.sub(r'^https?://(dx\.)?doi\.org/', '', x[0]))
        for l in d.get('locations', []): print(l.get('is_oa'), l.get('pdf_url'), l.get('landing_page_url'), l.get('license'))
    elif c == 'cfr': d, t = cfr(x[0], x[1]); print(f'[as of {d}]\n{t[:a.max]}') if not a.grep else grep([(d, t)], a.grep, a.ctx)
    elif c == 'grn': t = grn(x[0]); grep([('GRN ' + x[0], t)], a.grep, a.ctx) if a.grep else print(t[:a.max])
    elif c == 'check':
        r = check(x[0], x[1]); print(('MATCH ' if r['ok'] else 'NO MATCH ') + json.dumps(r, ensure_ascii=False)); sys.exit(0 if r['ok'] else 1)
    elif c in ('fdc', 'sr', 'range'):
        import bulk; getattr(bulk, c)(' '.join(x), a)
    else: p.print_help()


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); main()
