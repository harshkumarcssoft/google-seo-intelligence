import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from collect import crosscheck_docs_feed,base_record,merge,now
from archive_audit import sitemap_audit

class ExtraArchiveTests(unittest.TestCase):
 def test_doc_what_why_crosscheck_no_duplicate(self):
  title='Updated official documentation';d='2026-12-11';old=base_record('docs',d+'|fixture',title,'What: updated guidance. Why: To clarify eligibility.','https://developers.google.com/search/updates#december-2026',d,'documentation')
  raw=b'<rss><channel><item><title>Updated official documentation</title><link>https://developers.google.com/search/updates#december-2026</link><pubDate>Fri, 11 Dec 2026 00:00:00 GMT</pubDate><description>&lt;p&gt;&lt;b&gt;What&lt;/b&gt;: Updated eligibility guidance.&lt;/p&gt;&lt;p&gt;&lt;b&gt;Why&lt;/b&gt;: To clarify requirements for publishers.&lt;/p&gt;</description></item></channel></rss>'
  rows,n,ex,m,a=crosscheck_docs_feed(raw,[old]);self.assertEqual((n,ex,m,a),(1,0,1,0))
  self.assertEqual(len(merge([old],rows,now())),1);self.assertIn('clarify requirements',rows[0]['source_why']);self.assertIn('docs_feed',rows[0]['also_sources'])
 def test_sitemap_partial_and_observed_candidates(self):
  a='https://developers.google.com/search/blog/2026/12/example'
  b='https://developers.google.com/search/blog/2025/01/extra'
  class F:
   def get(self,url,**kw):
    if url.endswith('/sitemap.xml'):return b'<sitemapindex><sitemap><loc>https://developers.google.com/sitemap1.xml</loc></sitemap><sitemap><loc>https://developers.google.com/sitemap2.xml</loc></sitemap></sitemapindex>'
    if url.endswith('1.xml'):return ('<urlset><url><loc>'+a+'</loc></url><url><loc>'+b+'</loc></url></urlset>').encode()
    raise TimeoutError('fixture failure')
  result=sitemap_audit(F(),[{'url':a}]);self.assertEqual(result['status'],'Partial');self.assertEqual(result['children_ok'],1);self.assertEqual(result['overlap'],1);self.assertEqual(result['sitemap_only'],[b]);self.assertEqual(len(result['year_rows']),2)
if __name__=='__main__':unittest.main()

class HistoricalDateTest(unittest.TestCase):
 def test_malformed_nested_date_paragraph_uses_direct_marker(self):
  from collect import parse_article
  u='https://developers.google.com/search/blog/2007/12/fixture'
  raw=f'<html><head><link rel="canonical" href="{u}"></head><body><h1 class="devsite-page-title">Video update</h1><div class="devsite-article-body"><p class="gargardate">Monday, December 17, 2007<p>This official release describes new structured video sitemap features.</p></p></div></body></html>'.encode()
  r=parse_article(raw,{'url':u});self.assertEqual(r['date'],'2007-12-17');self.assertEqual(r['canonical_state'],'Exact rel=canonical match')
