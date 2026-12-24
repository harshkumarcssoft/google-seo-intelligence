"""Local scheduler and opt-in SMTP alert dispatcher. Private configuration never in public data."""
from __future__ import annotations
import argparse, json, os, re, smtplib, ssl, subprocess, sys, threading, time
from datetime import datetime,timezone,timedelta
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlparse
from collect import ROOT,atomic_json,now
from file_mutex import FileMutex
PRIVATE=ROOT/'.gsi-private'
SNAPSHOT=ROOT/'public/data/updates.json'
EMAIL_RE=re.compile(r"^[^\s@<>\r\n]+@[^\s@<>\r\n]+\.[^\s@<>\r\n]+$")
def load(path,default):
    try:return json.loads(path.read_text(encoding='utf8'))
    except FileNotFoundError:return default
def private_write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if os.name!='nt':
        try:path.parent.chmod(0o700)
        except OSError:pass
    atomic_json(path,data)
    if os.name!='nt':path.chmod(0o600)
def epoch(ts):
    try:return datetime.fromisoformat(ts.replace('Z','+00:00')).timestamp()
    except (ValueError,AttributeError,TypeError):return 0
def iso(ts):return datetime.fromtimestamp(ts,timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
def valid_email(e):return isinstance(e,str) and len(e)<=254 and EMAIL_RE.fullmatch(e) is not None
def mask(e):
    name,sep,domain=e.partition('@');return (name[:2]+'***@'+domain) if sep else ''
def alert_default():return {'smtp':{},'subscribers':[],'delivery':[]}
def source_match(e,sub):
    return (sub['importance']=='all' or e.get('importance')=='High') and (sub['channel']=='all' or e.get('channel')==sub['channel'])
def validate_smtp(data,old):
    host=str(data.get('host','')).strip()
    if not re.fullmatch(r'[A-Za-z0-9.-]{1,253}',host) or '.' not in host:raise ValueError('Enter your SMTP provider hostname (for example smtp.gmail.com).')
    port=int(data.get('port',587))
    if port not in (465,587):raise ValueError('Use secure SMTP port 465 or 587.')
    sender=str(data.get('sender','')).strip()
    if not valid_email(sender):raise ValueError('Enter a valid sender email address.')
    user=str(data.get('username','')).strip()
    secret=str(data.get('password','')) or (old.get('password','') if old.get('host')==host and old.get('port')==port and old.get('username')==user else '')
    if not user or not secret:raise ValueError('SMTP username and app password are required.')
    if len(user)>254 or len(secret)>1024 or '\r' in user or '\n' in user:raise ValueError('Invalid SMTP credentials.')
    return dict(host=host,port=port,sender=sender,username=user,password=secret)
def smtp_send(config,recipient,subject,body):
    if not config or not config.get('password'):raise RuntimeError('SMTP is not configured')
    msg=EmailMessage();msg['From']=config['sender'];msg['To']=recipient;msg['Subject']=subject;msg.set_content(body)
    context=ssl.create_default_context()
    if config['port']==465:
        with smtplib.SMTP_SSL(config['host'],465,timeout=20,context=context) as client:
            client.login(config['username'],config['password']);refused=client.send_message(msg)
    else:
        with smtplib.SMTP(config['host'],587,timeout=20) as client:
            client.ehlo();client.starttls(context=context);client.ehlo();client.login(config['username'],config['password']);refused=client.send_message(msg)
    if refused:raise RuntimeError('SMTP provider rejected the recipient')
def safe_error(exc):
    # Never show provider response strings which could contain credentials or addresses.
    code=getattr(exc,'smtp_code',None)
    return type(exc).__name__+(f' (SMTP {code})' if code else '')+'. Check provider settings, credentials and connectivity.'
class Alerts:
    def __init__(self,private=PRIVATE,sender=smtp_send):
        self.file=private/'alerts.json';self.sender=sender;self.lock=threading.RLock()
    def config(self):return load(self.file,alert_default())
    def public(self):
        with self.lock:
            c=self.config();s=c.get('smtp',{})
            # Local UI can show the opted-in email addresses; password is never returned.
            return {'smtp':{k:s.get(k,'') for k in ('host','port','sender','username')},'configured':bool(s.get('password')),
                'subscribers':[{k:v for k,v in sub.items() if k not in ('sent','attempts')} for sub in c['subscribers']],
                'delivery':c.get('delivery',[])[-20:]}
    def update_smtp(self,data):
        with self.lock:
            c=self.config();c['smtp']=validate_smtp(data,c['smtp']);private_write(self.file,c)
    def clear_smtp(self):
        with self.lock:
            c=self.config();c['smtp']={};private_write(self.file,c)
    def subscribe(self,data):
        e=str(data.get('email','')).strip().lower()
        if not valid_email(e) or data.get('consent') is not True:raise ValueError('Valid email and explicit opt-in are required.')
        importance=data.get('importance','all');channel=data.get('channel','all')
        if importance not in ('all','high') or channel not in ('all','Organic SEO','Measurement','Paid media','Digital marketing'):raise ValueError('Invalid alert preference.')
        with self.lock:
            c=self.config();sub=next((s for s in c['subscribers'] if s['email']==e),None)
            if sub:sub.update(importance=importance,channel=channel)
            else:
                if len(c['subscribers'])>=20:raise ValueError('This local workspace supports up to 20 recipients.')
                c['subscribers'].append(dict(email=e,created_at=now(),importance=importance,channel=channel,sent=[],attempts={}))
            private_write(self.file,c)
    def unsubscribe(self,email):
        with self.lock:
            c=self.config();c['subscribers']=[s for s in c['subscribers'] if s['email']!=email];private_write(self.file,c)
    def _record(self,c,email,status,detail,event=None):
        c['delivery']=(c.get('delivery',[])+[dict(at=now(),recipient=mask(email),status=status,detail=detail,event_id=event)])[-100:]
    def test(self,email):
        with self.lock:
            c=self.config()
            if not any(s['email']==email for s in c['subscribers']):raise ValueError('Subscribe this email address before sending a test.')
            try:self.sender(c['smtp'],email,'Google SEO Intelligence — test notification','This is your requested test email. If it reached your inbox, your email notification path works. No tracking pixels or links.')
            except Exception as exc:
                result=safe_error(exc);self._record(c,email,'Failed test',result);private_write(self.file,c);return False,result
            self._record(c,email,'SMTP accepted test','Provider accepted the message; check inbox/spam to confirm receipt.');private_write(self.file,c);return True,'SMTP accepted the test. Please check your inbox or spam folder.'
    def dispatch(self,events):
        # No historical blast. Retain failures for retry; email per event and recipient.
        with self.lock:
            c=self.config()
            if not c.get('smtp',{}).get('password'):return {'accepted':0,'failed':0,'configured':False}
            ok=bad=0
            for sub in c['subscribers']:
                sent=set(sub.get('sent',[]));attempts=sub.setdefault('attempts',{})
                for e in reversed(events):
                    if ok+bad>=20:return {'accepted':ok,'failed':bad,'configured':True}
                    eid=e['event_id']
                    if eid in sent or epoch(e['observed'])<=epoch(sub['created_at']) or not source_match(e,sub):continue
                    prior=attempts.get(eid,{})
                    if prior.get('count',0)>=5 or (prior.get('next_retry') and epoch(prior['next_retry'])>time.time()):continue
                    try:
                        self.sender(c['smtp'],sub['email'],'Google SEO Intelligence — '+e['kind']+': '+e['title'][:100],f"{e['title']}\n{e['kind']} | {e['channel']}\nSource publication: {('Week of ' if e.get('date_precision')=='week' else '')+e['published']}\nDetected: {e['observed']} UTC\nOfficial source: {e['url']}\n\nManage or unsubscribe in the local app Settings.")
                    except Exception as exc:
                        n=prior.get('count',0)+1;attempts[eid]=dict(count=n,next_retry=iso(time.time()+min(3600,300*2**(n-1))))
                        self._record(c,sub['email'],'Failed' if n<5 else 'Failed — retry limit',safe_error(exc),eid);bad+=1
                    else:
                        sent.add(eid);attempts.pop(eid,None);self._record(c,sub['email'],'SMTP accepted','Provider accepted; inbox delivery not independently confirmed.',eid);ok+=1
                    sub['sent']=list(sent)[-1000:];private_write(self.file,c)
            return {'accepted':ok,'failed':bad,'configured':True}

class Monitor:
    def __init__(self,private=PRIVATE,snapshot=SNAPSHOT,interval=21600,retry=900,runner=None,alerts=None):
        self.private=private;self.snapshot=snapshot;self.state_file=private/'monitor.json';self.run_lock=private/'collection.lock';self.interval=interval;self.retry=retry
        self.runner=runner or self.run_collector;self.alerts=alerts or Alerts(private);self.stop_event=threading.Event();self.guard=threading.RLock();self.thread=None;self.active=False
    def is_busy(self):return self.active or FileMutex.busy(self.run_lock)
    def state(self):
        state=load(self.state_file,{});snap=load(self.snapshot,{})
        attempts=snap.get('sources',[])
        stale=[s['id'] for s in attempts if not s.get('last_success') or time.time()-epoch(s['last_success'])>self.interval*1.5 or s['status']!='Healthy']
        if state.get('running') and not self.is_busy():state.update(running=False,last_error='Previous collection interrupted; scheduler will retry when active.',next_due=now())
        state.update(scheduler_running=bool(self.thread and self.thread.is_alive()),interval_seconds=self.interval,stale_sources=stale,snapshot_checked_at=snap.get('checked_at'),snapshot_age_seconds=max(0,round(time.time()-epoch(snap.get('checked_at')))) if snap.get('checked_at') else None)
        return state
    def _persist(self,state):private_write(self.state_file,state)
    def run_collector(self):
        env=os.environ.copy();env['GSI_RUN_CONTEXT']='Local scheduler (actual run)'
        self.private.mkdir(parents=True,exist_ok=True)
        with (self.private/'collector.log').open('a',encoding='utf8') as log:
            return subprocess.run([sys.executable,str(ROOT/'scripts/collect.py'),'--output',str(self.snapshot),'--enrich-limit','12'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=1800,check=False).returncode
    def next_due(self):
        state=load(self.state_file,{})
        if state.get('running') and not self.is_busy():return time.time()-1
        ts=epoch(state.get('next_due'))
        if ts:return ts
        snap=load(self.snapshot,{})
        return epoch(snap.get('checked_at'))+self.interval
    def run_once(self,trigger='scheduled'):
        with self.guard:
            if self.active:return False
            self.private.mkdir(parents=True,exist_ok=True)
            lock=FileMutex(self.run_lock)
            if not lock.acquire():return False
            self.active=True
        state=load(self.state_file,{})
        state.update(running=True,last_start=now(),trigger=trigger,last_error=None)
        self._persist(state)
        try:
            try:rc=self.runner()
            except Exception as exc:rc=99;state['last_error']=type(exc).__name__
            snap=load(self.snapshot,{})
            issues=[s for s in snap.get('sources',[]) if s.get('status')!='Healthy']
            state.update(running=False,last_finish=now(),exit_code=rc,run_count=state.get('run_count',0)+1,scheduled_runs=state.get('scheduled_runs',0)+(trigger=='scheduled'))
            success=rc==0 and not issues
            if success:state.update(last_success=now(),consecutive_failures=0)
            else:
                state['consecutive_failures']=state.get('consecutive_failures',0)+1
                state['last_error']=state.get('last_error') or f'Collector exit {rc}; {len(issues)} source errors/partial checks'
            # Short retry on failure, cap 3 attempts; then normal schedule.
            state['next_due']=iso(max(time.time()+(self.retry if not success and state['consecutive_failures']<4 else self.interval),max((epoch(s.get('retry_after_at')) for s in issues),default=0)))
            state['history']=(state.get('history',[])+[dict(at=state['last_finish'],trigger=trigger,exit_code=rc,issues=len(issues),success=success)])[-25:]
            self._persist(state)
            self.alerts.dispatch(snap.get('change_events',[]))
            return success
        finally:
            self.active=False;lock.release()
    def _loop(self):
        while not self.stop_event.is_set():
            if time.time()>=self.next_due():
                self.run_once('scheduled')
            # Retry failed SMTP deliveries even when no fresh collection due.
            try:self.alerts.dispatch(load(self.snapshot,{}).get('change_events',[]))
            except Exception:pass
            self.stop_event.wait(min(15,max(.2,self.interval/4)))
    def start(self):
        if self.thread and self.thread.is_alive():return
        self.thread=threading.Thread(target=self._loop,daemon=True,name='gsi-scheduler');self.thread.start()
    def stop(self):self.stop_event.set()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--once',action='store_true');p.add_argument('--due',action='store_true',help='Only collect if a scheduled check is due');a=p.parse_args()
    m=Monitor()
    if a.due:
        if time.time()<m.next_due():
            m.alerts.dispatch(load(m.snapshot,{}).get('change_events',[]));print('Scheduled wake: next collection not due yet');raise SystemExit(0)
        raise SystemExit(0 if m.run_once('scheduled') else 2)
    if a.once:raise SystemExit(0 if m.run_once('manual') else 2)
    m.start()
    try:
        while True:time.sleep(1)
    except KeyboardInterrupt:m.stop()
