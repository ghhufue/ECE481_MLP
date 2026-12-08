from pathlib import Path
import csv,json,argparse,statistics
ap=argparse.ArgumentParser();ap.add_argument('csv');a=ap.parse_args();p=Path(a.csv);rows=list(csv.DictReader(p.open()))
assert rows and all(x['match']=='True' for x in rows),'Inference mismatch; inspect raw log'
batches={}
for row in rows:
 key=(row['weights'],row['mode'],row['batch'])
 if key not in batches:batches[key]={'row':row,'n':0}
 batches[key]['n']+=1
result={'board_measured':True,'sample_comparisons':len(rows),'mismatches':0,'by_batch_length':{}}
for n in sorted(set(v['n'] for v in batches.values())):
 group={}
 for mode in ['0','1']:
  selected=[v['row'] for v in batches.values() if v['n']==n and v['row']['mode']==mode and v['row']['weights']=='0']
  v=[float(r['arm_seconds']) for r in selected]
  if v:group[mode]={'batches':len(v),'arm_median_seconds':statistics.median(v),'arm_min_seconds':min(v),'arm_max_seconds':max(v),'pc_median_seconds':statistics.median(float(r['pc_seconds']) for r in selected)}
 if '0' in group and '1' in group:group['soft_over_hard_median_speedup']=group['0']['arm_median_seconds']/group['1']['arm_median_seconds']
 result['by_batch_length'][n]=group
p.with_suffix('.summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
