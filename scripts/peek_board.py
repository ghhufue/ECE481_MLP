from pathlib import Path
import csv,json,statistics
r=Path(__file__).resolve().parents[1]
for d in (r/'results/board').glob('B[01]_*'):
 if not d.is_dir():continue
 for p in d.glob('batch*.csv'):
  rows=list(csv.DictReader(p.open()));b={}
  for a in rows:
   if a.get('weights')=='0' and a.get('arm_seconds'):b[(a['mode'],a['batch'])]=a
  print(d.name,p.name,len(rows),'mismatch',sum(a.get('match')=='False' for a in rows))
  for mode in ('0','1'):
   v=[float(a['arm_seconds'])*1e6 for a in b.values() if a['mode']==mode]
   if v:print(mode,len(v),'median us',statistics.median(v))
