#!/usr/bin/env python3
"""Open every source link in the compiled records and say which ones answer.

Usage: python3 research/tools/links.py [--write research/links.json] [plant ...]

A publisher that refuses automated requests (401, 403, 405, 429, 503) is reported as "refuses robots",
not as broken: a reader's browser usually opens it. "Broken" means 404, 410 or a name that does not
exist. "No answer" means the site hung up or timed out twice, which can be this machine. DOI links are first checked against the DOI registry, which does answer robots.
"""
import collections, concurrent.futures as cf, glob, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
HEAD = {'User-Agent': 'Mozilla/5.0 (compatible; literature-tool)', 'Accept': 'text/html,application/pdf,*/*'}
REFUSED = {401, 403, 405, 406, 418, 429, 451, 503}


def ask(url, method='GET'):
    r = urllib.request.Request(url, headers=HEAD, method=method)
    with urllib.request.urlopen(r, timeout=25) as f:
        f.read(2048); return f.status, f.geturl()


def look(url):
    m = re.match(r'https://doi\.org/(10\..+)', url)
    if m:
        try: return 'ok', json.load(urllib.request.urlopen(urllib.request.Request('https://doi.org/api/handles/' + urllib.parse.quote(m.group(1), safe='/()<>;:._-'), headers=HEAD), timeout=25)).get('responseCode') == 1 and 'registered DOI'
        except urllib.error.HTTPError as e:
            if e.code == 404: return 'broken', 'DOI not registered'
        except Exception: pass
    why = ''
    for wait in (0, 4):
        time.sleep(wait)
        try: s, to = ask(url); return 'ok', str(s) if urllib.parse.urlparse(to).netloc == urllib.parse.urlparse(url).netloc else f'{s}, now at {urllib.parse.urlparse(to).netloc}'
        except urllib.error.HTTPError as e:
            if e.code in REFUSED: why = f'{e.code}'; continue
            if e.code in (404, 410): return 'broken', str(e.code)
            why = str(e.code)
        except Exception as e: why = re.sub(r'\s+', ' ', str(e))[:80]
    return ('refuses robots' if why.isdigit() and int(why) in REFUSED else 'server error' if why.isdigit() else 'broken' if 'not known' in why or 'getaddrinfo' in why else 'no answer'), why


def main():
    args = sys.argv[1:]; out = args[args.index('--write') + 1] if '--write' in args else None
    only = [a for a in args if not a.startswith('--') and a != out]; urls = collections.defaultdict(set)
    for f in sorted(glob.glob(os.path.join(ROOT, 'src/data/plants/*.json'))):
        i = os.path.basename(f)[:-5]
        if only and i not in only: continue
        for s in json.load(open(f, encoding='utf8'))['sources'].values(): urls[s['url']].add(i)
    hosts = collections.defaultdict(list)
    for u in urls: hosts[urllib.parse.urlparse(u).netloc].append(u)

    def per_host(us):  # one request at a time per site, with a pause
        got = {}
        for u in us: got[u] = look(u); time.sleep(0.35)
        return got
    seen = {}
    with cf.ThreadPoolExecutor(16) as ex:
        for got in ex.map(per_host, hosts.values()): seen.update(got)
    count = collections.Counter(s for s, _ in seen.values()); print(len(seen), 'links:', dict(count))
    for u, (s, why) in sorted(seen.items()):
        if s in ('broken', 'server error', 'no answer'): print(f'  {s}: {u}  [{why}]  {", ".join(sorted(urls[u]))}')
    if out:
        json.dump({'checked': time.strftime('%Y-%m-%d', time.gmtime()), 'links': len(seen), 'result': dict(count), 'not_ok': {u: list(v) for u, v in sorted(seen.items()) if v[0] != 'ok'}}, open(out, 'w'), indent=1, ensure_ascii=False)
    sys.exit(1 if count['broken'] else 0)


if __name__ == '__main__': main()
