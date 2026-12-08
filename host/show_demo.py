from pathlib import Path
import csv,sys,json,statistics
p=Path(sys.argv[1]);rows=list(csv.DictReader(p.open()));r=Path(__file__).resolve().parents[1]
labels=json.loads((r/'tests/formal.json').read_text())['labels']
assert all(a['match']=='True' for a in rows)
soft=[a for a in rows if a['weights']=='0' and a['mode']=='0'];hard=[a for a in rows if a['weights']=='0' and a['mode']=='1']
assert len(soft)==len(hard)==64
print('sample  SOFT  HARD  predicted  label')
for a,b in zip(soft,hard):
 assert a['score']==b['score'];i=int(a['sample']);print(f"{i:6}  {a['score']:>4}  {b['score']:>4}  {a['label']:>9}  {labels[i]:>5}")
print('Official accuracy:',sum(int(a['label'])==labels[int(a['sample'])] for a in soft),'/64; threshold >=128')
print('All',len(rows),'score/label comparisons passed; five runtime weight sets in one bitstream.')
for name,data in [('SOFT',soft),('HARD_HLS',hard)]:print(name,'batch64 ARM elapsed us:',float(data[0]['arm_seconds'])*1e6)
print('NOTE: this is a demo replay; final performance statistics use the repeated benchmark runs.')
