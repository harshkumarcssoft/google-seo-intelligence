"""Real TLS SMTP protocol to an isolated local sink; no external email or credentials."""
import shutil,ssl,socketserver,subprocess,tempfile,threading,unittest,sys,smtplib
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from monitor import smtp_send

@unittest.skipUnless(shutil.which('openssl'),'OpenSSL command required for temporary test certificate')
class SMTPTransportTest(unittest.TestCase):
 def test_starttls_auth_and_mail_submission(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp);cert=p/'cert.pem';key=p/'key.pem'
   subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1','-keyout',str(key),'-out',str(cert),'-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   server_context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);server_context.load_cert_chain(cert,key)
   real_context=ssl.create_default_context(cafile=str(cert))
   delivered=[]
   class Handler(socketserver.BaseRequestHandler):
    def handle(self):
     sock=self.request;f=sock.makefile('rb');secured=False;authenticated=False;mail=False
     def reply(line):sock.sendall(line.encode()+b'\r\n')
     reply('220 localhost SMTP fixture')
     try:
      while True:
       line=f.readline().decode('utf8','replace').rstrip('\r\n')
       if not line:break
       cmd=line.split(' ',1)[0].upper()
       if cmd=='EHLO':
        sock.sendall(b'250-localhost\r\n'+(b'250 AUTH PLAIN LOGIN\r\n' if secured else b'250 STARTTLS\r\n'))
       elif cmd=='STARTTLS':
        reply('220 Ready for TLS');f.close();sock=server_context.wrap_socket(sock,server_side=True);f=sock.makefile('rb');secured=True
       elif cmd=='AUTH' and secured:authenticated=True;reply('235 Authentication successful')
       elif cmd=='MAIL' and authenticated:mail=True;reply('250 Sender accepted')
       elif cmd=='RCPT' and mail:reply('250 Recipient accepted')
       elif cmd=='DATA' and mail:
        reply('354 End data');lines=[]
        while True:
         d=f.readline()
         if not d or d==b'.\r\n':break
         lines.append(d)
        delivered.append(b''.join(lines));reply('250 Queued as TEST123')
       elif cmd=='QUIT':reply('221 Bye');break
       elif cmd=='RSET':reply('250 Reset')
       else:reply('503 Unexpected sequence')
     finally:f.close();sock.close()
   server=socketserver.ThreadingTCPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
   client=smtplib.SMTP
   try:
    # Port is redirected only in the test; production uses secure provider ports.
    with patch('monitor.smtplib.SMTP',side_effect=lambda host,port,timeout:client('localhost',server.server_address[1],timeout=timeout)),patch('monitor.ssl.create_default_context',return_value=real_context):
     smtp_send({'host':'localhost','port':587,'sender':'sender@example.test','username':'fixture','password':'fixture'},'recipient@example.test','Google SEO Intelligence test','A local TLS message.')
    self.assertEqual(len(delivered),1);self.assertIn(b'To: recipient@example.test',delivered[0]);self.assertIn(b'A local TLS message.',delivered[0])
   finally:server.shutdown();server.server_close();thread.join()
