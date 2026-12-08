from pathlib import Path
import sys,json,hashlib
r=Path(sys.argv[1]);m=json.loads((r/'manifest.json').read_text())
for p,h in m.items():assert hashlib.sha256((r/p).read_bytes()).hexdigest()==h,p
print('Bundle verified',r)
