"""Collect official public Google announcements. Bounded requests, atomic snapshots, no APIs/keys."""
from __future__ import annotations
import argparse, calendar, gzip, io, json, re, time, os, sys, hashlib, threading, tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date as Date, datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlparse,urlunparse,urljoin,unquote
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
import legacy_parser as legacy

ROOT=Path(__file__).resolve().parents[1]
BLOG='https://developers.google.com/search/blog'
DOCS='https://developers.google.com/search/updates'
GA='https://support.google.com/analytics/answer/9164320?hl=en'
GA_ARCHIVE='https://support.google.com/analytics/answer/13420269?hl=en'
ADS='https://support.google.com/google-ads/announcements/9048695?hl=en'
GBP='https://developers.google.com/my-business/content/latest-updates'
GTM='https://developers.google.com/tag-platform/tag-manager/server-side/release-notes'
MERCHANT='https://developers.google.com/merchant/api/release-notes/rest/reports'
BLOG_PATH=re.compile(r'^/search/blog/(\d{4})/(0[1-9]|1[0-2])/[^/?#]+/?$')
MONTHS={m.lower():i for i,m in enumerate(calendar.month_name) if m}
MONTHS_PATTERN='|'.join(MONTHS)
SOURCES=[
 dict(id='status',name='Search Status Dashboard',home='https://status.search.google.com/',endpoint='https://status.search.google.com/incidents.json',scope='Ranking notices plus Search crawling/indexing/serving incidents returned by the public dashboard. Non-ranking incidents are not algorithm rollouts; older incidents outside returned data are not inferred.',channel='Organic SEO'),
 dict(id='blog',name='Search Central Blog',home=BLOG,endpoint=BLOG+'?hl=en',scope='All distinct dated article links in the English archive navigation (2005–present). Article-level canonicals, dates and excerpts are checked in bounded batches; index-only entries have month precision.',channel='Organic SEO'),
 dict(id='docs',name='Search documentation changelog',home=DOCS,endpoint=DOCS+'?hl=en',scope='All parseable dated entries on the published changelog (not every individual document change). Older bullet entries may share a month link.',channel='Organic SEO'),
 dict(id='google_search',name='Google Search product news',home='https://blog.google/products-and-platforms/products/search/',endpoint='https://blog.google/products-and-platforms/products/search/rss/',scope='Recent publisher/creator, AI Search and Search product developments from the official category; not the entire product news archive. Relevance rules may omit items.',channel='Organic SEO'),
 dict(id='maps',name='Google Maps product news',home='https://blog.google/products-and-platforms/products/maps/',endpoint='https://blog.google/products-and-platforms/products/maps/rss/',scope='Recent selected business discovery, local listings, reviews and Maps Search news. Consumer navigation/travel announcements may be excluded.',channel='Organic SEO'),
 dict(id='small_business',name='Google small business news',home='https://blog.google/outreach-initiatives/small-business/',endpoint='https://blog.google/outreach-initiatives/small-business/rss/',scope='Recent selected business visibility and marketing developments. Not a historical or complete Business Profile announcement archive.',channel='Digital marketing'),
 dict(id='gbp',name='Business Profile API updates',home=GBP,endpoint=GBP,scope='Dated API releases, changes and notices on the public Latest updates page; excludes undocumented dashboard/interface changes and private account notices.',channel='Organic SEO'),
 dict(id='analytics',name='Google Analytics releases',home=GA,endpoint=GA,scope='Dated releases from the current-year official help article; measurement updates are not ranking changes.',channel='Measurement'),
 dict(id='analytics_archive',name='Google Analytics release archive',home=GA_ARCHIVE,endpoint=GA_ARCHIVE,scope='Parseable dated release entries in the official 2019–2025 archive; not a complete history of every Analytics product.',channel='Measurement'),
 dict(id='ads',name='Google Ads announcements',home=ADS,endpoint=ADS,scope='Dated items on the official announcement listing; the oldest/newest listed dates are shown, not every Google Ads release.',channel='Paid media'),
 dict(id='ads_news',name='Google Ads & commerce news',home='https://blog.google/products/ads-commerce/',endpoint='https://blog.google/products/ads-commerce/rss/',scope='Recent selected advertising and merchant marketing product news; advertising entries are classified as paid media, other commerce news as digital marketing. Not an organic ranking notice or a historical Ads archive.',channel='Paid media'),
]
SOURCES.insert(3,dict(id='docs_feed',name='Search documentation supplementary cross-check',home=DOCS,endpoint=DOCS+'/search_docs_updates.rss',scope='Recent official documentation entries cross-checked by date and normalized title. Merges explicit What/Why and source links into the changelog identity; no duplicate records. The rolling feed is not the complete changelog.',channel='Organic SEO'))
SOURCES.extend([
 dict(id='gtm',name='Tag Manager server-side releases',home=GTM,endpoint=GTM+'?hl=en',scope='Dated server-side tagging Docker image release notes. Measurement/infrastructure only; not Search ranking changes.',channel='Measurement'),
 dict(id='merchant_reports',name='Merchant Reports API releases',home=MERCHANT,endpoint=MERCHANT+'?hl=en',scope='Official week-of release headings for Merchant Reports API: shopping reporting and related measurement, not organic ranking. Week start is a source label, not an exact release day; undated items excluded.',channel='Measurement'),
])
SOURCE_MAP={s['id']:s for s in SOURCES}
def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
def date(s):
 if not s:return None
 try:return legacy.date(s)
 except (ValueError,TypeError,OverflowError):return None
def txt(node):return re.sub(r'\s+',' ',node.get_text(' ',strip=True) if hasattr(node,'get_text') else str(node or '')).strip()
def short(s,n=360):return legacy.excerpt(txt(s),n)
def valid_url(s):
 p=urlparse(s or '')
 return p.scheme=='https' and (p.hostname=='blog.google' or p.hostname=='google.com' or (p.hostname or '').endswith('.google.com')) and not p.username and not p.password
def clean_url(s,drop_fragment=False):
 p=urlparse(s);return urlunparse((p.scheme,p.netloc.lower(),p.path.rstrip('/') or '/', '', '', '' if drop_fragment else p.fragment))
def blog_url(s):
 s=urljoin(BLOG+'/',s);p=urlparse(s)
 return clean_url(s,True) if p.hostname=='developers.google.com' and BLOG_PATH.match(p.path) else None
def keynorm(s):return legacy.normalize(s)
def links(node,base):
 return list(dict.fromkeys(urljoin(base,a['href']) for a in node.select('a[href]') if valid_url(urljoin(base,a['href']))))[:8]
def dayparse(s,year=None):
 s=txt(s).strip(' :')
 if re.fullmatch(r'\d{4}-\d{2}-\d{2}',s):
  try:return Date.fromisoformat(s).isoformat()
  except ValueError:return None
 s=s.replace('Sept.','September').replace('Sept ','September ')
 for fmt in ('%A, %B %d, %Y','%A, %b %d, %Y','%a, %b %d, %Y','%B %d, %Y','%B %d %Y','%d %B %Y','%b %d, %Y','%b %d %Y','%A %B %d, %Y','%A, %B %d %Y','%d %b %Y'):
  try:return datetime.strptime(s,fmt).date().isoformat()
  except ValueError:pass
 if year:
  for fmt in ('%B %d %Y','%d %B %Y'):
   try:return datetime.strptime(s+' '+str(year),fmt).date().isoformat()
   except ValueError:pass
 return None
def precision(d):return 'month' if len(d or '')==7 else 'day' if len(d or '')==10 else 'timestamp'
def topics(title,body,kind,source=None):
 if kind=='algorithm':return ['Algorithm']
 if source=='ads':return ['Paid media']
 if source=='ads_news':return ['Paid media'] if re.search(r'\b(ads|advertis\w*|ad campaign\w*|paid media|performance max|demand gen|google marketing live)\b',title+' '+body,re.I) else ['Digital marketing']
 if source in ('analytics','analytics_archive','gtm','merchant_reports'):return ['Measurement']+(['AI Search'] if re.search(r'\b(ai mode|ai overviews?|generative ai|ai search|ai shopping|conversational ai shopping|ai insights|ai performance)\b',title+' '+body,re.I) else [])
 tags=legacy.topics(title,body,kind)
 combined=title+' '+body
 if re.search(r'core update|spam update|ranking (?:systems?|change|updates?)|algorithm (?:update|change)',title,re.I):tags+=['Algorithm']
 if re.search(r'\bgoogle (?:my business|business profiles?)\b|\bbusiness profiles?\b|\blocal (?:seo|search|business|results|listing|ranking)\b|\bgoogle places\b|\bmaps listings?\b',combined,re.I) or source=='gbp':tags+=['Local SEO']
 if source=='gbp':tags+=['Tools']
 if source=='maps':tags+=['Local SEO']
 if source=='small_business':tags+=['Digital marketing']
 if re.search(r'\bsearch console\b|\bwebmaster tools\b',combined,re.I):tags+=['Tools']
 if re.search(r'\b(ai mode|ai overviews?|generative ai|ai search|ai features|ai-powered search)\b',combined,re.I):tags+=['AI Search']
 return list(dict.fromkeys(tags))
def advice_for(r):
 t=r['title']; tags=r['topics']; body=r['summary']
 if r.get('verification')=='Archive index':return 'Open the archived article to confirm the original guidance and publication day before applying it. For older guidance, compare it with current Search Central documentation.'
 if r['kind']=='algorithm':return 'Use the verified rollout period to annotate your reporting; compare Search Console trends before and after completion. Do not infer site-specific ranking impact from the notice alone.'
 if r['source']=='gbp' and re.search(r'pub/sub topic ownership',t,re.I):return 'If your integration uses Business Profile notifications, review the ownership requirement and deadline in this exact notice; check the linked cross-project configuration instructions before re-saving settings.'
 if r['source']=='gbp' and 'Reviews API' in t:return 'If using the Business Profile Reviews API, inspect the linked alpha-channel API reference and migration guidance; verify that your integration supports the announced methods.'
 if r['source']=='gbp':return 'If you manage Business Profile API integrations, compare the linked release notes and API reference with your implementation; check stated eligibility, deadlines or alpha status before changing production.'
 if r['source']=='gtm':return 'If you operate a server-side Tag Manager container, compare its deployed image version with this release and follow the linked Google upgrade instructions. Test tags before deployment; this is unrelated to organic ranking.'
 if r['source']=='merchant_reports':return 'If you query Merchant Reports API data, check the announced fields and version availability in the linked release heading. Validate changes with an eligible Merchant Center account before changing reports.'
 if r['channel']=='Paid media':return 'Review the linked Google Ads or commerce announcement and its eligibility in the relevant advertising account. Keep paid performance analysis separate from organic SEO.'
 if r['channel']=='Measurement' and 'Generative AI metrics' in t:return 'Check whether Search Console is linked to your Analytics property and review the official Generative AI report requirements before adding data to client dashboards.'
 if r['channel']=='Measurement':return 'Check the linked release and your Analytics property or reporting integration for availability. Validate metric definitions before modifying dashboards; measurement changes are not evidence of ranking changes.'
 if 'AI Search' in tags and 'Tools' in tags:return 'Review the official Search Console or related reporting documentation linked below. Confirm feature availability, supported metrics and dimensions before changing reporting.'
 if 'Local SEO' in tags:return 'Check the linked Google guidance against the affected Business Profile or local-search surface. Confirm the countries, business categories and eligibility before making changes.'
 if r['kind']=='documentation':return 'Open the linked guidance, compare the specific changed section with your implementation, and record any applicable changes. A documentation change does not by itself prove a ranking impact.'
 if 'Technical SEO' in tags and re.search(r'\bcanonical\b',t,re.I):return 'Check the specific canonical guidance in this notice against canonical tags, redirects and URL selection on affected pages; compare current Search Central guidance before implementing a change.'
 if 'Technical SEO' in tags and re.search(r'\brobots(?:\.txt)?\b',t,re.I):return 'Review the named robots directive or crawling behavior in this notice. Validate applicable rules and indexing guidance in Search Central before changing robots.txt.'
 if 'Technical SEO' in tags and re.search(r'\bstructured data|schema|rich results?\b',t,re.I):return 'Review the exact supported markup and eligibility in the linked Google documentation. Test relevant pages with Rich Results Test before deploying applicable changes.'
 if 'Technical SEO' in tags:return 'Review the specific crawling, indexing or markup guidance in the article, and verify whether it applies to your existing site setup before changing it.'
 if 'Content & Policy' in tags:return 'Compare the policy or publishing guidance in the original announcement with affected content. Verify current policy before applying historical guidance.'
 return 'Read the original announcement for eligibility, dates and scope; assess whether this named feature is relevant to your own properties. No website-specific impact is inferred.'
def split_what_why(body):
 m=re.search(r'\bWhat\s*:\s*(.*?)\s+Why\s*:\s*(.*)',txt(body),re.I)
 return {'source_what':short(m[1],800),'source_why':short(m[2],700),'why_evidence':short(m[2],700)} if m else {}

def evidence_fields(text):
 # Source phrases are labeled evidence, not editorial conclusions. Preserve
 # a short sentence containing an explicit reason or requested action.
 sentences=re.split(r'(?<=[.!?])\s+',txt(text))
 def first(pattern):
  return next((short(x,280) for x in sentences if re.search(pattern,x,re.I) and len(x)>25),None)
 return dict(what_evidence=first(r'\b(?:announc\w*|introduc\w*|launch\w*|roll(?:ed|ing) out|added|adding|available|updat\w*|remov\w*|deprecat\w*|release\w*)\b'),why_evidence=first(r'\b(?:because|so that|in order to|designed to|aims? to|helps? (?:you|users|developers|publishers|businesses)|purpose|our goal|makes? it easier|to improve|to help|to support|to ensure)\b'),
  action_evidence=first(r'\b(?:recommend(?:s|ed)?|you (?:can|should|must|need to)|make sure|learn how|review the|update your|required to|no action (?:is )?required)\b'))
def base_record(source,key,title,body,link,published,kind,related=None,verification='Official source',date_basis=None):
 channel=SOURCE_MAP.get(source,{}).get('channel','Organic SEO')
 if source=='ads_news':channel='Paid media' if 'Paid media' in topics(title,body,kind,source) else 'Digital marketing'
 r=dict(id=source+'-'+hashlib.sha256(str(key).encode()).hexdigest()[:18],identity=str(key),title=txt(title),summary=short(body),url=link,date=published,date_precision=precision(published),date_basis=date_basis or 'Published date on official source',kind=kind,source=source,channel=channel,topics=topics(title,body,kind,source),verification=verification,status='Published',importance='High' if kind=='algorithm' else 'Normal',related=related or [],change_type=legacy.change_type(title) if kind=='documentation' else None)
 r.update(evidence_fields(body));r.update(split_what_why(body));r['next_step']=advice_for(r);return r
def parse_status(raw):
 data=json.loads(raw)
 if not isinstance(data,list) or not data:raise ValueError('No status dashboard records')
 rows=[]
 for e in data:
  if not e.get('id') or not e.get('updates'):continue
  title=e.get('external_desc','')
  if not title:continue
  ordered=sorted(e['updates'],key=lambda u:u.get('when') or u.get('created') or '')
  if e.get('service_name')!='Ranking':
   published=date(e.get('created')) or date(ordered[0].get('when') or ordered[0].get('created'));link=urljoin('https://status.search.google.com/',e.get('uri','incidents/'+e['id']))
   if not published or not valid_url(link):continue
   service=e.get('service_name') or 'Search service'
   r=base_record('status',e['id'],title,ordered[-1].get('text',''),link,published,'incident',date_basis='Official service incident publication')
   r.update(status='Service issue closed' if e.get('end') else 'Service issue open',service=service,incident_status='Closed' if e.get('end') else 'Open',incident_begin=date(e.get('begin')),incident_end=date(e.get('end')),updated=date(e.get('modified')),events=[dict(date=date(u.get('when') or u.get('created')),event_type='Service notice',event_date=None,event_basis=None,summary=short(u.get('text',''),360)) for u in ordered],topics=['Technical SEO' if service in ('Crawling','Indexing') else 'Search'])
   r['next_step']='Review the official service notice and affected service. Compare the incident window with your own monitoring; do not treat a service issue as a ranking rollout.'
   rows.append(r);continue
  messages=[]; starts=[]; ends=[]; pre=False
  for u in ordered:
   t=txt(u.get('text','')); when=date(u.get('when') or u.get('created')); low=t.lower()
   role='Notice'; event=None; basis=None
   # Explicit event dates linked to an indicative verb, never incident begin.
   premsg=bool(re.search(r'\b(?:pre.?announc\w*|scheduled to be released|will be released|plan(?:ned)? to release|expected to (?:start|launch))',low))
   # Match explicit dates after 'released ... on', not arbitrary mentions or scheduled dates.
   startmatch=re.search(r'\b(?:released|rollout (?:began|started)|began rolling out|started rolling out)\b[^.!?]{0,140}?\b(?:on|as of)\s+((?:'+MONTHS_PATTERN+r')\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+(?:'+MONTHS_PATTERN+r')\s+\d{4}|\d{4}-\d{2}-\d{2})\b',t,re.I)
   endmatch=re.search(r'\b(?:rollout (?:was|is|has been) complete(?:d)?|rollout (?:finished|completed)|completed (?:the )?rollout)\b[^.!?]{0,45}?\b(?:on|as of)\s+((?:'+MONTHS_PATTERN+r')\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+(?:'+MONTHS_PATTERN+r')\s+\d{4}|\d{4}-\d{2}-\d{2})\b',t,re.I)
   if premsg:pre=True;role='Pre-announcement'
   elif startmatch and dayparse(startmatch[1]):
    role='Release';event=dayparse(startmatch[1]);basis='Explicit release date in notice';starts.append((event,basis,when,t))
   elif re.search(r'\b(?:released (?:the|a|an)|rollout (?:has )?(?:begun|started)|began rolling out|started rolling out)\b',low) and not re.search(r'\b(?:previously|last (?:week|month|year)|earlier|yesterday|days ago)\b',low):
    role='Release notice';basis='Release announced; actual date not explicitly stated';starts.append((None,basis,when,t))
   if endmatch and dayparse(endmatch[1]):
    event=dayparse(endmatch[1]);basis='Explicit completion date in notice';role='Completion';ends.append((event,basis,when,t))
   elif re.search(r'\b(?:rollout (?:was|is|has been) complete(?:d)?|rollout (?:finished|completed))\b',low):
    role='Completion notice';ends.append((None,'Completion announced; date not explicitly stated',when,t))
   messages.append(dict(date=when,event_date=event,event_type=role,event_basis=basis,summary=short(t,450)))
  # Explicit event date wins. A release notice is evidence of activity, not a day estimate.
  explicit_starts=[x for x in starts if x[0]]
  explicit_ends=[x for x in ends if x[0]]
  start=explicit_starts[0] if explicit_starts else starts[0] if starts else (None,'No release notice in returned messages',None,'')
  end=explicit_ends[-1] if explicit_ends else ends[-1] if ends else (None,'No explicit completion date in returned messages',None,'')
  if len(set(x[0] for x in explicit_starts))>1:start=(None,'Conflicting explicit start dates; review timeline',None,'')
  if len(set(x[0] for x in explicit_ends))>1:end=(None,'Conflicting explicit completion dates; review timeline',None,'')
  incident_open=not bool(e.get('end'))
  status='Completed' if ends else 'Rolling out' if starts and incident_open else 'Release reported; status uncertain' if starts else 'Pre-announced' if pre else 'Notice'
  # Preserve all Ranking notices, including non-update incidents, without attributing rollout status.
  if not re.search(r'\b(?:core update|spam update|ranking update|algorithm update|ranking change)\b',title+' '+' '.join(u.get('text','') for u in ordered),re.I):
   status='Notice';start=(None,'Not identified as a ranking rollout',None,'');end=(None,'Not identified as a ranking rollout',None,'')
  published=date(e.get('created')) or date(ordered[0].get('when') or ordered[0].get('created'))
  if not published:continue
  link=urljoin('https://status.search.google.com/',e.get('uri','incidents/'+e['id']))
  if not valid_url(link):continue
  # The first notice is publication; the last message is not necessarily release.
  context=next((u['text'] for u in reversed(ordered) if re.search(r'\b(?:released (?:the|a|an)|pre.?announced)\b',u.get('text',''),re.I)),ordered[-1].get('text',''))
  r=base_record('status',e['id'],title,context,link,published,'algorithm',list(dict.fromkeys(re.findall(r'https://developers\.google\.com/[^>\s]+',' '.join(u.get('text','') for u in ordered))))[:8],date_basis='Official incident created timestamp; NOT rollout start')
  r.update(status=status,start=start[0],start_basis=start[1],start_notice_at=start[2],end=end[0],end_basis=end[1],end_notice_at=end[2],incident_begin=date(e.get('begin')),incident_end=date(e.get('end')),incident_status='Open' if incident_open else 'Closed',updated=date(e.get('modified')),events=messages)
  rows.append(r)
 if not rows:raise ValueError('No usable dashboard entries')
 return rows
def parse_archive(raw):
 soup=BeautifulSoup(raw,'html.parser'); found={}
 for a in soup.select('a[href]'):
  url=blog_url(a['href'])
  if url and txt(a):found[url]=txt(a)
 if not found or min(int(BLOG_PATH.match(urlparse(u).path)[1]) for u in found)>2005:raise ValueError('Archive navigation missing or unexpectedly truncated')
 current=datetime.now(timezone.utc).year
 years={y:0 for y in range(2005,current+1)}
 rows=[]
 for url,title in found.items():
  m=BLOG_PATH.match(urlparse(url).path); year=int(m[1]); years[year]=years.get(year,0)+1
  r=base_record('blog',url,title,'',url,m[1]+'-'+m[2],'announcement',verification='Archive index',date_basis='Year/month in official archive URL; exact day not yet verified')
  r['summary']='';r['canonical_state']='Index URL (article canonical not yet checked)';r['next_step']=advice_for(r);rows.append(r)
 if any(n==0 for n in years.values()):raise ValueError('One or more archive years missing')
 return sorted(rows,key=lambda r:(r['date'],r['url']),reverse=True)
def parse_article(raw,expected):
 soup=BeautifulSoup(raw,'html.parser'); canonical=soup.select_one('link[rel=canonical]')
 actual=blog_url(canonical.get('href','')) if canonical else None
 if not actual or actual!=expected['url']:raise ValueError('Canonical mismatch or missing canonical: '+str(actual))
 b=soup.select_one('.devsite-article-body'); pub=b.select_one('.gargardate') if b else None
 title=soup.select_one('h1.devsite-page-title') or soup.select_one('h1')
 d=dayparse(pub) if pub else None
 if not d and pub:
  # Historic migrated posts occasionally contain malformed nested paragraphs.
  # The first direct text node is the visible publication marker, not the body.
  d=next((value for node in pub.find_all(string=True,recursive=False) if (value:=dayparse(str(node).strip()))),None)
 basis='Publication day printed in article body'
 if not d:
  meta=soup.select_one('meta[itemprop=datePublished],meta[property="article:published_time"]')
  val=meta.get('content','') if meta else ''
  d=dayparse(val[:10]) if re.match(r'^\d{4}-\d{2}-\d{2}',val) else None
  if d:basis='Explicit article publication metadata'
 if not b or not title or not d:raise ValueError('Dated article body unavailable')
 paras=[txt(p) for p in b.select('p') if p is not pub and not p.find_parent(['devsite-key-takeaways-panel','devsite-feedback']) and len(txt(p))>30 and not txt(p).lower().startswith(('posted by','last updated','updated:',"it's been a while",'it’s been a while','this post is from')) and 'byline-author' not in p.get('class',[])]
 if not paras:raise ValueError('No usable article text')
 # Include a brief attributed excerpt from the article, not imagined analysis.
 r=base_record('blog',expected['url'],txt(title),paras[0],expected['url'],d,'announcement',links(b,expected['url']),date_basis=basis)
 r['canonical_state']='Exact rel=canonical match'
 if re.search(r'been a while since we published|information may be outdated',txt(b),re.I):r['historical_guidance_warning']='Google marks this historical post as potentially outdated; verify against current documentation.'
 r.update(evidence_fields(' '.join(paras)))
 if expected['url'].endswith('/search-console-api-ai-platforms') and 'generativeAi' in txt(b):
  r['explanation']='Google added generative AI reporting and platform properties to the Search Console API. The new scope parameter can return eligible AI Search or Discover metrics; supported breakdowns and limitations are described in the article.'
  r['next_step']='If you maintain Search Console API reporting, review the scope=generativeAi example and the documented dimension limits; test an eligible property before changing existing reports.'
 r['topics']=topics(r['title'],' '.join(paras[:4]),r['kind'],'blog');r['next_step']=r.get('next_step') if r.get('explanation') else advice_for(r)
 return r
def parse_feed(raw,source):
 root=ET.fromstring(raw);items=root.findall('.//item') or root.findall('.//{*}entry')
 if not items:raise ValueError('No current category items returned')
 result=[]; skip=0
 for i in items:
  def field(*ns):
   for n in ns:
    el=i.find(n)
    if el is not None and el.text:return el.text.strip()
   return ''
  title=field('title','{*}title'); url=field('link','{*}link')
  if not url and i.find('{*}link') is not None:url=i.find('{*}link').get('href','')
  d=date(field('pubDate','{*}published','{*}updated'))
  html=field('description','{*}summary','{*}content');soup=BeautifulSoup(html,'html.parser');body=txt(soup)
  if not(title and valid_url(url) and d):skip+=1;continue
  hay=title+' '+body
  if source=='google_search' and ('/products-and-platforms/products/search/' not in urlparse(url).path or not re.search(r'\b(search|ai mode|ai overview|discover|search console)\b',hay,re.I)):skip+=1;continue
  if source=='maps' and not re.search(r'\b(business profiles?|businesses|business listings?|ratings?|reviews?|merchants?|restaurant\w*|local search|fake content|business discovery)\b',hay,re.I):skip+=1;continue
  if source=='small_business' and not re.search(r'\b(google ads|marketing|promot\w*|promo\w*|campaign\w*|advertis\w*|business profiles?|search|maps|merchant\w*|customers?)\b',hay,re.I):skip+=1;continue
  if source=='ads_news' and not re.search(r'\b(ads|advertis\w*|campaign\w*|merchants?|retailers?|marketers?|lead\w*|conversion\w*|analytics|commerce|checkout|shopping cart|ad strategy|measurement|promot\w*|brand\w*|bidding|budget\w*|performance max|demand gen|youtube insights|shopping trends|invalid traffic|marketing)\b',hay,re.I):skip+=1;continue
  url=clean_url(url,True)
  r=base_record(source,url,title,body,url,d,'announcement',links(soup,url),date_basis='Publisher-provided publication timestamp')
  result.append(r)
 return result,len(items),skip
def crosscheck_docs_feed(raw,records):
 root=ET.fromstring(raw);items=root.findall('.//item')
 if not items:raise ValueError('No documentation supplementary entries')
 by={(r['date'][:10],keynorm(r['title'])):r for r in records if r['source']=='docs'}
 rows=[];matched=0;added=0;excluded=0
 for x in items:
  title=x.findtext('title') or '';d=date(x.findtext('pubDate'));url=x.findtext('link') or ''
  if not title or not d or not valid_url(url) or urlparse(url).path!='/search/updates':excluded+=1;continue
  soup=BeautifulSoup(x.findtext('description') or '','html.parser');body=txt(soup);key=(d[:10],keynorm(title));old=by.get(key)
  if old:
   matched+=1;r={**old,**evidence_fields(body),**split_what_why(body)}
   r['direct_related']=old.get('direct_related',old.get('related',[]));r['supplementary_related']=links(soup,url);r['related']=list(dict.fromkeys([*r['direct_related'],*r['supplementary_related']]))[:12]
  else:
   added+=1;r=base_record('docs',d[:10]+'|'+keynorm(title),title,body,url,d[:10],'documentation',links(soup,url),date_basis='Publication date in official documentation supplementary entry')
   r['link_scope']='Official month anchor';r['direct_related']=[];r['supplementary_related']=r['related']
  r['supplementary_checked_at']=now();r['supplementary_url']=url
  r['also_sources']=list(dict.fromkeys([*r.get('also_sources',[]),'docs_feed']))
  rows.append(r)
 return rows,len(items),excluded,matched,added

def parse_docs(raw):
 soup=BeautifulSoup(raw,'html.parser');b=soup.select_one('.devsite-article-body')
 if not b:raise ValueError('Missing documentation changelog')
 result=[];month=None;year=None
 for block in b.find_all(['h2','h3','dl','ul']):
  # Year sections are nested in devsite-expandable. Only month headings and
  # lists immediately under the article/year section are entry containers.
  if block.parent!=b and block.parent.name!='devsite-expandable':continue
  if block.name in ('h2','h3'):
   m=re.fullmatch(r'('+MONTHS_PATTERN+r') (\d{4})',txt(block),re.I)
   if m:month=block.get('id');year=int(m[2])
   continue
  if not month or not year:continue
  if block.name=='dl':
   current=None
   for ch in block.find_all(['dt','dd'],recursive=False):
    if ch.name=='dt':current=dayparse(ch,year);continue
    if not current:continue
    for h in ch.find_all('h3',recursive=False):
     title=txt(h);fragment=h.get('id') or month;nodes=[]
     for sib in h.next_siblings:
      if getattr(sib,'name',None)=='h3':break
      if getattr(sib,'name',None):nodes.append(sib)
     body=' '.join(txt(n) for n in nodes);related=list(dict.fromkeys(u for n in nodes for u in links(n,DOCS)))[:8]
     r=base_record('docs',current+'|'+keynorm(title),title,body,DOCS+'#'+fragment,current,'documentation',related,date_basis='Date next to changelog entry')
     r['link_scope']='Exact heading' if h.get('id') else 'Month section';r['direct_related']=r['related'];result.append(r)
  elif block.name=='ul':
   for li in block.find_all('li',recursive=False):
    bold=li.find(['b','strong'])
    if not bold:continue
    d=dayparse(bold,year)
    if not d:continue
    body=txt(li).removeprefix(txt(bold)).lstrip(' :');title=short(body,110)
    r=base_record('docs',d+'|'+keynorm(body),title,body,DOCS+'#'+month,d,'documentation',links(li,DOCS),date_basis='Dated bullet in changelog')
    r['link_scope']='Shared month anchor';r['direct_related']=r['related'];r['title_basis']='Derived from official bullet text';result.append(r)
 if len(result)<30:raise ValueError('Changelog unexpectedly short; retain previous records')
 return result
def parse_ga(raw,source):
 soup=BeautifulSoup(raw,'html.parser'); section=soup.select_one('.article-container') or soup.select_one('.cc') or soup
 # Analytics archive may contain foldouts; iterate headings/siblings ordered in article.
 headings=section.find_all(['h2','h3','h4'])
 d=None;anchor=None;result=[]
 for h in headings:
  value=txt(h); parsed=dayparse(value)
  if parsed:
   d=parsed;anchor=h.get('id');continue
  if not d or h.name not in ('h3','h4') or not value:continue
  nodes=[]
  for sib in h.next_siblings:
   if getattr(sib,'name',None) in ('h2','h3','h4'):break
   if getattr(sib,'name',None):nodes.append(sib)
  body=' '.join(txt(n) for n in nodes); related=[]
  for n in nodes:related.extend(links(n,GA))
  url=SOURCE_MAP[source]['home']+('#'+(h.get('id') or anchor) if h.get('id') or anchor else '')
  r=base_record(source,d+'|'+keynorm(value),value,body,url,d,'announcement',list(dict.fromkeys(related))[:8],date_basis='Dated release heading on official help page')
  r['link_scope']='Release heading' if h.get('id') else 'Shared date heading' if anchor else 'Help page (no entry anchor)'
  if not body:r['verification']='Official heading only';r['next_step']='Open the dated release section for context; the archived heading has no supplied body.'
  result.append(r)
 if not result:raise ValueError('No dated Analytics release entries parsed')
 return result
def parse_ads(raw):
 soup=BeautifulSoup(raw,'html.parser');rows=[]
 for h in soup.select('h2.announcement__post-title'):
  p=h.parent.parent;date_node=p.select_one('h3');b=p.select_one('.announcement__post-body-content')
  d=dayparse(date_node) if date_node else None
  if not (d and b):continue
  href=p.select_one('a.announcement__post-body-read-more-link[href]')
  article=urljoin(ADS,href['href']) if href else ADS+'#'+h.get('id','')
  if not valid_url(article):continue
  r=base_record('ads',h.get('id') or d+'|'+keynorm(txt(h)),txt(h),txt(b),article,d,'announcement',[ADS+'#'+h.get('id','')],date_basis='Dated listing entry');r['link_scope']='Linked announcement' if href else 'Listing anchor';rows.append(r)
 if not rows:raise ValueError('No dated advertising announcements parsed')
 return rows
def parse_gbp(raw):
 soup=BeautifulSoup(raw,'html.parser');b=soup.select_one('.devsite-article-body')
 rows=[];d=None;anchor=None;title=None;body=[];related=[]
 def flush():
  nonlocal title,body,related
  if d and title and body:
   r=base_record('gbp',d+'|'+keynorm(title),title,' '.join(body),GBP+'#'+anchor,d,'announcement',list(dict.fromkeys(related))[:8],date_basis='Date heading in official API updates')
   r['link_scope']='Shared date section';rows.append(r)
  title=None;body=[];related=[]
 for n in b.find_all(['h2','h3','h4','p','ul','ol','pre'],recursive=False) if b else []:
  if n.name.startswith('h'):
   parsed=dayparse(n)
   if parsed:flush();d=parsed;anchor=n.get('id') or parsed
   continue
  if not d:continue
  bold=n.find(['b','strong'],recursive=False) if n.name=='p' else None
  early=txt(n).startswith(txt(bold)) if bold else False
  if bold and early and txt(bold).endswith(':') and not re.match(r'^(Before|Starting|On|After)\b',txt(bold),re.I):
   flush();title=txt(bold).rstrip(':')
  elif not title and n.name=='p':title=short(n,105)
  if title:body.append(txt(n));related+=links(n,GBP)
 flush()
 if not rows:raise ValueError('No dated Business Profile API notices parsed')
 return rows

def parse_version_notes(raw,source):
 soup=BeautifulSoup(raw,'html.parser');b=soup.select_one('.devsite-article-body');rows=[]
 if not b:raise ValueError('Release note article unavailable')
 for h in b.find_all(['h2','h3','h4']):
  title=txt(h); m=re.search(r'\(([^()]+)\)\s*$',title); d=dayparse(m[1]) if m else dayparse(title)
  if not d:
   m=re.match(r'^Week of (.+)$',title,re.I)
   d=dayparse(m[1]) if m else None
  if not d:continue
  weekly=bool(re.match(r'^Week of ',title,re.I))
  nodes=[]
  for sib in h.next_siblings:
   if getattr(sib,'name',None) in ('h2','h3','h4'):break
   if getattr(sib,'name',None):nodes.append(sib)
  body=' '.join(txt(n) for n in nodes)
  if not body:continue
  name=('Tag Manager server-side '+title if source=='gtm' else 'Merchant Reports API — '+title)
  url=SOURCE_MAP[source]['home']+('#'+h['id'] if h.get('id') else '')
  r=base_record(source,d+'|'+keynorm(title),name,body,url,d,'announcement',[u for n in nodes for u in links(n,url)][:8],date_basis='Explicit dated release heading')
  if weekly:r.update(date_precision='week',date_basis='Official week-of heading; precise release day not stated')
  r['link_scope']='Exact release heading' if h.get('id') else 'Release notes page'
  rows.append(r)
 if not rows:raise ValueError('No explicit day-dated release headings found')
 return rows

# One bounded request every 0.35 s, max two article workers. No crawling of unrelated sites.
USER_AGENT='GoogleSEOIntelligence/2.1 (public announcement reader)'
class Client:
 def __init__(self):self._lock=threading.Lock();self._last=0;self.robots={};self.robots_lock=threading.Lock();self.requests=0;self.retries=0;self.retry_log=[];self.retry_after={}
 def _get(self,url,limit=9*1024*1024):
  with self._lock:
   time.sleep(max(0,0.35-(time.monotonic()-self._last)));self._last=time.monotonic()
  req=Request(url,headers={'User-Agent':USER_AGENT,'Accept-Encoding':'gzip','Accept-Language':'en'})
  with urlopen(req,timeout=35) as response:
   raw=response.read(limit+1)
   if len(raw)>limit:raise ValueError('Source exceeded bounded response size')
   if response.headers.get('Content-Encoding','').lower()=='gzip':
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:raw=gz.read(limit+1)
   if len(raw)>limit:raise ValueError('Expanded response exceeded bounded response size')
   if not valid_url(response.geturl()):raise ValueError('Unexpected redirect outside official Google hosts')
  self.requests+=1;return raw
 def get(self,url,limit=9*1024*1024):
  if not valid_url(url):raise ValueError('Non-official source URL')
  p=urlparse(url);host=p.scheme+'://'+p.netloc
  with self.robots_lock:
   if host not in self.robots:
    rp=RobotFileParser(host+'/robots.txt')
    try:rp.parse(self._get(host+'/robots.txt',1024*1024).decode('utf8','replace').splitlines())
    except HTTPError as ex:
     if ex.code==404:rp.parse(['User-agent: *','Disallow:'])
     else:raise ValueError('Could not verify robots policy: '+str(ex))
    self.robots[host]=rp
   if not self.robots[host].can_fetch(USER_AGENT,url):raise ValueError('Disallowed by robots policy')
  for attempt in range(3):
   try:return self._get(url,limit)
   except HTTPError as ex:
    if ex.code not in (408,429,500,502,503,504) or attempt==2:raise
    header=ex.headers.get('Retry-After','') if ex.headers else ''
    if header:
     try:delay=float(header)
     except ValueError:
      try:delay=max(0,(parsedate_to_datetime(header)-datetime.now(timezone.utc)).total_seconds())
      except Exception:delay=2**attempt
     if delay>30:
      self.retry_after[url]=datetime.fromtimestamp(time.time()+delay,timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z');raise
    else:delay=2**attempt
   except (TimeoutError, OSError):
    if attempt==2:raise
    delay=2**attempt
   self.retries+=1
   self.retry_log.append(dict(at=now(),url=url,attempt=attempt+2,delay=delay))
   time.sleep(max(0,delay))

def identity(r):
 s=r['source']
 if s=='blog':return ('blog',blog_url(r['url']) or clean_url(r['url'],True))
 if s in ('google_search','maps','small_business','ads_news'):return ('product-news',clean_url(r['url'],True))
 if s=='status':return ('status',clean_url(r['url'],True))
 if s in ('analytics','analytics_archive'):return ('analytics',r['date'][:10],keynorm(r['title']))
 if s=='docs':return ('docs',r['date'][:10],keynorm(r['title']))
 return (s,r.get('identity') or r['date'][:10]+'|'+keynorm(r['title']))
def merge(previous,incoming,checked):
 records={r['id']:dict(r) for r in previous};keys={identity(r):r['id'] for r in previous}
 aliases={}
 for r in incoming:
  r=dict(r); old_id=keys.get(identity(r),r['id']);old=records.get(old_id,{})
  if old and r['source']=='blog' and old.get('canonical_state')=='Exact rel=canonical match' and r.get('verification')=='Archive index':
   # Never downgrade page-verified content on a navigation refresh.
   kept={**old,'archive_seen_at':checked};records[old_id]=kept;continue
  if old and r['source']=='blog' and r.get('verification')=='Archive index' and old.get('summary') and old.get('date_precision')!='month':
   # v1.0 retrieved article description and publication date. Keep but qualify.
   records[old_id]={**old,'archive_seen_at':checked,'verification':old.get('verification','Official source'), 'canonical_state':old.get('canonical_state','Index match; canonical pending')};continue
  if old and identity(r)[0]=='product-news' and old.get('source')!=r['source']:
   sources=list(dict.fromkeys([old['source'],*old.get('also_sources',[]),r['source']]))
   primary=old if old.get('channel')=='Paid media' or r.get('channel')!='Paid media' else r
   kept={**primary,'id':old_id,'also_sources':[v for v in sources if v!=primary['source']],'first_seen':old.get('first_seen',checked),'last_checked':checked,'revisions':old.get('revisions',[])}
   records[old_id]=kept;keys[identity(r)]=old_id;continue
  if old.get('also_sources') or r.get('also_sources'):r['also_sources']=list(dict.fromkeys([*old.get('also_sources',[]),*r.get('also_sources',[])]))
  if r.get('verification')=='Archive index' and old.get('article_attempt_at'):
   r['article_attempt_at']=old['article_attempt_at'];r['article_error']=old.get('article_error')
  if old.get('supplementary_checked_at') and r['source']=='docs' and not r.get('supplementary_checked_at'):
   for field in ('supplementary_checked_at','supplementary_url','supplementary_related'):
    if field in old:r[field]=old[field]
   r['related']=list(dict.fromkeys([*r.get('direct_related',r['related']),*r.get('supplementary_related',[])]))[:12]
   for field in ('source_what','source_why'):
    if not r.get(field) and old.get(field):r[field]=old[field]
  r['id']=old_id; r['first_seen']=old.get('first_seen',checked);r['last_checked']=checked
  history=old.get('revisions',[])
  tracked=('title','summary','date','status','start','end','verification','topics','url','incident_status','related','why_evidence','action_evidence','source_what','source_why','direct_related','supplementary_related')
  if old and any(old.get(k)!=r.get(k) for k in tracked):
   history=history+[{**{k:old.get(k) for k in tracked},'observed':checked}]
  r['revisions']=history[-20:];records[old_id]=r;keys[identity(r)]=old_id
 return sorted(records.values(),key=lambda r:(r['date'],r['title']),reverse=True)
def migrate(rows):
 out=[]
 for old in rows:
  r=dict(old)
  if not r.get('channel'):
   s=r['source'];r.update(channel=SOURCE_MAP.get(s,{}).get('channel','Organic SEO'),date_precision=precision(r['date']),date_basis='v1.0 published timestamp; awaiting v2 direct source verification',last_checked=r.get('first_seen'),verification='Prior collected record')
   r['next_step']=advice_for(r);r['topics']=topics(r['title'],r['summary'],r['kind'],s)
   if s=='blog':r['canonical_state']='Index match; canonical pending'
   if s=='status':r['legacy_start_unverified']=r.get('start');r['start']=None;r['start_basis']='Pending re-verification of original message';r['status']='Prior notice; recheck required'
  out.append(r)
 return out
def reconcile(index,records,checked,detail_errors=None,sitemap_status=None):
 yearrows=[]
 byurl={blog_url(r['url']):r for r in records if r['source']=='blog'}
 for year in sorted({r['date'][:4] for r in index}):
  expected=[r for r in index if r['date'].startswith(year)]
  retained=[byurl.get(r['url']) for r in expected];verified=sum(r and r.get('canonical_state')=='Exact rel=canonical match' for r in retained)
  matched=sum(r is not None for r in retained); exact=sum(r is not None and r.get('date_precision')!='month' for r in retained)
  yearrows.append(dict(year=int(year),listed=len(expected),retained=matched,canonical_verified=verified,exact_dates=exact,pending_canonical=len(expected)-verified,missing=len(expected)-matched))
 return dict(checked_at=checked,index_url=BLOG,criterion='Unique official English archive navigation article URLs vs retained canonical candidates; individual canonical checks counted separately',year_rows=yearrows,index_total=len(index),matched=sum(r['retained'] for r in yearrows),canonical_verified=sum(r['canonical_verified'] for r in yearrows),pending=sum(r['pending_canonical'] for r in yearrows),missing=sum(r['missing'] for r in yearrows),errors=detail_errors or [],sitemap_status=sitemap_status or 'Not independently reconciled against a sitemap; archive navigation is the enumeration source.')
def select_blog_batch(index,previous,limit):
 if not limit:return []
 byurl={r['url']:r for r in previous if r['source']=='blog'}
 remaining=[r for r in index if byurl.get(r['url'],{}).get('canonical_state')!='Exact rel=canonical match']
 # New items first; rotate previously failed article checks behind unattempted ones.
 remaining.sort(key=lambda r:(bool(byurl.get(r['url'],{}).get('article_attempt_at')),byurl.get(r['url'],{}).get('article_attempt_at',''),-int(r['date'].replace('-','')[:6])))
 latest=[r for r in remaining if r['date'].startswith(str(datetime.now(timezone.utc).year)) and not byurl.get(r['url'],{}).get('article_attempt_at')]
 selected=latest[:limit];seen={r['url'] for r in selected}
 for year in range(2005,datetime.now(timezone.utc).year):
  if len(selected)>=limit:break
  if any(r.get('canonical_state')=='Exact rel=canonical match' and r['date'].startswith(str(year)) for r in previous if r['source']=='blog'):continue
  hit=next((r for r in remaining if r['date'].startswith(str(year))),None)
  if hit and hit['url'] not in seen:selected.append(hit);seen.add(hit['url'])
 # Reserve two slots for article content changes in latest previously verified URLs.
 recheck=[r for r in index if byurl.get(r['url'],{}).get('canonical_state')=='Exact rel=canonical match'][:min(2,max(0,limit-len(selected)))]
 budget=limit-len(recheck)
 for r in remaining:
  if len(selected)>=budget:break
  if r['url'] not in seen:selected.append(r);seen.add(r['url'])
 return selected+recheck
def atomic_json(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix=path.name+'.',suffix='.tmp',dir=path.parent)
 try:
  with os.fdopen(fd,'w',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,separators=(',',':'));f.write('\n')
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def collect(output,limit=12,client=None):
 client=client or Client();previous=json.loads(output.read_text(encoding='utf8')) if output.exists() else {'records':[],'sources':[]}
 checked=now();records=migrate(previous['records']);old_status={s['id']:s for s in previous['sources']};states=[];recon=previous.get('archive_reconciliation'); index=[]
 for s in SOURCES:
  saved=old_status.get(s['id'],{});attempted_at=now();error=None;partial=None; fetched=0; excluded=0; retry_start=getattr(client,'retries',0);crosscheck=None
  if saved.get('retry_after_at') and saved['retry_after_at']>now():
   states.append({**saved,**s,'status':'Deferred','warning':'Source requested a longer retry delay; not queried before '+saved['retry_after_at']})
   print(s['name']+': DEFERRED until '+saved['retry_after_at'],flush=True);continue
  try:
   raw=client.get(s['endpoint']);sid=s['id']
   if sid=='status':items=parse_status(raw)
   elif sid=='blog':
    items=parse_archive(raw);index=items
    records=merge(records,items,now()); batch=select_blog_batch(items,records,limit);errors=[];enriched=[]
    def enrich(r):
     try:return parse_article(client.get(r['url']+'?hl=en'),r),None
     except Exception as e:return None,dict(url=r['url'],error=str(e)[:180])
    with ThreadPoolExecutor(max_workers=2) as pool:
     for number,(r,e) in enumerate(pool.map(enrich,batch),1):
      if e:errors.append(e)
      if r:enriched.append(r)
      if number%10==0:print(f'  Archive article checks: {number}/{len(batch)}',flush=True)
    records=merge(records,enriched,now())
    fail_by_url={e['url']:e['error'] for e in errors}
    for r in records:
     if r['source']=='blog' and r['url'] in fail_by_url:
      r['article_attempt_at']=checked;r['article_error']=fail_by_url[r['url']]
    recon=reconcile(index,records,now(),errors,(previous.get('archive_reconciliation') or {}).get('sitemap_status'))
    if (previous.get('archive_reconciliation') or {}).get('sitemap_audit'):recon['sitemap_audit']=previous['archive_reconciliation']['sitemap_audit']
    if errors:partial=f'{len(errors)} of {len(batch)} article checks failed; index retained'
    # do not overwrite enriched records with index-only items again
    fetched=len(items);items=[]
   elif sid=='docs':items=parse_docs(raw)
   elif sid=='docs_feed':
    items,fetched,excluded,matched,added=crosscheck_docs_feed(raw,records);crosscheck={'matched_existing':matched,'new_from_supplement':added};print(f'  Supplementary cross-check: {matched} matched, {added} new',flush=True)
   elif sid in ('analytics','analytics_archive'):items=parse_ga(raw,sid)
   elif sid=='ads':items=parse_ads(raw)
   elif sid=='gbp':items=parse_gbp(raw)
   elif sid in ('gtm','merchant_reports'):items=parse_version_notes(raw,sid)
   else:items,fetched,excluded=parse_feed(raw,sid)
   if sid!='blog':fetched=fetched or len(items);records=merge(records,items,now())
   print(s['name']+': '+str(fetched)+' source entries'+(' · '+partial if partial else ''),flush=True)
  except Exception as e:
   error=f'{type(e).__name__}: {str(e)[:240]}';print(s['name']+': ERROR '+error,flush=True)
  finished_source=now()
  state={**s,'attempted_at':attempted_at,'checked_at':finished_source,'status':'Error' if error else 'Partial' if partial else 'Healthy','last_success':saved.get('last_success') if error or partial else finished_source,'error':error,'warning':partial,'seen_at_check':fetched,'excluded_at_check':excluded,'retry_count':getattr(client,'retries',0)-retry_start,'consecutive_failures':(saved.get('consecutive_failures',0)+1) if error or partial else 0,'retry_events':getattr(client,'retry_log',[])[retry_start:],'retry_after_at':getattr(client,'retry_after',{}).get(s['endpoint'])}
  if crosscheck:state.update(crosscheck)
  states.append(state)
 # Reconcile actual retained records, not web index count alone.
 for s in states:
  own=[r for r in records if r['source']==s['id']]
  s.update(records=len(own),oldest=min((r['date'] for r in own),default=None),newest=max((r['date'] for r in own),default=None))
 from events import change_events
 result={'schema_version':2,'change_events':change_events(previous,records,now()),'collection_started_at':checked,'checked_at':now(),'collection_finished_at':now(),'records':records,'sources':states,'archive_reconciliation':recon,'monitoring':{'mode':'Saved snapshot','interval_hours':6,'schedule_state':'See live local monitor status (or GitHub Actions execution log)','delivery':'Browser opt-in; SMTP email opt-in in local monitor only','run_context':os.environ.get('GSI_RUN_CONTEXT','manual collection')}}
 atomic_json(output,result)
 print(f'Saved {len(records)} retained records; {sum(s["status"]=="Healthy" for s in states)}/{len(states)} fully healthy, {sum(s["status"]=="Partial" for s in states)} partial. Requests: {getattr(client,"requests","test")}',flush=True)
 return 0 if all(s['status']=='Healthy' for s in states) else 2 if any(s['status']=='Healthy' for s in states) else 1
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=ROOT/'public/data/updates.json');p.add_argument('--enrich-limit',type=int,default=12,choices=range(0,101),metavar='0..100');a=p.parse_args()
 from file_mutex import FileMutex
 lock=FileMutex(a.output.with_suffix('.lock'))
 if not lock.acquire():print('Another collector or backfill is active; retry later.');sys.exit(3)
 try:sys.exit(collect(a.output,a.enrich_limit))
 finally:lock.release()
