"""Windows foreground activation and single persistent WebView2 host."""
import ctypes, os, subprocess, sys, threading, logging
from pathlib import Path

class Activation:
    def __init__(self):
        k=self.kernel=ctypes.WinDLL("kernel32",use_last_error=True)
        k.CreateEventW.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_wchar_p]
        k.CreateEventW.restype=ctypes.c_void_p
        k.SetEvent.argtypes=k.CloseHandle.argtypes=[ctypes.c_void_p]
        k.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_uint]
        self.handle=k.CreateEventW(None,False,False,"Local\\CollageOffice.RecordBook.Activate")
        self.existing=ctypes.get_last_error()==183
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        self.stopping=False
        self.ack=k.CreateEventW(None,True,False,"Local\\CollageOffice.RecordBook.Acknowledged")
        k.ResetEvent.argtypes=[ctypes.c_void_p]
        if not self.ack:
            raise ctypes.WinError(ctypes.get_last_error())
    def confirm(self):
        self.kernel.SetEvent(self.ack)
    def signal(self):
        self.kernel.ResetEvent(self.ack)
        if not self.kernel.SetEvent(self.handle):
            raise ctypes.WinError(ctypes.get_last_error())
        if self.kernel.WaitForSingleObject(self.ack,30000)!=0:
            raise RuntimeError("Record Book is still starting or unresponsive. Wait for startup to finish, then try Open application in the notification area.")
    def wait(self):
        return self.kernel.WaitForSingleObject(self.handle,300)==0 and not self.stopping
    def close(self):
        self.kernel.CloseHandle(self.ack)
        self.kernel.CloseHandle(self.handle)

class Window:
    def __init__(self, fallback, notify):
        self.child=None
        self.lock=threading.RLock()
        self.fallback=fallback
        self.notify=notify
        self.url=None
    def send(self,command):
        self.child.stdin.write(command+"\n")
        self.child.stdin.flush()
    def show(self,url):
        with self.lock:
            self.url=url
            if self.child and self.child.poll() is None:
                try:
                    self.send("SHOW")
                    return
                except OSError:
                    logging.exception("Could not reactivate window")
                    return
            try:
                host=Path(__file__).resolve().parent.parent/"RecordBook.exe"
                self.child=subprocess.Popen([str(host)],stdin=subprocess.PIPE,stdout=sys.stdout,stderr=sys.stderr,
                    text=True,encoding="utf-8",env={k:v for k,v in os.environ.items() if k not in
                    {"VAULT_KEY","OFFICE_KEY","COLLAGE_SETUP_TOKEN"}})
                self.send(url)
            except OSError:
                self.child=None
                self.failed()
    def failed(self):
        self.notify("The desktop window could not start. Check the Microsoft Edge WebView2 Runtime and .NET Framework. Opening in browser mode.")
        self.fallback(self.url)
    def monitor(self):
        with self.lock:
            if self.child and self.child.poll() is not None:
                code=self.child.returncode
                self.child=None
                if code:
                    self.failed()
    def close(self):
        with self.lock:
            if self.child and self.child.poll() is None:
                try:
                    self.send("EXIT")
                    self.child.wait(timeout=10)
                except (OSError,subprocess.TimeoutExpired):
                    logging.exception("Host exit delayed")
