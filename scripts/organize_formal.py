from pathlib import Path
import shutil,json,hashlib
r=Path(__file__).resolve().parents[1]
for folder in ['release','results']:
 target=r/'archive'/(folder+'_20261124');target.mkdir(exist_ok=True)
 for p in (r/folder).iterdir():
  if p.name not in ['formal','STATUS.txt','board']:
   shutil.move(str(p),str(target/p.name))
for name in ['collect.py','run_dse.py','analyze_dse.py','migrate_formal.py']:
 p=r/'scripts'/name
 if p.exists():shutil.move(str(p),str(r/'archive'/name))
(r/'docs/ref_manifest_formal.json').write_text(json.dumps({str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (r/'Ref/Starter').glob('*') if p.is_file()},indent=2))
with (r/'docs/AI_USAGE.txt').open('a') as f:f.write('\n2026-11-25: Instructor confirmations relayed by user; Codex updates official unsigned model, HLS/SOFT/host, validation, offline DSE, reproducible release and board automation. No report/PPT generated; no board measurements.\n')
