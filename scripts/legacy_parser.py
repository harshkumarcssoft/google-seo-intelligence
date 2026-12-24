"""Collect public Google Search announcements. Python standard library only."""
from __future__ import annotations
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urlparse, urljoin, urlunparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SOURCES = [
    dict(id="status", name="Search Status Dashboard", home="https://status.search.google.com/", feed="https://status.search.google.com/incidents.json", format="JSON", purpose="Confirmed ranking notices and rollouts"),
    dict(id="blog", name="Search Central Blog", home="https://developers.google.com/search/blog", feed="https://feeds.feedburner.com/blogspot/amDG", format="RSS", purpose="Official announcements and Search features"),
    dict(id="docs", name="Search documentation", home="https://developers.google.com/search/updates", feed="https://developers.google.com/search/updates/search_docs_updates.rss", format="RSS", purpose="Official documentation changelog"),
]
def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
def date(s):
    if not s: return None
    try: d = datetime.fromisoformat(s.replace("Z","+00:00"))
    except ValueError: d = parsedate_to_datetime(s)
    if d.tzinfo is None: d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00","Z")
class PlainHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.parts=[]; self.links=[]; self.skip=0
    def handle_starttag(self, tag, attrs):
        if tag in ("script","style"): self.skip+=1
        if tag in ("p","br","li","div"): self.parts.append(" ")
        if tag=="a":
            link=dict(attrs).get("href","")
            if link.startswith("https://developers.google.com/search/docs/") and link not in self.links: self.links.append(link)
    def handle_endtag(self,tag):
        if tag in ("script","style") and self.skip: self.skip-=1
        if tag in ("p","li","div"): self.parts.append(" ")
    def handle_data(self,d):
        if not self.skip: self.parts.append(d)
def html_text(s):
    p=PlainHTML(); p.feed(s or ""); p.close()
    return re.sub(r"\s+"," ",unescape("".join(p.parts))).strip(),p.links
def excerpt(s, limit=400):
    if len(s)<=limit:return s
    return s[:limit].rsplit(" ",1)[0]+"…"
def valid_url(s):
    p=urlparse(s or "")
    # Source links must use official Google hosts; no arbitrary schemes.
    return p.scheme=="https" and (p.hostname=="google.com" or (p.hostname or "").endswith(".google.com"))
def normalize(s):
    return re.sub(r"[^a-z0-9]+"," ",s.lower()).strip()
def topics(title,body,kind):
    if kind=="algorithm": return ["Algorithm"]
    # Prefer headline; use the body only if the headline does not identify a topic.
    rules=[
        ("AI Search",r"\b(ai mode|ai overview|generative ai|ai search|artificial intelligence|ai optimization|ai features|ai-powered)\b"),
        ("Local SEO",r"\b(local (?:search|seo|ranking|business|results)|business profile|google maps|localbusiness)\b"),
        ("Technical SEO",r"\b(crawl\w*|index\w*|robots\.txt|sitemap\w*|canonical\w*|hreflang|structured data|schema|core web vitals|javascript seo|mobile.first|redirect\w*|http status)\b"),
        ("Content & Policy",r"\b(spam polic\w*|content quality|helpful content|content guideline\w*|title link\w*|meta description\w*|e-e-a-t|duplicate content|ugc|internal link\w*|site reputation abuse)\b"),
        ("Tools",r"\b(search console|analytics|pagespeed|lighthouse|rich results test|google trends|api|url inspection)\b"),
        ("Search",r"\b(search feature\w*|search results|search appearance|rich result\w*|snippet\w*|search experience|search update\w*|discover|carousel|supplier|aggregator)\b"),
    ]
    for s in (title.lower(),body.lower()):
        found=[name for name,pat in rules if re.search(pat,s)]
        if found: return found
    return ["Search"]
def change_type(title):
    t=title.lower()
    if re.search(r"\b(remove[ds]?|deprecat\w+|retire[ds]?)\b",t):return "Removal mentioned"
    if re.search(r"\b(new|publish\w*|launch\w*)\b",t):return "New guidance mentioned"
    return "Documentation update"
def base_record(source,key,title,body,link,published,kind,links=None):
    return dict(id=source+"-"+sha256(key.encode()).hexdigest()[:18],title=title,summary=excerpt(body),url=link,date=published,kind=kind,topics=topics(title,body,kind),source=source,verification="Official Google",importance="High" if kind=="algorithm" else "Normal",status="Published",related=links or [],change_type=change_type(title) if kind=="documentation" else None)
def parse_feed(raw,source):
    root=ET.fromstring(raw)
    items=root.findall(".//item")
    if not items: items=root.findall(".//{*}entry")
    if not items: raise ValueError("Feed has no entries; retained previous data.")
    records=[]
    def field(el,*names):
        for n in names:
            nd=el.find(n)
            if nd is not None and nd.text: return nd.text.strip()
        return ""
    for item in items:
        title=field(item,"title","{*}title")
        link=field(item,"link","{*}link")
        if not link:
            nd=item.find("{*}link"); link=nd.get("href","") if nd is not None else ""
        published=date(field(item,"pubDate","{*}published","{*}updated"))
        raw_desc=field(item,"description","{*}summary","{*}content")
        body,links=html_text(raw_desc)
        if not (title and published and valid_url(link)):continue
        key=field(item,"guid","{*}id") or f"{published[:10]}|{normalize(title)}|{link}"
        records.append(base_record(source,key,title,body,link,published,"documentation" if source=="docs" else "announcement",links))
    if not records: raise ValueError("No valid Google records in feed.")
    return records
def parse_status(raw):
    entries=json.loads(raw)
    if not isinstance(entries,list):raise ValueError("Unexpected status schema")
    records=[]
    for e in entries:
        if e.get("service_name")!="Ranking":continue
        title=e.get("external_desc",""); updates=e.get("updates",[])
        if not title or not e.get("id") or not updates: continue
        ordered=sorted(updates,key=lambda u:u.get("when",u.get("created","")))
        messages=[str(u.get("text","")) for u in ordered]
        latest=messages[-1]
        text_all=" ".join(messages).lower()
        if not re.search(r"\b(core update|spam update|ranking update|algorithm update|ranking change)\b",title.lower()+" "+text_all):continue
        start_notice=next((u for u in ordered if re.search(r"\b(released|began|started|rolling out|rollout (?:has )?begun|rollout (?:has )?started)\b",u.get("text",""),re.I) and not re.search(r"scheduled to be released|will be released|preannounc|pre-announc",u.get("text",""),re.I)),None)
        end=date(e.get("end"))
        pre=bool(re.search(r"pre.?announc|scheduled to be released|will be released",text_all))
        if end: status="Completed"
        elif start_notice: status="Rolling out"
        elif pre: status="Pre-announced"
        else: status="Notice"
        # The incident's begin can be notice publication, not the true rollout start.
        start=date(start_notice.get("when") or start_notice.get("created")) if start_notice else (date(e.get("begin")) if end and not pre else None)
        link=urljoin(SOURCES[0]["home"],e.get("uri","incidents/"+e["id"]))
        if not valid_url(link):continue
        published=date(e.get("created") or e.get("begin"))
        if not published:continue
        r=base_record("status",e["id"],title,latest,link,published,"algorithm")
        r.update(status=status,start=start,end=end,updated=date(e.get("modified")),events=[dict(date=date(u.get("when") or u.get("created")),summary=excerpt(u.get("text",""),300)) for u in ordered])
        records.append(r)
    return records
def fetch(source):
    req=Request(source["feed"],headers={"User-Agent":"GoogleSEOIntelligence/1.0 (public-feed reader)", "Accept":"application/json, application/rss+xml, application/xml, text/xml"})
    with urlopen(req,timeout=45) as response:
        data=response.read(8*1024*1024+1)
    if len(data)>8*1024*1024:raise ValueError("Feed exceeded 8 MiB safety limit")
    return parse_status(data) if source["id"]=="status" else parse_feed(data,source["id"])
def merge(previous, incoming, checked):
    records={r["id"]:r for r in previous}
    # Preserve each distinct item even if documentation entries share a month anchor.
    keys={(r["date"][:10],normalize(r["title"])):r["id"] for r in previous}
    for r in incoming:
        old_id=keys.get((r["date"][:10],normalize(r["title"])))
        if old_id and old_id!=r["id"]:
            old=records[old_id]
            # Prefer algorithm status source over parallel blog notices.
            if old["kind"]=="algorithm" and r["kind"]!="algorithm": continue
            if r["kind"]=="algorithm" and old["kind"]!="algorithm":records.pop(old_id)
            else:r["id"]=old_id
        old=records.get(r["id"],{})
        r["first_seen"]=old.get("first_seen",checked)
        history=old.get("revisions",[])
        if old and any(old.get(k)!=r.get(k) for k in ("title","summary","status","end","change_type","related")):
            history=history+[dict(observed=checked,title=old["title"],summary=old["summary"],status=old.get("status","Published"))]
        r["revisions"]=history
        records[r["id"]]=r
        keys[(r["date"][:10],normalize(r["title"]))]=r["id"]
    return sorted(records.values(),key=lambda r:r["date"],reverse=True)
def collect(output):
    previous=json.loads(output.read_text(encoding="utf-8")) if output.exists() else {"records":[],"sources":[]}
    checked=now()
    old_status={s["id"]:s for s in previous["sources"]}
    combined=[]; statuses=[]
    def attempt(s):
        try:return s,fetch(s),None
        except Exception as e:return s,[],f"{type(e).__name__}: {str(e)[:220]}"
    with ThreadPoolExecutor(max_workers=3) as pool:
        for source,items,error in pool.map(attempt,SOURCES):
            state={**source,"checked_at":checked,"status":"Error" if error else "Healthy","last_success":old_status.get(source["id"],{}).get("last_success") if error else checked,"error":error}
            combined.extend(items)
            statuses.append(state)
            print(f"{source['name']}: {'ERROR '+error if error else str(len(items))+' records'}")
    records=merge(previous["records"],combined,checked)
    for s in statuses:s["records"]=sum(r["source"]==s["id"] for r in records)
    result={"schema_version":1,"checked_at":checked,"records":records,"sources":statuses}
    output.parent.mkdir(parents=True,exist_ok=True)
    temp=output.with_suffix(".tmp"); temp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); temp.replace(output)
    print(f"Saved {len(records)} unique records to {output}")
    return 0 if any(s["status"]=="Healthy" for s in statuses) else 1
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=ROOT/"public/data/updates.json")
    args=parser.parse_args(); raise SystemExit(collect(args.output))
