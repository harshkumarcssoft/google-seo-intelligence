import sys,json,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import collect
STAMP="2026-12-23T00:00:00Z"
def incident(title,updates,end=None):
 return dict(id='a',external_desc=title,service_name='Ranking',created='2026-11-24T15:03:11Z',begin='2026-11-24T15:02:00Z',end=end,updates=[dict(when=t,text=m) for t,m in updates])
class CollectionTests(unittest.TestCase):
 def test_december_regression(self):
  e=incident("December 2026 core update",[("2026-11-24T15:03:11Z","Preannounced the December 2026 core update. This update is scheduled to be released in December 2026."),("2026-12-16T16:35:47Z","Released the December 2026 core update on December 2, 2026. The rollout may take up to 3 weeks to complete."),("2026-12-18T10:09:53Z","The rollout was complete as of December 18, 2026.")],"2026-12-18T10:10:00Z")
  r=collect.parse_status(json.dumps([e]))[0]
  self.assertEqual((r['start'],r['end'],r['status']),('2026-12-02','2026-12-18','Completed'));self.assertEqual(r['start_notice_at'],'2026-12-16T16:35:47Z');self.assertEqual(r['events'][1]['event_date'],'2026-12-02')
 def test_january_preannounced_open(self):
  e=incident("January 2027 core update",[("2026-12-16T22:51:05Z","Preannounced the January 2027 core update. This update is scheduled to be released in January 2027.")])
  r=collect.parse_status(json.dumps([e]))[0]
  self.assertEqual(r['status'],'Pre-announced');self.assertEqual(r['incident_status'],'Open');self.assertIsNone(r['start'])
 def test_date_uncertain_not_message_day(self):
  e=incident("Core update",[("2026-12-08T08:29:34Z","Released the core update. The rollout may take a week.")])
  r=collect.parse_status(json.dumps([e]))[0];self.assertEqual(r['status'],'Rolling out');self.assertIsNone(r['start']);self.assertTrue(r['start_notice_at'])
 def test_closed_incident_not_completion(self):
  e=incident("Core update",[("2026-12-08T08:29:34Z","Released the core update.")],"2026-12-09T00:00:00Z")
  r=collect.parse_status(json.dumps([e]))[0];self.assertNotEqual(r['status'],'Completed');self.assertIsNone(r['end'])
 def test_nonranking_incident_is_not_rollout(self):
  e=incident("Serving was experiencing an issue",[("2026-02-25T04:10:00Z","Service restored.")],"2026-02-25T04:10:00Z");e['service_name']='Serving'
  r=collect.parse_status(json.dumps([e]))[0];self.assertEqual(r['kind'],'incident');self.assertEqual(r['status'],'Service issue closed');self.assertNotIn('start',r)
 def test_abbreviated_article_date(self):
  self.assertEqual(collect.dayparse('Tuesday, Aug 27, 2024'),'2024-08-27')
 def test_two_entries_same_date_anchor(self):
  html=b'<div class="devsite-article-body"><h2 id="december-2026">December 2026</h2><dl><dt>December 11</dt>'+b''.join(f'<dd><h3 id="title-{i}">Title {i}</h3><p>What: text {i}.</p></dd>'.encode() for i in range(35))+b'</dl></div>'
  rows=collect.parse_docs(html);self.assertEqual(len(rows),35);m=collect.merge([],rows,STAMP);self.assertEqual(len(collect.merge(m,rows,STAMP)),35)
 def test_multi_heading_dd(self):
  docs=b'<div class="devsite-article-body"><h2 id="december-2026">December 2026</h2><dl><dt>December 4</dt><dd><h3 id="a">First</h3><p>First body</p><h3 id="b">Second</h3><p>Second body</p></dd>'+b''.join(f'<dd><h3 id="x{i}">Extra {i}</h3><p>Extra body</p></dd>'.encode() for i in range(32))+b'</dl></div>'
  r=collect.parse_docs(docs);self.assertEqual(len(r),34);self.assertEqual(r[0]['summary'],'First body');self.assertEqual(r[1]['summary'],'Second body');self.assertTrue(r[1]['url'].endswith('#b'))
 def test_revision_and_no_deletion(self):
  r=collect.base_record('docs','a','Title','old','https://developers.google.com/search/updates','2026-12-11','documentation')
  p=collect.merge([], [r], STAMP);n=collect.merge(p,[{**r,'summary':'new'}],'2026-12-24T00:00:00Z')
  self.assertEqual(len(n),1);self.assertEqual(n[0]['revisions'][0]['summary'],'old');self.assertEqual(collect.merge(n,[],STAMP),n)
 def test_blog_index_does_not_downgrade(self):
  u=collect.BLOG+'/2026/12/example'
  r=collect.base_record('blog',u,'Archive title','',u,'2026-12','announcement',verification='Archive index')
  article={**r,'date':'2026-12-09','date_precision':'day','canonical_state':'Exact rel=canonical match','verification':'Official source','summary':'Real excerpt'}
  p=collect.merge([], [article], STAMP);n=collect.merge(p,[r],STAMP)
  self.assertEqual(n[0]['summary'],'Real excerpt');self.assertEqual(n[0]['date'],'2026-12-09')
 def test_canonical_mismatch_rejected(self):
  with self.assertRaises(ValueError):collect.parse_article(b'<link rel="canonical" href="https://developers.google.com/search/blog/2026/12/other">',{'url':collect.BLOG+'/2026/12/example'})
 def test_archive_reconcile_counts(self):
  u=collect.BLOG+'/2005/08/article'
  r=collect.base_record('blog',u,'Article','',u,'2005-08','announcement',verification='Archive index')
  x=collect.reconcile([r],[r],STAMP);self.assertEqual((x['index_total'],x['matched'],x['pending'],x['canonical_verified']),(1,1,1,0))
 def test_changed_and_shared_product_url(self):
  u='https://blog.google/products/article'
  a=collect.base_record('google_search',u,'Title','summary',u,'2026-12-01','announcement')
  b=collect.base_record('small_business',u,'Title','summary',u,'2026-12-01','announcement')
  p=collect.merge([a],[b],STAMP);self.assertEqual(len(p),1);self.assertEqual(p[0]['source'],'google_search');self.assertIn('small_business',p[0]['also_sources'])
 def test_failure_then_recovery_atomic(self):
  # Temporarily use a single source, injected transport; no internet required in regression test.
  old=collect.SOURCES;collect.SOURCES=[collect.SOURCE_MAP['status']]
  try:
   e=incident("Core update",[("2026-12-08T08:29:34Z","Released the core update on December 8, 2026.")])
   class Good:
    requests=0
    def get(self,u):return json.dumps([e]).encode()
   class Bad:
    requests=0
    def get(self,u):raise OSError('fixture network outage')
   with tempfile.TemporaryDirectory() as td:
    p=Path(td)/'data.json';self.assertEqual(collect.collect(p,0,Good()),0);before=json.loads(p.read_text())
    self.assertEqual(collect.collect(p,0,Bad()),1);failed=json.loads(p.read_text());self.assertEqual(failed['records'],before['records']);self.assertEqual(failed['sources'][0]['last_success'],before['sources'][0]['last_success']);self.assertEqual(failed['sources'][0]['status'],'Error')
    self.assertEqual(collect.collect(p,0,Good()),0);recovered=json.loads(p.read_text());self.assertEqual(recovered['sources'][0]['status'],'Healthy');self.assertEqual(len(recovered['records']),1)
  finally:collect.SOURCES=old
 def test_analytics_shared_date_anchor(self):
  html=b'<article class="article-container"><h2 id="date">December 11, 2026</h2><h3>One</h3><p>Description 1.</p><h3>Two</h3><p>Description 2.</p></article>'
  r=collect.parse_ga(html,'analytics');self.assertEqual(len(r),2);self.assertEqual(r[0]['url'],r[1]['url']);self.assertNotEqual(r[0]['id'],r[1]['id'])
if __name__=="__main__":unittest.main()
