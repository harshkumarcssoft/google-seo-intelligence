"""Import only v1-only records without replacing corrected v2 source evidence."""
import argparse,json,shutil
from pathlib import Path
from collect import ROOT,identity,migrate,atomic_json,now
def import_legacy(old_path,new_path):
 old=json.loads(old_path.read_text(encoding='utf-8'));new=json.loads(new_path.read_text(encoding='utf-8'))
 if old.get('schema_version')!=1 or new.get('schema_version')!=2:raise ValueError('Expected a v1 backup and a v2 snapshot')
 seen={identity(r) for r in new['records']};ids={r['id'] for r in new['records']};added=[]
 for r in migrate(old['records']):
  k=identity(r)
  if k not in seen and r['id'] not in ids:
   r['verification']='Imported v1 record; recheck pending';added.append(r);seen.add(k);ids.add(r['id'])
 backups=ROOT/'_backups';backups.mkdir(exist_ok=True)
 backup=backups/('snapshot-before-import-'+now().replace(':','').replace('-','')+'.json')
 shutil.copy2(new_path,backup)
 new['records']=sorted(new['records']+added,key=lambda r:(r['date'],r['title']),reverse=True)
 for s in new['sources']:
  own=[r for r in new['records'] if r['source']==s['id']]
  s.update(records=len(own),oldest=min((r['date'] for r in own),default=None),newest=max((r['date'] for r in own),default=None))
 new['migration']={'imported_at':now(),'added_legacy_only':len(added),'original_v2_backup':'Local _backups directory'}
 atomic_json(new_path,new);return len(added)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('legacy',type=Path);p.add_argument('--output',type=Path,default=ROOT/'public/data/updates.json');a=p.parse_args()
 try:
  n=import_legacy(a.legacy,a.output);print(f'Imported {n} legacy-only records. Existing v2 records kept; pre-import snapshot backed up.')
 except Exception as e:print('Import failed:',e);raise SystemExit(1)
