"""Smoke test only on a disposable GitHub-hosted Windows runner, after fixture checks."""
import os, sys, time, ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import launcher

assert os.environ.get('GITHUB_ACTIONS') == 'true'
assert (launcher.DATA/'fictional-rc63-check.json').is_file()
link=Path(sys.argv[1])
assert link.is_file()
u=c.WinDLL('user32',use_last_error=True)
u.FindWindowW.restype=w.HWND
u.FindWindowW.argtypes=[w.LPCWSTR,w.LPCWSTR]
for f in [u.IsWindowVisible,u.IsWindow,u.IsIconic,u.ShowWindow,u.GetWindowThreadProcessId,u.SendMessageW]:
    f.argtypes=[w.HWND]
u.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)]
u.ShowWindow.argtypes=[w.HWND,c.c_int]
u.SendMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
def wait(predicate,stage):
    for _ in range(120):
        result=predicate()
        if result:return result
        time.sleep(.5)
    raise RuntimeError(stage)
def launch():
    os.startfile(str(link))
def find():
    return u.FindWindowW(None,"Record Book")
def process(hwnd):
    pid=w.DWORD()
    u.GetWindowThreadProcessId(hwnd,c.byref(pid))
    return pid.value
assert not find()
launch()
h=wait(find,"Record Book window missing")
pid=process(h)
import psutil
assert Path(psutil.Process(pid).exe()).name.lower()=="recordbook.exe"
wait(lambda:any(p.name().lower()=="msedgewebview2.exe" for p in psutil.Process(pid).children(recursive=True)),"WebView2 missing")
time.sleep(5)
def restored():
    return find()==h and process(h)==pid and u.IsWindowVisible(h) and not u.IsIconic(h)
assert restored()
print("PASS shortcut launched Record Book with WebView2",flush=True)
u.ShowWindow(h,6)
wait(lambda:u.IsIconic(h),"minimize failed")
launch()
wait(restored,"minimized window was not restored")
print("PASS minimized window restored",flush=True)
u.SendMessageW(h,0x10,0,0)
wait(lambda:not u.IsWindowVisible(h),"close did not hide window")
assert u.IsWindow(h)
launch()
wait(restored,"tray window was not restored")
launch()
launch()
time.sleep(4)
assert restored()
assert len([p for p in psutil.process_iter(['name']) if (p.info['name'] or '').lower()=='recordbook.exe'])==1
print("PASS tray restoration and repeated launches retained the same window and PID",flush=True)
