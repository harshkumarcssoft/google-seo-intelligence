import sys,tempfile,unittest,subprocess,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from file_mutex import FileMutex
class FileMutexTests(unittest.TestCase):
 def test_retained_marker_does_not_block(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'test.lock';a=FileMutex(p);self.assertTrue(a.acquire());self.assertTrue(FileMutex.busy(p));a.release();self.assertTrue(p.exists());self.assertFalse(FileMutex.busy(p))
 def test_crash_releases_process_lock(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'test.lock';script=Path(__file__).resolve().parents[1]/'scripts'
   proc=subprocess.Popen([sys.executable,'-u','-c',f'import sys,time;sys.path.insert(0,{str(script)!r});from file_mutex import FileMutex;lock=FileMutex({str(p)!r});assert lock.acquire();print("locked",flush=True);time.sleep(30)'],stdout=subprocess.PIPE,text=True)
   try:
    self.assertEqual(proc.stdout.readline().strip(),'locked');self.assertTrue(FileMutex.busy(p))
    proc.kill();proc.wait(timeout=5)
    self.assertFalse(FileMutex.busy(p))
   finally:
    if proc.poll() is None:proc.kill();proc.wait()
    proc.stdout.close()
if __name__=='__main__':unittest.main()
