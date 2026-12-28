"""Standalone only. Fetch public metadata, never transmit installation or record data."""
import base64, hashlib, json, logging, os, re, tempfile, threading, time
from pathlib import Path
from urllib.request import Request, urlopen
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from .views import admin, audit

CURRENT = (6,3,1)
REPO = "dhavalnt19/Collage_Office_Records_Standalone"
API = "https://api.github.com/repos/"+REPO+"/releases?per_page=100"
BASE = "https://github.com/"+REPO+"/releases/download/"
KEY = Path(__file__).with_name("release-public.key")
LOCK = threading.RLock()
PENDING = threading.Event()
staged = None
DEFAULT = dict(auto=True, previews=False, checked=0, attempted=0, state="Unchecked", tag="")
MAX = 180*1024*1024

def read():
    try:
        return {**DEFAULT, **json.loads((settings.DATA_DIR/"updates.json").read_text())}
    except (OSError, ValueError, TypeError):
        return DEFAULT.copy()

def save(data):
    tmp=settings.DATA_DIR/"updates.tmp"
    tmp.write_text(json.dumps(data))
    tmp.replace(settings.DATA_DIR/"updates.json")

def fetch(url, limit):
    with urlopen(Request(url,headers={"User-Agent":"RecordBook-Windows"}),timeout=12) as response:
        if not response.url.startswith("https://"):
            raise ValueError("Unsafe transport")
        data=response.read(limit+1)
        if len(data)>limit:
            raise ValueError("Oversized file")
        return data

def version(tag):
    m=re.fullmatch(r"v(\d{1,5})\.(\d{1,5})\.(\d{1,5})-standalone(-preview)?",tag)
    if not m:
        return ()
    return tuple(map(int,m.groups()[:3]))+(int(not m[4]),)

def candidate(releases, previews):
    tags=[r["tag_name"] for r in releases if not r["draft"] and
          (previews or not (r["prerelease"] or r["tag_name"].endswith("-preview")))
          and version(r["tag_name"])>CURRENT+(0,)]
    return max(tags,key=version,default="")

def check(data):
    data.update(attempted=time.time(),tag="")
    try:
        tag=candidate(json.loads(fetch(API,4000000)),data["previews"])
        data.update(tag=tag,checked=time.time(),state="Update available" if tag else "Up to date")
    except Exception:
        data.update(state="Could not check for updates. You can continue offline.")
    save(data)

def periodic(stop):
    while not stop.wait(60):
        try:
            with LOCK:
                data=read()
                if data["auto"] and time.time()-data["attempted"]>=86400:
                    check(data)
        except Exception:
            logging.exception("Update check failed")

def stage(tag):
    if version(tag)<=CURRENT+(0,):
        raise ValueError("Not an upgrade")
    base=BASE+tag+"/"
    metadata=fetch(base+"record-book.json",4096)
    signature=fetch(base+"record-book.sig",64)
    Ed25519PublicKey.from_public_bytes(base64.b64decode(KEY.read_bytes().strip(),validate=True)).verify(signature,metadata)
    spec=json.loads(metadata)
    if spec["tag"]!=tag or spec["repository"]!=REPO or spec["asset"]!="RecordBook-Setup.exe":
        raise ValueError("Unexpected release")
    binary=fetch(base+spec["asset"],MAX)
    if not binary.startswith(b"MZ") or hashlib.sha256(binary).hexdigest()!=spec["sha256"]:
        raise ValueError("Installer verification failed")
    with tempfile.NamedTemporaryFile(dir=settings.DATA_DIR,prefix="installer-",suffix=".exe",delete=False) as stream:
        stream.write(binary)
    return Path(stream.name),spec["sha256"]

@login_required
@require_http_methods(["GET","POST"])
def manager(request):
    global staged
    admin(request)
    with LOCK:
        data=read()
        if request.method=="POST":
            op=request.POST.get("op")
            if op=="prefs":
                data.update(auto="auto" in request.POST,previews="previews" in request.POST,tag="",state="Unchecked",attempted=0)
                save(data)
                messages.success(request,"Update preferences saved.")
            elif op=="check":
                check(data)
            elif op=="install" and data["tag"] and KEY.exists() and os.name=="nt" and not PENDING.is_set():
                try:
                    check(data)
                    if not data["tag"] or data["tag"]!=request.session.pop("reviewed_update",None):
                        raise ValueError("Release changed")
                    staged=stage(data["tag"])
                    audit(request,"Verified update requested")
                    PENDING.set()
                    return render(request,"updates.html",{"pending":True})
                except Exception:
                    logging.exception("Update refused")
                    messages.error(request,"Could not verify this update. Nothing installed. Check the connection and release signature.")
            return redirect(request.path)
        request.session["reviewed_update"]=data["tag"]
        from datetime import datetime,timezone
        return render(request,"updates.html",dict(info=data,ready=KEY.exists() and os.name=="nt",
            checked=datetime.fromtimestamp(data["checked"],timezone.utc) if data["checked"] else None))
