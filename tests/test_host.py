import sys,json
from pathlib import Path
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'host'))
from serial_client import Client
class Port:
 def __init__(self,lines):self.lines=list(lines);self.sent=[]
 def write(self,b):self.sent.append(b)
 def readline(self):return (self.lines.pop(0)+'\n').encode() if self.lines else b''
p=Port(['OK W','OK DATA','Y 9 0 128 1','T 9 123']);c=Client(p);c.load([0]*19);rows,ticks,_=c.run(0,9,[[0]*7]);assert rows==[(128,1)] and ticks==123
for lines,exc in [(['ERR REQUEST'],RuntimeError),([],TimeoutError),(['OK DATA','Y 8 0 1 1'],RuntimeError)]:
 try: Client(Port(lines)).run(0,9,[[0]*7]);raise AssertionError('expected error')
 except exc:pass
print('PASS host protocol parsing, order, board error and timeout (mock transport; no board inference)')

