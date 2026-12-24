"""Bounded-memory XML sitemap streaming for unusually large official child files."""
from __future__ import annotations
from urllib.request import Request,urlopen
from urllib.parse import urlparse
from urllib.error import HTTPError
import gzip,time,io
import xml.etree.ElementTree as ET
from collect import Client,USER_AGENT,valid_url,blog_url

class Bounded:
    def __init__(self,reader,limit):self.reader=reader;self.limit=limit;self.total=0
    def read(self,size=-1):
        n=self.reader.read(min(size if size>=0 else 16384,self.limit-self.total+1))
        self.total+=len(n)
        if self.total>self.limit:raise ValueError('Sitemap XML exceeded streaming safety limit')
        return n

def stream_child(client,url,limit=160*1024*1024):
    # Only the official Google sitemap paths in the retrieved index.
    if not valid_url(url) or urlparse(url).hostname!='developers.google.com':raise ValueError('Unexpected sitemap host')
    # Reuse the collector's robots policy, not the entire file.
    from urllib.robotparser import RobotFileParser
    host='https://developers.google.com'
    with client.robots_lock:
        if host not in client.robots:
            rp=RobotFileParser(host+'/robots.txt');rp.parse(client._get(host+'/robots.txt',1024*1024).decode('utf8','replace').splitlines());client.robots[host]=rp
        if not client.robots[host].can_fetch(USER_AGENT,url):raise ValueError('Disallowed by robots policy')
    with client._lock:
        time.sleep(max(0,.35-(time.monotonic()-client._last)));client._last=time.monotonic()
    req=Request(url,headers={'User-Agent':USER_AGENT,'Accept-Encoding':'gzip','Accept-Language':'en'})
    with urlopen(req,timeout=60) as response:
        if not valid_url(response.geturl()):raise ValueError('Unexpected sitemap redirect')
        raw=Bounded(response,24*1024*1024)
        decoded=gzip.GzipFile(fileobj=raw) if response.headers.get('Content-Encoding','').lower()=='gzip' else raw
        stream=Bounded(decoded,limit)
        root=None;urls=set();count=0
        for event,elem in ET.iterparse(stream,events=('start','end')):
            if root is None and event=='start':
                root=elem
                if root.tag.split('}')[-1]!='urlset':raise ValueError('Expected sitemap URL set')
            if event=='end' and elem.tag.split('}')[-1]=='url':
                loc=elem.find('{*}loc')
                b=blog_url(loc.text.strip()) if loc is not None and loc.text else None
                if b:urls.add(b)
                count+=1;root.clear()
        client.requests+=1
        return urls,{'uncompressed_bytes':stream.total,'url_elements':count}

def stream_audit(client,index,checkpoint):
    """Reconcile all advertised children, with a durable checkpoint after each."""
    from concurrent.futures import ThreadPoolExecutor,as_completed
    from pathlib import Path
    import json
    from collect import atomic_json,now,BLOG_PATH
    index_url='https://developers.google.com/sitemap.xml'
    raw=client.get(index_url)
    root=ET.fromstring(raw)
    children={s.findtext('{*}loc'):s.findtext('{*}lastmod') for s in root.findall('.//{*}sitemap') if s.findtext('{*}loc') and valid_url(s.findtext('{*}loc'))}
    if root.tag.split('}')[-1]!='sitemapindex' or not children:raise ValueError('No official sitemap children')
    checkpoint=Path(checkpoint)
    previous=json.loads(checkpoint.read_text(encoding='utf8')) if checkpoint.exists() else {}
    saved={x['url']:x for x in previous.get('child_results',[]) if x.get('success') and x.get('lastmod') and x.get('lastmod')==children.get(x['url'])}
    indexed={r['url'] for r in index}
    started=now()
    def finalize():
        known={u for x in saved.values() if x.get('success') for u in x.get('urls',[])}
        failed=[{'url':u,'error':x.get('error')} for u,x in saved.items() if not x.get('success')]
        ok=sum(x.get('success',False) for x in saved.values())
        result=dict(index_url=index_url,checked_at=started,finished_at=now(),children_total=len(children),children_ok=ok,children_failed=failed,
            children_pending=len(children)-len(saved),sitemap_urls=sorted(known),overlap=len(known&indexed),sitemap_only=sorted(known-indexed),archive_unmatched_count=len(indexed-known),
            status='Reconciled' if ok==len(children) else 'Partial' if ok else 'Unavailable',method='Streaming, 160 MiB decoded / 24 MiB compressed limit per child',child_results=list(saved.values()))
        result['year_rows']=[]
        for year in sorted({BLOG_PATH.match(urlparse(u).path)[1] for u in indexed|known}):
            a={u for u in indexed if '/'+year+'/' in u};s={u for u in known if '/'+year+'/' in u}
            result['year_rows'].append(dict(year=int(year),archive_listed=len(a),sitemap_observed=len(s),overlap=len(a&s),sitemap_only=len(s-a),archive_not_observed=len(a-s)))
        atomic_json(checkpoint,result)
        print(f'Sitemap checkpoint: {len(saved)}/{len(children)} attempted or reused, {ok} parsed, {len(known)} distinct Search Central Blog URLs, {len(known&indexed)} archive matches',flush=True)
        return result
    def one(u):
        try:
            urls,details=stream_child(client,u)
            return dict(url=u,lastmod=children[u],success=True,urls=sorted(urls),**details)
        except Exception as e:return dict(url=u,lastmod=children[u],success=False,error=str(e)[:240],urls=[])
    todo=[u for u in children if u not in saved]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for f in as_completed([pool.submit(one,u) for u in todo]):
            x=f.result();saved[x['url']]=x;finalize()
    return finalize()

if __name__=='__main__':
    import argparse
    from pathlib import Path
    from collect import BLOG,parse_archive,ROOT
    p=argparse.ArgumentParser();p.add_argument('--checkpoint',type=Path,default=ROOT/'.gsi-private/sitemap-audit.json');a=p.parse_args()
    c=Client();index=parse_archive(c.get(BLOG+'?hl=en'))
    r=stream_audit(c,index,a.checkpoint)
    raise SystemExit(0 if r['status']=='Reconciled' else 2)
