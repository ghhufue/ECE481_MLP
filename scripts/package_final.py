from pathlib import Path
import zipfile,hashlib,json
r=Path(__file__).resolve().parents[1];dest=r/'release/final/technical_snapshot.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
 for folder in ['common','config','hls','vitis','vivado','reference','host','tests','scripts','docs','demo','Ref','results/final','results/board','results/demo','results/formal','release/final/B1']:
  for p in (r/folder).rglob('*'):
   if p.is_file() and '__pycache__' not in str(p):z.write(p,p.relative_to(r))
 z.write(r/'README.md','README.md');z.write(r/'results/STATUS.txt','results/STATUS.txt')
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
(r/'release/final/snapshot_sha256.json').write_text(json.dumps({'technical_snapshot.zip':hashlib.sha256(dest.read_bytes()).hexdigest()},indent=2))
print('Snapshot integrity PASS',dest.stat().st_size,'bytes')
