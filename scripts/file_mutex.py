"""Cross-process nonblocking lock released by the OS even after a crash.
The marker file may remain; its existence alone never means a run is active.
"""
import os
from pathlib import Path
class FileMutex:
    def __init__(self,path):self.path=Path(path);self.file=None
    def acquire(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        fd=os.open(self.path,os.O_CREAT|os.O_RDWR,0o600);f=os.fdopen(fd,'r+b')
        if os.fstat(fd).st_size==0:f.write(b'0');f.flush()
        f.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(fd,msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except (OSError,BlockingIOError):f.close();return False
        self.file=f;return True
    def release(self):
        if not self.file:return
        f=self.file;self.file=None;f.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(f.fileno(),fcntl.LOCK_UN)
        finally:f.close()
    @classmethod
    def busy(cls,path):
        lock=cls(path)
        if not lock.acquire():return True
        lock.release();return False
