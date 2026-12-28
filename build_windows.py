"""Rebuild the offline Windows installer using the exact verified input assets.
Requires a build-time Python 3.13/3.12, Pillow and NSIS. No build tools are required on the end-user PC.
Acquire Python 3.13.17 embeddable amd64 and the wheel files in BUILD_INPUT_SHA256.txt;
pass their paths explicitly. See BUILD.md.
"""
import argparse, hashlib, shutil, subprocess
from pathlib import Path
from zipfile import ZipFile
from PIL import Image, ImageDraw

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

here=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument("--python-embed",type=Path,required=True)
p.add_argument("--wheels",type=Path,required=True)
p.add_argument("--makensis",default="makensis")
a=p.parse_args()
manifest={}
for line in (here/"BUILD_INPUT_SHA256.txt").read_text().splitlines():
    checksum,name=line.split(maxsplit=1)
    manifest[name]=checksum
files={"python-3.13.17-embed-amd64.zip":a.python_embed}
files.update({f.name:f for f in a.wheels.glob("*.whl")})
assert files.keys()==manifest.keys(),"Missing or unexpected build input"
for name, path in files.items():
    assert digest(path)==manifest[name], f"Build input checksum mismatch: {name}"
payload=here/"payload"
if payload.exists():
    shutil.rmtree(payload)
runtime=payload/"runtime"
site=runtime/"Lib/site-packages"
site.mkdir(parents=True)
with ZipFile(a.python_embed) as z:
    z.extractall(runtime)
(runtime/"python313._pth").write_text("python313.zip\n.\nLib\\site-packages\n..\\web\nimport site\n")
for name, wheel in files.items():
    if not name.endswith(".whl"): continue
    with ZipFile(wheel) as z:
        assert z.testzip() is None
        for item in z.infolist():
            if any(part.endswith(".data") for part in Path(item.filename).parts): continue
            z.extract(item,site)
shutil.copytree(here/"web",payload/"web",ignore=shutil.ignore_patterns("__pycache__","*.pyc","*.sqlite3","test_*.py","tests.py","*_standalone_test.py","integration_standalone.py","requirements.txt","Dockerfile",".dockerignore"))
for name in ["STANDALONE.md","Recovery.cmd","requirements-standalone.txt"]:
    shutil.copy2(here/name,payload/name)
(payload/"Samples").mkdir()
for name in ["Sample.csv","Standard.csv","History.csv"]:
    shutil.copy2(here/name,payload/"Samples"/name)
im=Image.new("RGBA",(128,128),"#102f4d")
d=ImageDraw.Draw(im)
d.rounded_rectangle((24,18,104,110),radius=12,fill="#f0f6fa")
for y in (43,63,83): d.rectangle((40,y,88 if y!=83 else 68,y+8),fill="#126860")
im.save(payload/"office.ico",sizes=[(16,16),(32,32),(48,48),(64,64),(128,128)])
for name in ("RecordBook.exe","WebView2Loader.dll","Microsoft.Web.WebView2.Core.dll","Microsoft.Web.WebView2.WinForms.dll","WebView2-LICENSE.txt"):
    shutil.copy2(here/"desktop"/"bin"/name, payload/name)
subprocess.run([a.makensis,"-V3" if __import__("os").name!="nt" else "/V3","Standalone.nsi"],cwd=here,check=True)
print("Build complete")
