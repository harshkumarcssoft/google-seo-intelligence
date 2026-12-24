"""Integrity tests of the bundled or subsequently collected snapshot."""
import json
import pathlib
import unittest
from collections import Counter
from urllib.parse import urlparse

class SnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((pathlib.Path(__file__).parents[1]/'public/data/updates.json').read_text(encoding='utf-8'))
        cls.records = cls.data['records']

    def test_unique_ids_and_source_identities(self):
        self.assertEqual(len({r['id'] for r in self.records}), len(self.records))
        self.assertEqual(len({(r['source'], r['identity']) for r in self.records}), len(self.records))

    def test_reconciliation_arithmetic(self):
        a = self.data['archive_reconciliation']
        for row in a['year_rows']:
            self.assertEqual(row['listed'], row['retained'] + row['missing'])
            self.assertEqual(row['retained'], row['canonical_verified'] + row['pending_canonical'])
        self.assertEqual(a['index_total'], sum(x['listed'] for x in a['year_rows']))
        self.assertEqual(a['canonical_verified'], sum(x['canonical_verified'] for x in a['year_rows']))

    def test_source_counts(self):
        counts = Counter(r['source'] for r in self.records)
        for source in self.data['sources']:
            self.assertEqual(source['records'], counts[source['id']])

    def test_official_google_links(self):
        for r in self.records:
            u = urlparse(r['url'])
            self.assertEqual(u.scheme, 'https', r['url'])
            self.assertTrue(u.hostname == 'google.com' or u.hostname.endswith('.google.com') or u.hostname == 'blog.google', r['url'])

    def test_sitemap_reconciliation_if_present(self):
        site=self.data.get('archive_reconciliation',{}).get('sitemap_audit')
        if not site:return
        self.assertEqual(len(set(site.get('sitemap_urls',[]))),len(site.get('sitemap_urls',[])))
        self.assertEqual(site['children_ok']+len(site.get('children_failed',[]))+site.get('children_pending',0),site['children_total'])
        if site.get('status')=='Reconciled':self.assertEqual(site['children_ok'],site['children_total'])
        for row in site.get('year_rows',[]):
            self.assertEqual(row['archive_listed'],row['overlap']+row['archive_not_observed'])
            self.assertEqual(row['sitemap_observed'],row['overlap']+row['sitemap_only'])
        for extra in site.get('sitemap_only_disposition',[]):
            if extra.get('canonical_url'):
                match=[r for r in self.records if r['url']==extra['canonical_url']]
                self.assertTrue(match);self.assertEqual(match[0]['canonical_state'],'Exact rel=canonical match')

    def test_bundled_regressions(self):
        by_title = {r['title']:r for r in self.records if r['source']=='status'}
        dec = by_title['December 2026 core update']
        self.assertEqual(dec['start'], '2026-12-02')
        self.assertEqual(dec['end'], '2026-12-18')
        self.assertTrue(dec['start_notice_at'].startswith('2026-12-16'))
        jan = by_title['January 2027 core update']
        # Subsequent real releases may legitimately change January's state.
        if self.data['checked_at'][:10] < '2027-01-01':
            self.assertEqual(jan['status'], 'Pre-announced')
            self.assertIsNone(jan['start'])
        article = next(r for r in self.records if r['url'].endswith('/search-console-api-ai-platforms'))
        self.assertEqual(article['date'], '2026-12-09')
        self.assertEqual(article['canonical_state'], 'Exact rel=canonical match')
