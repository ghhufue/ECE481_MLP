from pathlib import Path
import csv,json,statistics,math
R=Path(__file__).resolve().parents[1];O=R/'results/board';dest=R/'results/final';dest.mkdir(exist_ok=True)
rows=[];checks={};chosen={}
for variant in ['B0','B1']:
 ds=sorted(p for p in O.glob(variant+'_*') if p.is_dir() and (p/'release_manifest.json').exists())
 if not ds:continue
 d=ds[-1];chosen[variant]=str(d.relative_to(R));total=0
 for configured in [1,7,64]:
  data=list(csv.DictReader((d/f'batch{configured}.csv').open()));assert len(data)==6400
  assert all(a['match']=='True' for a in data);total+=len(data);groups={}
  for a in data:
   key=(a['weights'],a['mode'],a['batch']);groups.setdefault(key,[]).append(a)
  for n in sorted(set(len(g) for g in groups.values())):
   for mode in ['0','1']:
    g=[v for k,v in groups.items() if k[0]=='0' and k[1]==mode and len(v)==n]
    times=[float(v[0]['arm_seconds']) for v in g];pc=[float(v[0]['pc_seconds']) for v in g]
    med=statistics.median(times);pm=statistics.median(pc)
    rows.append(dict(variant=variant,configured_batch=configured,actual_batch=n,mode='SOFT' if mode=='0' else 'HARD_HLS',batches=len(g),arm_median_us=med*1e6,arm_min_us=min(times)*1e6,arm_max_us=max(times)*1e6,arm_p95_us=sorted(times)[math.ceil(.95*len(times))-1]*1e6,samples_per_second=n/med,pc_median_ms=pm*1000,pc_samples_per_second=n/pm))
 checks[variant]=dict(sample_comparisons=total,mismatches=0,official_accuracy='64/64',weight_sets=5,batch_sizes=[1,7,64],repeats=10)
for a in rows:
 b=next(b for b in rows if b['variant']==a['variant'] and b['configured_batch']==a['configured_batch'] and b['actual_batch']==a['actual_batch'] and b['mode']=='SOFT')
 a['soft_over_this_arm_speedup']=b['arm_median_us']/a['arm_median_us']
with (dest/'board_performance.csv').open('w',newline='') as f:
 if rows:w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
(dest/'board_validation.json').write_text(json.dumps(dict(runs=chosen,checks=checks,clock=dict(arm_hz=650000000,global_timer_hz=325000000,pl_hz=100000000),timing='SOFT compute vs HARD input/write/start/poll/read. Both exclude UART and weight load; PC includes complete protocol. No timer overhead subtraction. Warmups excluded.'),indent=2))
if len(checks)==2:
 import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
 fig,ax=plt.subplots(1,2,figsize=(10,4))
 for variant in ['B0','B1']:
  for mode in ['SOFT','HARD_HLS']:
   points=[a for a in rows if a['variant']==variant and a['mode']==mode and a['configured_batch']==a['actual_batch']]
   ax[0].plot([a['actual_batch'] for a in points],[a['arm_median_us'] for a in points],'o-',label=variant+' '+mode)
  p=[a for a in rows if a['variant']==variant and a['mode']=='HARD_HLS' and a['configured_batch']==a['actual_batch']]
  ax[1].plot([a['actual_batch'] for a in p],[a['soft_over_this_arm_speedup'] for a in p],'o-',label=variant)
 ax[0].set(xlabel='Batch size',ylabel='Measured ARM elapsed (us)',yscale='log');ax[0].legend()
 ax[1].set(xlabel='Batch size',ylabel='SOFT / HARD measured speedup');ax[1].axhline(1,color='gray',linestyle='--');ax[1].legend();fig.suptitle('Arty Z7-20 measured, ARM650 MHz / PL100 MHz; UART excluded');fig.tight_layout();fig.savefig(dest/'board_performance.png',dpi=160)
print(json.dumps(checks,indent=2));print([a for a in rows if a['actual_batch']==64])
if len(checks)==2:
 offline=list(csv.DictReader((R/'results/formal/dse_summary.csv').open()))
 for a in offline:
  variant=a['variant'];a['board_tested']=variant in checks
  for mode in ['SOFT','HARD_HLS']:
   found=[b for b in rows if b['variant']==variant and b['mode']==mode and b['configured_batch']==64 and b['actual_batch']==64]
   if found:
    b=found[0];a[mode+'_measured_us_batch64']=b['arm_median_us'];a[mode+'_measured_samples_per_s']=b['samples_per_second']
    if mode=='HARD_HLS':a['measured_SOFT_over_HARD_speedup']=b['soft_over_this_arm_speedup']
 keys=list(dict.fromkeys(k for a in offline for k in a))
 with (dest/'combined_dse.csv').open('w',newline='') as f:w=csv.DictWriter(f,keys);w.writeheader();w.writerows(offline)
 b0=next(a for a in rows if a['variant']=='B0' and a['mode']=='HARD_HLS' and a['actual_batch']==64)
 b1=next(a for a in rows if a['variant']=='B1' and a['mode']=='HARD_HLS' and a['actual_batch']==64)
 (dest/'optimization.json').write_text(json.dumps(dict(measured_B0_over_B1_batch64=b0['arm_median_us']/b1['arm_median_us'],measured_B1_latency_reduction_fraction=1-b1['arm_median_us']/b0['arm_median_us'],B2_board_tested=False),indent=2))
