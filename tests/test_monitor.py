"""Isolated scheduled collection, retry, publication-event and private alert tests."""
import sys, tempfile,time,unittest,json,os
from pathlib import Path
from datetime import datetime,timezone,timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from monitor import Monitor,Alerts,private_write,load,iso,now,validate_smtp
from events import change_events
from collect import Client,base_record,merge,parse_feed,parse_version_notes,evidence_fields
from unittest.mock import patch
from urllib.error import HTTPError

def recent():return datetime.now(timezone.utc).date().isoformat()

class MonitoringTests(unittest.TestCase):
 def test_timer_failure_recovery(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);snap=root/'updates.json'; calls=[]
   def run():
    calls.append(time.time());healthy=len(calls)>1
    private_write(snap,{'checked_at':now(),'records':[],'sources':[{'id':'fixture','last_success':now() if healthy else None,'status':'Healthy' if healthy else 'Error'}]})
    return 0 if healthy else 2
   m=Monitor(private=root/'private',snapshot=snap,interval=2,retry=1,runner=run)
   private_write(m.state_file,{'next_due':iso(time.time()-1)})
   m.start()
   try:
    deadline=time.time()+6
    while time.time()<deadline and len(m.state().get('history',[]))<2:time.sleep(.1)
    s=m.state()
    self.assertGreaterEqual(s['scheduled_runs'],2);self.assertFalse(s['history'][0]['success']);self.assertTrue(s['history'][1]['success']);self.assertEqual(s['consecutive_failures'],0);self.assertEqual(s['stale_sources'],[])
   finally:m.stop();m.thread.join(timeout=2)
 def test_failed_source_staleness(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);snap=root/'data.json'
   private_write(snap,{'checked_at':now(),'records':[],'sources':[{'id':'old','status':'Healthy','last_success':'2020-01-01T00:00:00Z'},{'id':'err','status':'Error','last_success':now()}]})
   m=Monitor(private=root,snapshot=snap)
   self.assertEqual(m.state()['stale_sources'],['old','err'])
 def test_alerts_subscription_delivery_retry_dedup(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);deliver=[];fail=[True]
   def sender(c,e,s,b):
    if fail[0]:raise TimeoutError()
    deliver.append((e,s,b))
   a=Alerts(root,sender)
   with self.assertRaises(ValueError):a.subscribe({'email':'alerts@example.test','consent':False})
   a.subscribe({'email':'alerts@example.test','consent':True,'channel':'Measurement','importance':'high'})
   a.update_smtp({'host':'smtp.example.test','port':587,'sender':'sender@example.test','username':'sender@example.test','password':'fixture-secret'})
   self.assertNotIn('password',a.public()['smtp']);self.assertNotIn('fixture-secret',json.dumps(a.public()))
   c=a.config();c['subscribers'][0]['created_at']=iso(time.time()-30);private_write(a.file,c)
   e=dict(event_id='fixture',record_id='r',observed=now(),published=recent(),kind='New update',title='Fixture release',url='https://developers.google.com/search/blog',channel='Measurement',importance='High')
   self.assertEqual(a.dispatch([e])['failed'],1);self.assertEqual(a.dispatch([e])['failed'],0)
   c=a.config();c['subscribers'][0]['attempts']['fixture']['next_retry']=iso(time.time()-1);private_write(a.file,c);fail[0]=False
   self.assertEqual(a.dispatch([e])['accepted'],1);self.assertEqual(a.dispatch([e])['accepted'],0);self.assertEqual(len(deliver),1)
   self.assertTrue(a.test('alerts@example.test')[0]);self.assertEqual(len(deliver),2)
   a.unsubscribe('alerts@example.test');self.assertEqual(a.public()['subscribers'],[])
 def test_email_pref_filters_and_baseline(self):
  with tempfile.TemporaryDirectory() as td:
   a=Alerts(Path(td),lambda *args:self.fail('No delivery expected'))
   a.subscribe({'email':'x@example.test','consent':True,'channel':'Organic SEO','importance':'high'})
   a.update_smtp({'host':'smtp.example.test','port':465,'sender':'a@example.test','username':'u','password':'p'})
   e=dict(event_id='old',observed=iso(time.time()-100),channel='Organic SEO',importance='High')
   self.assertEqual(a.dispatch([e])['accepted'],0)
   self.assertEqual(a.dispatch([{**e,'event_id':'paid','observed':iso(time.time()+2),'channel':'Paid media'}])['accepted'],0)
 def test_event_release_and_no_backfill_alert(self):
  r=base_record('blog','https://developers.google.com/search/blog/2026/12/fixture','New update','New release','https://developers.google.com/search/blog/2026/12/fixture',recent(),'announcement')
  old={**r,'id':'other','date':'2006-01-01'}
  prev={'records':[old],'change_events':[]}
  events=change_events(prev,[r,old],now());self.assertEqual(len(events),1);self.assertEqual(events[0]['record_id'],r['id'])
  self.assertEqual(len(change_events({'records':[r,old],'change_events':events},[r,old],now())),1)
  self.assertEqual(change_events(prev,[{**r,'date':'2007-01-01'},old],now()),[])
  self.assertEqual(change_events(prev,[{**r,'verification':'Archive index'},old],now()),[])
 def test_status_change_event(self):
  r=base_record('status','fixture','Core update','Rollout','https://status.search.google.com/incidents/fixture',recent(),'algorithm')
  prev={'records':[{**r,'status':'Pre-announced'}]}
  e=change_events(prev,[{**r,'status':'Rolling out'}],now())
  self.assertEqual(e[0]['kind'],'Status changed')
 def test_retry_http_then_success(self):
  c=Client();c.robots['https://developers.google.com']=type('R',(),{'can_fetch':lambda self,*args:True})()
  with patch.object(c,'_get',side_effect=[HTTPError('url',503,'fixture',None,None),b'ok']),patch('collect.time.sleep'):
   self.assertEqual(c.get('https://developers.google.com/search/blog'),b'ok');self.assertEqual(c.retries,1)
 def test_source_week_precision_and_exclusion(self):
  raw=b'<div class="devsite-article-body"><h2 id="dec">Week of December 21, 2026</h2><p>AI shopping reports are available to help merchants.</p><h2>Undated</h2><p>Ignore</p></div>'
  rows=parse_version_notes(raw,'merchant_reports')
  self.assertEqual(len(rows),1);self.assertEqual(rows[0]['date_precision'],'week');self.assertEqual(rows[0]['channel'],'Measurement');self.assertIn('AI Search',rows[0]['topics'])
 def test_product_exclusion_and_dedup(self):
  rss=b'<rss><channel><item><title>Google Maps business listings</title><link>https://blog.google/products/maps/business/</link><pubDate>Wed, 23 Dec 2026 08:00:00 GMT</pubDate><description>Business listings update</description></item><item><title>Driving route</title><link>https://blog.google/products/maps/driving/</link><pubDate>Wed, 23 Dec 2026 08:00:00 GMT</pubDate><description>Navigation turn instructions</description></item></channel></rss>'
  rows,n,excluded=parse_feed(rss,'maps');self.assertEqual((len(rows),n,excluded),(1,2,1))
  second={**rows[0],'source':'small_business','id':'second'}
  self.assertEqual(len(merge(rows,[second],now())),1)
 def test_evidence_source_context_not_invented(self):
  e=evidence_fields('The API is available to help developers compare reports. You should review the new reporting guide.')
  self.assertIn('help developers',e['why_evidence']);self.assertIn('should review',e['action_evidence'])
  self.assertIsNone(evidence_fields('A notice was published.')['why_evidence'])
if __name__=='__main__':unittest.main()
