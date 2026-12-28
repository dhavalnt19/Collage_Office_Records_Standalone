"""Run privately with the matching Ed25519 PEM key. Never package that key."""
import argparse,hashlib,json
from pathlib import Path
from cryptography.hazmat.primitives.serialization import load_pem_private_key
p=argparse.ArgumentParser()
p.add_argument("tag")
p.add_argument("key",type=Path)
args=p.parse_args()
binary=Path("RecordBook-Setup.exe")
data=json.dumps({"repository":"dhavalnt19/Collage_Office_Records_Standalone","tag":args.tag,"asset":binary.name,"sha256":hashlib.sha256(binary.read_bytes()).hexdigest()}).encode()
key=load_pem_private_key(args.key.read_bytes(),password=None)
Path("record-book.json").write_bytes(data)
Path("record-book.sig").write_bytes(key.sign(data))
