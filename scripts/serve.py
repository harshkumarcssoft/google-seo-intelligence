"""Loopback-only app runtime, live scheduler/alert endpoints, compressed snapshot."""
from __future__ import annotations
import argparse,gzip,json,os,re,threading
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
from monitor import Monitor,ROOT,SNAPSHOT,PRIVATE

def handler_factory(monitor,dist):
    class Handler(SimpleHTTPRequestHandler):
        server_version='GSI/2.1'
        cache_lock=threading.Lock();cached=None
        def __init__(self,*a,**k):super().__init__(*a,directory=str(dist),**k)
        def valid_host(self):
            return self.headers.get('Host','').split(':')[0] in ('127.0.0.1','localhost')
        def json_response(self,data,status=200):
            raw=json.dumps(data,ensure_ascii=False).encode();self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(raw)
        def do_GET(self):
            if not self.valid_host():self.send_error(403);return
            path=urlparse(self.path).path
            if path=='/api/health':self.json_response(monitor.state());return
            if path=='/api/alerts':self.json_response(monitor.alerts.public());return
            if path=='/data/updates.json':
                try:
                    stat=monitor.snapshot.stat();tag=f'"{stat.st_mtime_ns:x}-{stat.st_size:x}"'
                    if self.headers.get('If-None-Match')==tag:
                        self.send_response(304);self.send_header('ETag',tag);self.end_headers();return
                    with self.cache_lock:
                        if not self.__class__.cached or self.__class__.cached[0]!=tag:
                            raw=monitor.snapshot.read_bytes();self.__class__.cached=(tag,raw,gzip.compress(raw,compresslevel=5))
                        _,raw,compressed=self.__class__.cached
                    use_gzip='gzip' in self.headers.get('Accept-Encoding','')
                    body=compressed if use_gzip else raw
                    self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('ETag',tag);self.send_header('Cache-Control','no-cache');self.send_header('Vary','Accept-Encoding');self.send_header('Content-Length',str(len(body)))
                    if use_gzip:self.send_header('Content-Encoding','gzip')
                    self.end_headers();self.wfile.write(body)
                except OSError:self.send_error(503,'Snapshot unavailable')
                return
            if path.startswith('/api/'):self.json_response({'error':'Unknown endpoint'},404);return
            super().do_GET()
        def do_POST(self):
            # Prevent remote web origins from using local email or monitor APIs.
            expected='http://'+self.headers.get('Host','')
            if not self.valid_host() or self.headers.get('Origin')!=expected or self.headers.get('Content-Type','').split(';')[0]!='application/json' or self.headers.get('X-GSI-Local')!='1':
                self.json_response({'error':'Only the same local app may modify settings'},403);return
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<16384:raise ValueError('Invalid request size')
                d=json.loads(self.rfile.read(size));path=urlparse(self.path).path
                if not isinstance(d,dict):raise ValueError('Invalid settings')
                if path=='/api/smtp':monitor.alerts.update_smtp(d)
                elif path=='/api/clear-smtp':monitor.alerts.clear_smtp()
                elif path=='/api/subscribe':monitor.alerts.subscribe(d)
                elif path=='/api/unsubscribe':monitor.alerts.unsubscribe(d.get('email'))
                elif path=='/api/test-email':
                    ok,message=monitor.alerts.test(d.get('email'));self.json_response({'ok':ok,'message':message},200 if ok else 502);return
                elif path=='/api/collect':
                    if monitor.is_busy():self.json_response({'error':'A collector is already running'},409);return
                    threading.Thread(target=monitor.run_once,args=('manual retry',),daemon=True).start()
                    self.json_response({'ok':True,'message':'Collection requested; check live status for result.'},202);return
                else:self.json_response({'error':'Unknown endpoint'},404);return
                self.json_response({'ok':True})
            except (ValueError,TypeError,json.JSONDecodeError) as e:self.json_response({'error':str(e)[:220]},400)
            except Exception:self.json_response({'error':'Local operation failed; check local monitor logs'},500)
    return Handler

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=4321);p.add_argument('--interval',type=int,default=21600);p.add_argument('--no-schedule',action='store_true');a=p.parse_args()
    dist=ROOT/'dist'
    if not (dist/'index.html').exists():raise SystemExit('Build the app first (START.bat does this automatically).')
    m=Monitor(interval=a.interval);server=ThreadingHTTPServer(('127.0.0.1',a.port),handler_factory(m,dist))
    if not a.no_schedule:m.start()
    print(f'Google SEO Intelligence — http://127.0.0.1:{a.port}/ (keep this window open)',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:m.stop();server.server_close()
