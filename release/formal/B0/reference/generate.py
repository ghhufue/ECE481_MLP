from pathlib import Path
import json,csv,hashlib
ROOT=Path(__file__).resolve().parents[1]
CFG=json.loads((ROOT/'config/formal.json').read_text())
S=1<<CFG['frac'];SHIFT=8-CFG['frac']
def read(name):return [[int(v) for v in row] for row in csv.reader((ROOT/'Ref/Starter'/name).open())]
LUT=sum(read('sigmoid.csv'),[])
def preprocess(row):
 assert len(row)==7 and all(isinstance(v,int) and 0<=v<=255 for v in row)
 return row[:]
def infer(x,w):
 xx=[v>>SHIFT for v in x];ww=[v>>SHIFT for v in w]
 acc=[ww[j]*S+sum(xx[i]*ww[2+2*i+j] for i in range(7)) for j in range(2)]
 idx=[min(255,(a//S)<<SHIFT) for a in acc]
 h=[LUT[i]>>SHIFT for i in idx]
 y=((ww[16]*S+ww[17]*h[0]+ww[18]*h[1])//S)<<SHIFT
 return y,acc,idx,h
if __name__=='__main__':
 x=read('X.csv');assert len(x)==64;[preprocess(row) for row in x]
 w=sum(read('w_hid.csv'),[])+sum(read('w_out.csv'),[]);assert len(w)==19
 labels=sum(read('labels.csv'),[]);assert len(labels)==64
 # First case is official model; remaining cases validate writable weights, saturation and threshold equality.
 weights=[w,[0]*16+[128,0,0],[255]*19,[0]*19,list(reversed(w))]
 cases=[dict(kind='OFFICIAL' if k==0 else 'DIAGNOSTIC_WEIGHT_RELOAD',weights=ww,outputs=[infer(row,ww)[0] for row in x]) for k,ww in enumerate(weights)]
 (ROOT/'tests/formal.json').write_text(json.dumps(dict(provenance=CFG['provenance'],inputs=x,labels=labels,cases=cases),indent=2))
 def arr(a):return '{'+','.join(arr(v) if isinstance(v,list) else str(v) for v in a)+'}'
 (ROOT/'tests/vectors.h').write_text('#pragma once\nstatic const int tv_x[448]='+arr(sum(x,[]))+';\nstatic const int tv_w[5][19]='+arr(weights)+';\nstatic const int tv_y[5][64]='+arr([c['outputs'] for c in cases])+';\n')
 (ROOT/'common/numeric_config.h').write_text('#pragma once\n#define MLP_BITS %d\n#define MLP_FRAC %d\n#define MLP_SCALE %d\n#define MLP_SHIFT %d\n#define MLP_MIN 0\n#define MLP_MAX 255\nstatic const int mlp_lut[256]=%s;\n'%(CFG['bits'],CFG['frac'],S,SHIFT,arr(LUT)))
 out=ROOT/'results/formal';out.mkdir(parents=True,exist_ok=True)
 with (out/'predictions.csv').open('w',newline='') as f:
  wr=csv.writer(f);wr.writerow(['sample','acc0','acc1','index0','index1','hidden0','hidden1','score','prediction','label','correct'])
  for i,row in enumerate(x):
   y,a,idx,h=infer(row,w);wr.writerow([i,*a,*idx,*h,y,int(y>=128),labels[i],int((y>=128)==labels[i])])
 correct=sum((infer(row,w)[0]>=128)==label for row,label in zip(x,labels))
 (out/'reference_summary.json').write_text(json.dumps(dict(correct=correct,total=64,accuracy=correct/64,config=CFG),indent=2))
 print('FORMAL accuracy',correct,'/64',correct/64)
