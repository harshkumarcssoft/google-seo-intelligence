"""Import additional records from a backed-up v2 snapshot without losing v2.1 evidence."""
import argparse,json,shutil
from pathlib import Path
from collect import ROOT,valid_url,identity,reconcile,atomic_json,now

def migrate_v2(source,target):
    old=json.loads(source.read_text(encoding='utf8'));new=json.loads(target.read_text(encoding='utf8'))
    if old.get('schema_version')!=2 or new.get('schema_version')!=2:raise ValueError('Expected two schema v2 snapshots')
    originals=new['records'];rows={identity(r):dict(r) for r in originals};ids={r['id'] for r in originals};added=upgraded=0
    for r in old['records']:
        if not valid_url(r.get('url')) or not r.get('date') or not r.get('id'):continue
        k=identity(r);current=rows.get(k)
        if not current and r['id'] not in ids:
            rows[k]={**r,'migration_note':'Imported from user v2 backup; original source check timestamp retained'};ids.add(r['id']);added+=1
        elif current and r['source']=='blog' and r.get('canonical_state')=='Exact rel=canonical match' and current.get('canonical_state')!='Exact rel=canonical match':
            rows[k]={**r,'id':current['id'],'first_seen':min(current.get('first_seen') or now(),r.get('first_seen') or now()),'migration_note':'More complete prior article verification retained'};upgraded+=1
    folder=ROOT/'_backups' if target.resolve()==(ROOT/'public/data/updates.json').resolve() else target.parent/'_backups';folder.mkdir(parents=True,exist_ok=True)
    backup=folder/('v2.1-pre-import-'+now().replace(':','').replace('-','')+'.json')
    shutil.copy2(target,backup)
    new['records']=sorted(rows.values(),key=lambda r:(r['date'],r['title']),reverse=True)
    for state in new['sources']:
        own=[r for r in new['records'] if r['source']==state['id']]
        state.update(records=len(own),oldest=min((r['date'] for r in own),default=None),newest=max((r['date'] for r in own),default=None))
    old_a=new.get('archive_reconciliation') or {}
    sitemap_only={e.get('canonical_url') for e in (old_a.get('sitemap_audit') or {}).get('sitemap_only_disposition',[]) if e.get('state')=='Distinct official canonical'}
    index=[r for r in originals if r['source']=='blog' and r['url'] not in sitemap_only and not r.get('sitemap_discovery')]
    if old_a.get('index_total') and len(index)!=old_a['index_total']:raise ValueError('Cannot safely reconcile the original navigation scope; backup preserved, no snapshot replaced')
    # Date precision remains the original official archive month check. Retain external sitemap audit.
    a=reconcile(index,new['records'],old_a.get('checked_at',now()),old_a.get('errors'),old_a.get('sitemap_status'))
    if old_a.get('sitemap_audit'):a['sitemap_audit']=old_a['sitemap_audit']
    new['archive_reconciliation']=a;new['migration']={'imported_at':now(),'added':added,'article_upgrades':upgraded}
    atomic_json(target,new);return added,upgraded
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('backup',type=Path);p.add_argument('--output',type=Path,default=ROOT/'public/data/updates.json');a=p.parse_args()
    n,u=migrate_v2(a.backup,a.output);print(f'Imported {n} legacy-only records; upgraded {u} verified articles. Previous snapshot backed up.')
