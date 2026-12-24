"""Publication notifications: never treat historical enrichment as a new release."""
import hashlib
from datetime import datetime,timezone,timedelta

def change_events(previous,records,checked):
    prev={r['id']:r for r in previous.get('records',[])}
    events={e['event_id']:e for e in previous.get('change_events',[])}
    now=datetime.fromisoformat(checked.replace('Z','+00:00'))
    cutoff=(now-timedelta(days=30)).date().isoformat()
    current=now.date().isoformat()
    if prev:
        for r in records:
            old=prev.get(r['id'])
            if r.get('verification') in ('Archive index','Official heading only') or len(r.get('date',''))<10:continue
            recent=cutoff<=r['date'][:10]<=current
            # New official publication or changed explicit ranking/service status.
            if not old and recent:kind='New update'
            elif old and r['kind'] in ('algorithm','incident') and any(old.get(k)!=r.get(k) for k in ('status','start','end','incident_status')):
                latest=max([str(x) for x in [r.get('updated'),r.get('start_notice_at'),r.get('end_notice_at'),*[e.get('date') for e in r.get('events',[])]] if x] or [r['date']])
                if not cutoff<=latest[:10]<=current:continue
                kind='Status changed'
            else:continue
            event_id=hashlib.sha256(f"{r['id']}|{kind}|{r.get('status')}|{r.get('start')}|{r.get('end')}|{r.get('updated') if kind=='Status changed' else ''}".encode()).hexdigest()[:24]
            events.setdefault(event_id,dict(event_id=event_id,record_id=r['id'],kind=kind,title=r['title'],url=r['url'],source=r['source'],channel=r['channel'],importance=r['importance'],observed=checked,published=r['date'],date_precision=r.get('date_precision','day')))
    return sorted((e for e in events.values() if e['observed'][:10]>=cutoff),key=lambda e:e['observed'],reverse=True)[:300]
