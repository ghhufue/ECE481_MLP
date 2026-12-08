"""Finalize instructor Fixed model only after new C/RTL and board tests pass."""
from pathlib import Path
import subprocess,sys,json,csv,hashlib,zipfile,datetime
R=Path(__file__).resolve().parents[1]
def run(*args):subprocess.run(list(args),cwd=R,check=True)
for v in ['B0','B1','B2','Q12','Q8']:
    assert (R/'results/formal'/v/'model_revalidation.PASS').exists()
for v in ['B0','B1']:
    ds=sorted((R/'results/board').glob(v+'_20261127_*'));assert ds
    for n in [1,7,64]:
        rows=list(csv.DictReader((ds[-1]/f'batch{n}.csv').open()))
        assert len(rows)==6400 and all(a['match']=='True' and a['dataset']=='INSTRUCTOR_FIXED_20261127' for a in rows)
run(sys.executable,'scripts/analyze_formal.py')
run(sys.executable,'scripts/analyze_board.py')
run(sys.executable,'scripts/freeze_board.py')
run('powershell','-ExecutionPolicy','Bypass','-File','demo/run_demo.ps1','-Port','COM10')
bundle=R/'release/final/B1'
demo=sorted(p for p in (R/'results/demo').glob('20261127_*') if (p/'demo.csv').exists())[-1]
p=bundle/'VALIDATED.json';val=json.loads(p.read_text());val.update(model='INSTRUCTOR_FIXED_20261127',software_reset_demo_passed=True,demo_log=str(demo.relative_to(R)),cold_power_cycle_verified=False,cold_power_cycle_disposition='Not repeated for new model; identical bit/XSA/ELF/PS init passed physical cold replay on 2026-11-25. Historical proof retained separately.')
p.write_text(json.dumps(val,indent=2))
with zipfile.ZipFile(R/'archive/pre_fixed_20261127.zip') as z:
    proof=json.loads(z.read('results/final/cold_power_cycle.json'))
proof['scope']='Historical 2026-11-25 model; executable hashes unchanged. Not a new-model cold replay.'
(R/'results/final/cold_power_cycle.json').write_text(json.dumps(proof,indent=2))
for n,h in proof['artifact_sha256'].items():assert hashlib.sha256((bundle/n).read_bytes()).hexdigest()==h
sys.path.insert(0,str(R/'host'))
from serial_client import Client
import serial
data=json.loads((R/'tests/formal.json').read_text())
with serial.Serial('COM10',115200,timeout=8,write_timeout=8) as port,(R/'results/final/restore_official.uart.log').open('w') as log:
    port.reset_input_buffer();c=Client(port,log);c.send('PING');pong=c.read();c.load(data['cases'][0]['weights'])
    s,_,_=c.run(0,9201,data['inputs']);h,_,_=c.run(1,9202,data['inputs'])
    assert s==h and [a[0] for a in h]==data['cases'][0]['outputs']
(R/'results/final/last_board_state.json').write_text(json.dumps(dict(pong=pong,variant='B1',model=data['provenance'],weights='OFFICIAL',samples=64,mismatches=0,accuracy='64/64',physical_power_cycle='Historical executable proof only'),indent=2))
(bundle/'manifest.json').write_text(json.dumps({str(p.relative_to(bundle)):hashlib.sha256(p.read_bytes()).hexdigest() for p in bundle.rglob('*') if p.is_file() and p.name!='manifest.json' and '__pycache__' not in str(p)},indent=2))
run(sys.executable,'scripts/update_board_docs.py')
for relative in ['README.md','handoff/START_HERE.md']:
    p=R/relative;s=p.read_text(encoding='utf8').replace('27/64（42.1875%）','64/64（100%）').replace('27/64 (42.1875%)','64/64 (100%)')
    if relative=='handoff/START_HERE.md':s='> 2026-11-27 更新：Fixed starter 权重/标签已替换；下文原机11月25日性能数字为历史参考，最新数据见 results/final/board_performance.csv。此次同一硬件重新通过新模型板测；断电证据仅对应11月25日相同可执行产物。\n\n'+s
    p.write_text(s,encoding='utf8')
rows=list(csv.DictReader((R/'results/final/combined_dse.csv').open()))
note='2026-11-27 FIXED MODEL: input and sigmoid LUT unchanged; instructor weights/labels replaced. Arithmetic/threshold unchanged. B0/B1/B2=64/64 exact. Q12=64/64, RMSE12.3028198, max error16, all64 scores changed; Q8=32/64, RMSE86.8604304, max error121, all predictions0. Pareto objectives/flags unchanged within tested finite set. HLS estimates and B0/B1 routed reports reused: no hardware modification. New-model C/RTL logs: revalidate_20261127.log. Actual new B0/B1 performance in results/final/board_performance.csv; do not reuse old-model timings as new measurements.\n'
(R/'results/formal/DSE_NOTES.txt').write_text(note)
(R/'results/final/INTERPRETATION.txt').write_text(note+'\n'+(R/'results/final/TECHNICAL_SUMMARY.txt').read_text(encoding='utf8'))
(R/'results/final/ACCEPTANCE_AUDIT.md').write_text('# 2026-11-27 Fixed 模型复验\n\n'+note+'\n\n- 新模型五组C/RTL仿真通过；B0/B1共38,400次板测比较零失配，最终冻结Demo 640次通过。\n- bit/XSA/ELF/PS init哈希与11月25日实测版本完全一致；只更新模型配置、向量、预期结果和报告。\n- 硬件资源/时序报告继续有效；新模型未重复物理断电，相同可执行产物的历史断电证据保留并明确标注。\n- 保留7–2–1、动态权重、AXI-Lite、批处理、SOFT/HARD对比、定点DSE/Pareto与全部源代码及复现脚本。推荐B1硬件，SOFT为本网络更快路径。\n- 旧完整证据：archive/pre_fixed_20261127.zip。当前记录：board_validation.json、board_performance.csv、combined_dse.csv、cold_power_cycle.json。\n- 引用与AI披露沿用docs；Milestone已更新。最终报告、PPT、视频和个人互评仍待完成。\n',encoding='utf8')
with zipfile.ZipFile(R/'release/formal/project_sources.zip','w',zipfile.ZIP_DEFLATED) as z:
    for folder in ['common','config','reference','hls','vitis','vivado','host','demo','scripts','tests','docs','Ref','handoff']:
        for p in (R/folder).rglob('*'):
            if p.is_file() and '__pycache__' not in str(p) and p.name!='FILES_SHA256.json':z.write(p,p.relative_to(R))
    z.write(R/'README.md','README.md')
print('New model finalization PASS; executable hashes unchanged.')
