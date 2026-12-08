"""Formal U0.8 serial runner. Raw instructor integers are sent unchanged."""
import argparse,csv,json,time,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'reference'))
from generate import CFG,infer
class Client:
 def __init__(self,port,log=None): self.port=port;self.log=log
 def send(self,s):
  if self.log: self.log.write(f'{time.time():.6f} TX {s}\n');self.log.flush()
  self.port.write((s+'\n').encode('ascii'))
 def read(self):
  s=self.port.readline().decode('ascii').strip()
  if self.log: self.log.write(f'{time.time():.6f} RX {s}\n');self.log.flush()
  if not s: raise TimeoutError('UART response timed out')
  if s.startswith('ERR'): raise RuntimeError(s)
  return s
 def expect(self,s):
  got=self.read()
  if got!=s: raise RuntimeError(f'Expected {s}, received {got}')
 def load(self,w): self.send('W '+' '.join(map(str,w)));self.expect('OK W')
 def run(self,mode,batch,x):
  t=time.perf_counter()
  self.send(f'R {mode} {batch} {len(x)} {CFG["threshold"]} {int(CFG["equal_positive"])}');self.expect('OK DATA')
  for row in x: self.send(' '.join(map(str,row)))
  rows=[]
  for i in range(len(x)):
   p=self.read().split()
   if len(p)!=5 or p[:3]!=['Y',str(batch),str(i)]: raise RuntimeError(f'Bad sequence {p}')
   rows.append((int(p[3]),int(p[4])))
  p=self.read().split()
  if len(p)!=3 or p[:2]!=['T',str(batch)]: raise RuntimeError(f'Bad timer {p}')
  return rows,int(p[2]),time.perf_counter()-t

if __name__=='__main__':
 ap=argparse.ArgumentParser()
 ap.add_argument('--port',required=True);ap.add_argument('--out',default=str(ROOT/'results/board.csv'))
 ap.add_argument('--dataset',default=str(ROOT/'tests/formal.json'));ap.add_argument('--batch-size',type=int,default=64)
 ap.add_argument('--repeat',type=int,default=3);args=ap.parse_args()
 if not 1<=args.batch_size<=64 or args.repeat<1: ap.error('batch-size 1..64, repeat >=1')
 import serial
 data=json.loads(Path(args.dataset).read_text())
 if data['provenance']!=CFG['provenance']: raise ValueError('Dataset/profile provenance mismatch')
 with serial.Serial(args.port,115200,timeout=8,write_timeout=8) as ser,open(args.out,'w',newline='') as f,open(args.out+'.uart.log','w') as log:
  ser.reset_input_buffer();c=Client(ser,log);c.send('PING');p=c.read().split()
  if p[:4]!=['PONG','MLP2',str(CFG['bits']),str(CFG['frac'])]: raise RuntimeError(f'Configuration mismatch {p}')
  hz=int(p[4]);wr=csv.writer(f);wr.writerow(['dataset','weights','mode','repeat','batch','sample','score','label','expected','match','arm_ticks','arm_seconds','pc_seconds'])
  batch=0;fails=0
  for k,case in enumerate(data['cases']):
   c.load(case['weights'])
   for mode in (0,1):
    # Untimed-in-report warmup. Firmware still returns its timer for diagnostics.
    batch+=1;c.run(mode,batch,data['inputs'][:min(args.batch_size,len(data['inputs']))])
    for repeat in range(args.repeat):
     for start in range(0,len(data['inputs']),args.batch_size):
      xs=data['inputs'][start:start+args.batch_size];batch+=1
      rows,ticks,elapsed=c.run(mode,batch,xs)
      for i,(score,label) in enumerate(rows):
       expected=infer(xs[i],case['weights'])[0]
       expected_label=int(expected>=CFG['threshold'] if CFG['equal_positive'] else expected>CFG['threshold'])
       ok=score==expected and label==expected_label;fails+=not ok
       wr.writerow([data['provenance'],k,mode,repeat,batch,start+i,score,label,expected,ok,ticks,ticks/hz,elapsed])
      f.flush()
  print(f'Board mismatches: {fails}');sys.exit(bool(fails))
