"""Create the complete technical handoff, retaining frozen bundles unchanged."""
from pathlib import Path
import hashlib, json, zipfile
R=Path(__file__).resolve().parents[1]
dest=R.parent/'ECE481_MLP_Team_Handoff_20261127.zip'
folders=['common','config','reference','hls','vitis','vivado','host','demo','scripts','tests','docs','Ref','results','release','handoff']
files=[R/'README.md',R/'START_HERE.txt']
for folder in folders:
    files += [p for p in (R/folder).rglob('*') if p.is_file()
              and (p.is_relative_to(R/'release/final/B1') or ('__pycache__' not in p.parts and p.suffix not in ['.pyc','.pyo']))
              and not (p.parent==R/'handoff' and p.name=='FILES_SHA256.json')
              and not p.is_relative_to(R/'results/peer')]
files=sorted(set(files))
manifest={p.relative_to(R).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
mf=R/'handoff/FILES_SHA256.json'
mf.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in files+[mf]:z.write(p,'ECE481_MLP/'+p.relative_to(R).as_posix())
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    assert len(z.namelist())==len(files)+1
digest=hashlib.sha256(dest.read_bytes()).hexdigest()
dest.with_suffix('.zip.sha256.txt').write_text(digest+'  '+dest.name+'\n')
print(json.dumps(dict(zip=str(dest),files=len(files)+1,bytes=dest.stat().st_size,sha256=digest),indent=2))
