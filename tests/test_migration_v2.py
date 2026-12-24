import sys,json,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from migrate_v2 import migrate_v2
class MigrationV2Test(unittest.TestCase):
 def test_sitemap_discovery_not_added_to_navigation_denominator(self):
  root=Path(__file__).resolve().parents[1]
  d=json.loads((root/'public/data/updates.json').read_text())
  a=d.get('archive_reconciliation')
  if not a or not a.get('sitemap_audit'):self.skipTest('No independent sitemap audit in this snapshot')
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);old=p/'old.json';new=p/'new.json'
   old.write_text(json.dumps(d));new.write_text(json.dumps(d))
   added,upgraded=migrate_v2(old,new);result=json.loads(new.read_text())
   self.assertEqual((added,upgraded),(0,0))
   self.assertEqual(result['archive_reconciliation']['index_total'],a['index_total'])
   self.assertEqual(result['archive_reconciliation']['canonical_verified'],a['canonical_verified'])
   self.assertEqual(len(result['records']),len(d['records']))
