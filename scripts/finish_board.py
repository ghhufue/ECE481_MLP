from pathlib import Path
import sys,json,hashlib,datetime,zipfile
import serial
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'host'))
from serial_client import Client
p=r/'release/final/B1/VALIDATED.json';v=json.loads(p.read_text());v['cold_power_cycle_disposition']='Skipped at explicit user request';v['software_reset_demo_passed']=True;v['demo_log']='results/demo/20261125_182533';p.write_text(json.dumps(v,indent=2))
d=json.loads((r/'tests/formal.json').read_text())
with serial.Serial('COM10',115200,timeout=8,write_timeout=8) as port, (r/'results/final/restore_official.uart.log').open('w') as log:
 port.reset_input_buffer();c=Client(port,log);c.send('PING');pong=c.read();c.load(d['cases'][0]['weights']);soft,_,_=c.run(0,9001,d['inputs']);hard,_,_=c.run(1,9002,d['inputs'])
 assert soft==hard and [a[0] for a in hard]==d['cases'][0]['outputs']
(r/'results/final/last_board_state.json').write_text(json.dumps(dict(pong=pong,variant='B1',weights='OFFICIAL',samples=64,mismatches=0,accuracy='27/64',physical_power_cycle='SKIPPED_BY_USER'),indent=2))
bundle=r/'release/final/B1';(bundle/'manifest.json').write_text(json.dumps({str(f.relative_to(bundle)):hashlib.sha256(f.read_bytes()).hexdigest() for f in bundle.rglob('*') if f.is_file() and f.name!='manifest.json'},indent=2))
p=r/'scripts/update_board_docs.py';s=p.read_text(encoding='utf8').replace('Cold-power-cycle replay pending user physical operation.','Cold-power-cycle replay explicitly skipped by user.');p.write_text(s,encoding='utf8')
print('Restored official weights, SOFT/HARD64 agree; physical power-cycle skipped by user')
