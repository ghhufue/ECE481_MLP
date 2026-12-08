from pathlib import Path
import csv,json,xml.etree.ElementTree as ET,math,re
R=Path(__file__).resolve().parents[1];O=R/'results/formal'
base=list(csv.DictReader((O/'predictions.csv').open()));rows=[]
for name in ['B0','B1','B2','Q12','Q8']:
 d=O/name;p=d/'syn_report/mlp_csynth.xml'
 if not p.exists():continue
 x=ET.parse(p).getroot();pred=list(csv.DictReader((d/'reference/predictions.csv').open()))
 errors=[int(a['score'])-int(b['score']) for a,b in zip(pred,base)];correct=sum(int(a['correct']) for a in pred)
 row=dict(variant=name,correct=correct,total=64,accuracy=correct/64,classification_errors=64-correct,score_mismatches_vs_B0=sum(e!=0 for e in errors),label_changes_vs_B0=sum(a['prediction']!=b['prediction'] for a,b in zip(pred,base)),MAE_raw=sum(map(abs,errors))/64,RMSE_raw=math.sqrt(sum(e*e for e in errors)/64),max_error_raw=max(map(abs,errors)),hls_cycles=int(x.findtext('.//Worst-caseLatency')),hls_period_ns=float(x.findtext('.//EstimatedClockPeriod')),cosim='PASS' if (d/'hls.PASS').exists() else 'NOT_VERIFIED')
 for k in ['LUT','FF','DSP','BRAM_18K']:row[k]=int(x.findtext('.//AreaEstimates/Resources/'+k))
 if (d/'timing_summary.rpt').exists():
  txt=(d/'timing_summary.rpt').read_text();match=re.search(r'WNS\(ns\).*?\n.*?\n\s*([\d.-]+)\s+([\d.-]+)\s+\d+\s+\d+\s+([\d.-]+)',txt,re.S)
  row.update(implemented_WNS_ns=float(match[1]),implemented_WHS_ns=float(match[3]))
  util=(d/'utilization.rpt').read_text()
  for label,key in [('Slice LUTs','routed_LUT'),('Slice Registers','routed_FF'),('DSPs','routed_DSP'),('Block RAM Tile','routed_BRAM_tiles')]:
   m=re.search(r'\| '+label+r'\s*\|\s*(\d+(?:\.\d+)?)',util);row[key]=float(m[1])
 rows.append(row)
obj=['LUT','FF','DSP','BRAM_18K','hls_cycles','RMSE_raw','classification_errors']
for a in rows:a['non_dominated']=not any(b is not a and all(b[k]<=a[k] for k in obj) and any(b[k]<a[k] for k in obj) for b in rows)
keys=list(dict.fromkeys(k for row in rows for k in row))
with (O/'dse_summary.csv').open('w',newline='') as f:w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows)
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
fig,ax=plt.subplots(1,3,figsize=(13,4))
for a in rows:
 for chart,key in zip(ax,['hls_cycles','RMSE_raw','accuracy']):
  chart.scatter(a['LUT'],a[key]);chart.annotate(a['variant'],(a['LUT'],a[key]),xytext={'B0':(4,-15),'B1':(12,25),'B2':(-25,10),'Q12':(28,5),'Q8':(0,-20)}[a['variant']],textcoords='offset points');chart.set_xlabel('HLS estimated LUT');chart.set_ylabel(key)
fig.suptitle('Official 64 samples, fixed threshold 128; HLS estimates, no board timing');fig.tight_layout();fig.savefig(O/'dse.png',dpi=160)
(O/'dse_summary.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))

