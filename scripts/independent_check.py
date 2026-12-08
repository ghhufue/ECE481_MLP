from pathlib import Path
import csv,json,hashlib
r=Path(__file__).resolve().parents[1]
def read(n):return [[int(v) for v in a] for a in csv.reader((r/'Ref/Starter'/n).open())]
x=read('X.csv'); wh=read('w_hid.csv');wo=[a[0] for a in read('w_out.csv')];lut=read('sigmoid.csv')[0];labels=[a[0] for a in read('labels.csv')]
prior=list(csv.DictReader((r/'results/formal/predictions.csv').open()));out=[];cm=[[0,0],[0,0]]
for k,features in enumerate(x):
 hidden=[];sums=[];indices=[]
 for column in range(2):
  total=256*wh[0][column]
  for row in range(1,8):total+=features[row-1]*wh[row][column]
  idx=min(255,total>>8);sums.append(total);indices.append(idx);hidden.append(lut[idx])
 score=(wo[0]*256+hidden[0]*wo[1]+hidden[1]*wo[2])>>8
 prediction=int(score>=128);cm[labels[k]][prediction]+=1
 assert score==int(prior[k]['score']) and prediction==int(prior[k]['prediction'])
 out.append(dict(sample=k,accumulators=sums,indices=indices,hidden=hidden,score=score,prediction=prediction,label=labels[k]))
result=dict(method='Independent direct CSV row/column loops; no shared reference imports. Bias input256; hidden sum>>8; supplied LUT; output sum>>8; >=128; unchanged row order.',correct=cm[0][0]+cm[1][1],total=64,confusion_true_rows_pred_columns=cm,reference_mismatches=0,first=out[0],source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (r/'Ref/Starter').glob('*.csv') if p.name!='X_old.csv'})
(r/'results/board/independent_check.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
