from pathlib import Path
import csv,json,hashlib,sys,datetime
import serial
r=Path(__file__).resolve().parents[1];bundle=r/'release/final/B1';demo=r/'results/demo/20261125_193526'
rows=list(csv.DictReader((demo/'demo.csv').open()));assert len(rows)==640 and all(a['match']=='True' for a in rows)
assert 'DEMO PASS:' in (r/'results/board/cold_power_cycle_session.log').read_text(encoding='utf8')
p=bundle/'VALIDATED.json';v=json.loads(p.read_text());v.update(cold_power_cycle_verified=True,cold_power_cycle_disposition='User confirmed physical power off about5seconds, then power on; frozen B1 JTAG reload and inference passed',cold_power_cycle_demo_log=str(demo.relative_to(r)),demo_log=str(demo.relative_to(r)))
p.write_text(json.dumps(v,indent=2))
proof=dict(confirmed_by='User message: powered off about5seconds and powered on',verified_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),variant='B1',uart='COM10',demo_log=str(demo.relative_to(r)),comparisons=640,mismatches=0,official_accuracy='27/64',artifact_sha256={name:hashlib.sha256((bundle/name).read_bytes()).hexdigest() for name in ['mlp.bit','mlp.xsa','mlp.elf','ps7_init.tcl']})
(r/'results/final/cold_power_cycle.json').write_text(json.dumps(proof,indent=2))
sys.path.insert(0,str(r/'host'));from serial_client import Client
inputs=json.loads((r/'tests/formal.json').read_text())
with serial.Serial('COM10',115200,timeout=8,write_timeout=8) as port,(r/'results/final/restore_after_cold.uart.log').open('w') as log:
 port.reset_input_buffer();c=Client(port,log);c.send('PING');pong=c.read();c.load(inputs['cases'][0]['weights']);y,_,_=c.run(1,9100,inputs['inputs'])
 assert [a[0] for a in y]==inputs['cases'][0]['outputs']
(r/'results/final/last_board_state.json').write_text(json.dumps(dict(pong=pong,variant='B1',weights='OFFICIAL',samples=64,mismatches=0,accuracy='27/64',physical_power_cycle='PASS'),indent=2))
(bundle/'manifest.json').write_text(json.dumps({str(f.relative_to(bundle)):hashlib.sha256(f.read_bytes()).hexdigest() for f in bundle.rglob('*') if f.is_file() and f.name!='manifest.json'},indent=2))
print('Cold power-cycle verification recorded; official weights restored')
