"""Resumable official archive canonical + independent sitemap audit.
Respect robots, bounded requests, checkpoint after each batch; no invented URLs.
"""
import argparse, json, os, time, re, io
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from xml.etree import ElementTree as ET
from collect import ROOT, BLOG, Client, blog_url, parse_archive, parse_article, merge, reconcile, atomic_json, now, valid_url, BLOG_PATH

def sitemap_audit(client, index, previous=None):
    result={'checked_at':now(),'index_url':'https://developers.google.com/sitemap.xml','children_total':0,'children_ok':0,'children_failed':[], 'sitemap_urls':[], 'status':'Error'}
    try:
        raw=client.get(result['index_url']); root=ET.fromstring(raw)
        children=list(dict.fromkeys(x.text.strip() for x in root.findall('.//{*}loc') if x.text and valid_url(x.text.strip())))
        if root.tag.split('}')[-1]!='sitemapindex' or not children:raise ValueError('Sitemap index not returned')
        result['children_total']=len(children)
        known=set()
        def one(u):
            try:
                raw=client.get(u,limit=52*1024*1024)
                candidates=set();root_tag=None
                for event,elem in ET.iterparse(io.BytesIO(raw),events=('start','end')):
                    if root_tag is None and event=='start':root_tag=elem.tag.split('}')[-1]
                    if event=='end' and elem.tag.split('}')[-1]=='url':
                        loc=elem.find('{*}loc')
                        b=blog_url(loc.text.strip()) if loc is not None and loc.text else None
                        if b:candidates.add(b)
                        elem.clear()
                if root_tag!='urlset':raise ValueError('Expected sitemap URL set')
                return u,candidates,None
            except Exception as ex:return u,set(),str(ex)[:160]
        with ThreadPoolExecutor(max_workers=2) as pool:
            for u,urls,err in pool.map(one,children):
                if err:result['children_failed'].append({'url':u,'error':err})
                else:result['children_ok']+=1;known.update(urls)
                print('Sitemap child',result['children_ok']+len(result['children_failed']),'/',len(children),err if err else 'ok',flush=True)
        result['sitemap_urls']=sorted(known)
        indexed={r['url'] for r in index};result['overlap']=len(indexed&known)
        result['sitemap_only']=sorted(known-indexed);result['archive_unmatched_count']=len(indexed-known)
        result['year_rows']=[]
        for year in sorted({BLOG_PATH.match(urlparse(u).path)[1] for u in indexed|known}):
            ai={u for u in indexed if '/'+year+'/' in u};si={u for u in known if '/'+year+'/' in u}
            result['year_rows'].append(dict(year=int(year),archive_listed=len(ai),sitemap_observed=len(si),overlap=len(ai&si),sitemap_only=len(si-ai),archive_not_observed=len(ai-si)))
        result['status']='Reconciled' if result['children_ok']==len(children) else 'Partial' if result['children_ok'] else 'Unavailable'
    except Exception as ex:result['error']=str(ex)[:240]
    result['finished_at']=now();return result

def sitemap_summary(s):
    return f"Independent sitemap: {s['status']}; {s['children_ok']}/{s['children_total']} child XML files parsed; {len(s['sitemap_urls'])} article candidates; {s.get('overlap',0)} matches with archive; {len(s.get('sitemap_only',[]))} sitemap-only URLs. Unmatched archive URLs are not proof of missing sitemap entries unless every child was parsed."

def resolve_sitemap_candidate(client,url):
    raw=client.get(url+'?hl=en')
    soup=BeautifulSoup(raw,'html.parser');canonical=soup.select_one('link[rel=canonical]')
    target=blog_url(canonical.get('href','')) if canonical else None
    if not target:raise ValueError('Sitemap candidate has no official blog canonical')
    r=parse_article(raw if target==url else client.get(target+'?hl=en'),{'url':target})
    r['sitemap_discovery']='Independent sitemap candidate absent from archive navigation'
    if target!=url:r['sitemap_aliases']=[url]
    return r,dict(observed_url=url,canonical_url=target,state='Distinct official canonical' if target==url else 'Verified sitemap alias',checked_at=now())

def audit(output,limit=1600,sitemap=False,workers=3):
    data=json.loads(output.read_text(encoding='utf8'));client=Client()
    index=parse_archive(client.get(BLOG+'?hl=en'))
    records=merge(data['records'],index,now())
    by={r['url']:r for r in records if r['source']=='blog'}
    todo=[r for r in index if by.get(r['url'],{}).get('canonical_state')!='Exact rel=canonical match']
    todo.sort(key=lambda r:(bool(by.get(r['url'],{}).get('article_attempt_at')),by.get(r['url'],{}).get('article_attempt_at',''),r['date']))
    todo=todo[:limit]; errors=[]; done=0
    def check(r):
        try:return parse_article(client.get(r['url']+'?hl=en'),r),r['url'],None
        except Exception as ex:return None,r['url'],str(ex)[:240]
    def checkpoint():
        nonlocal records
        a=reconcile(index,records,now(),errors,(data.get('archive_reconciliation') or {}).get('sitemap_status'))
        if data.get('archive_reconciliation',{}).get('sitemap_audit'):a['sitemap_audit']=data['archive_reconciliation']['sitemap_audit']
        a['errors']=[dict(url=r['url'],error=r['article_error']) for r in records if r['source']=='blog' and r.get('article_error') and r.get('canonical_state')!='Exact rel=canonical match']
        data['records']=records;data['archive_reconciliation']=a
        for s in data['sources']:
            own=[r for r in records if r['source']==s['id']];s['records']=len(own)
            if own:s['oldest']=min(r['date'] for r in own);s['newest']=max(r['date'] for r in own)
        atomic_json(output,data);print(f'Checkpoint: {done}/{len(todo)} attempted, {a["canonical_verified"]} verified, {a["pending"]} pending, {len(errors)} errors',flush=True)
    if sitemap:
        from sitemap_stream import stream_audit
        s=stream_audit(client,index,ROOT/'.gsi-private/sitemap-audit.json');data.setdefault('archive_reconciliation',{})['sitemap_audit']=s;data['archive_reconciliation']['sitemap_status']=sitemap_summary(s)
        checkpoint()
        # Do not invent a title/date from a sitemap slug. Directly check candidates
        # absent from archive navigation before importing any additional article.
        verified_extra=[];extra_errors=[];dispositions=[]
        for url in s.get('sitemap_only',[]):
            try:r,disposition=resolve_sitemap_candidate(client,url);verified_extra.append(r);dispositions.append(disposition)
            except Exception as e:extra_errors.append({'url':url,'error':str(e)[:240]})
            if len(verified_extra)+len(extra_errors)>=100:break
        records=merge(records,verified_extra,now())
        s['sitemap_only_verified']=len(verified_extra);s['sitemap_only_errors']=extra_errors;s['sitemap_only_disposition']=dispositions
        data['archive_reconciliation']['sitemap_audit']=s;checkpoint()
    # Maintain a modest bounded pool and checkpoint every 20 results. A single
    # rate-limited Client spaces all request starts, even with concurrent reads.
    good=[];failed={}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for f in as_completed([pool.submit(check,r) for r in todo]):
            r,u,e=f.result();done+=1
            if r:good.append(r)
            else:errors.append({'url':u,'error':e});failed[u]=e
            if done%20==0 or done==len(todo):
                records=merge(records,good,now())
                for r in records:
                    if r['url'] in failed:r.update(article_attempt_at=now(),article_error=failed[r['url']])
                good=[];failed={};checkpoint()
    return 0 if not errors else 2
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=ROOT/'public/data/updates.json');p.add_argument('--limit',type=int,default=1600);p.add_argument('--sitemap',action='store_true');p.add_argument('--workers',type=int,choices=range(1,13),default=4);a=p.parse_args()
    from file_mutex import FileMutex
    lock=FileMutex(a.output.with_suffix('.lock'))
    if not lock.acquire():raise SystemExit('Another collector or archive audit is running')
    try:raise SystemExit(audit(a.output,a.limit,a.sitemap,a.workers))
    finally:lock.release()
