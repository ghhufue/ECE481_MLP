from pathlib import Path
import csv,json,hashlib
r=Path(__file__).resolve().parents[1];out={}
for name in ['X.csv','w_hid.csv','w_out.csv','sigmoid.csv','labels.csv']:
 p=r/'Ref/Starter'/name;rows=[[int(v) for v in row] for row in csv.reader(p.open())];v=sum(rows,[])
 out[name]=dict(rows=len(rows),cols=len(rows[0]),min=min(v),max=max(v),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
assert (out['X.csv']['rows'],out['X.csv']['cols'])==(64,7)
assert out['X.csv']['min']>=0 and out['X.csv']['max']<=255
(r/'results/formal/starter_audit.json').write_text(json.dumps(out,indent=2))
print('Official files audited; X_old.csv excluded')
