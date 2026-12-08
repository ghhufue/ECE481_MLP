from pathlib import Path
import json,shutil,hashlib,csv,datetime,zipfile
R=Path(__file__).resolve().parents[1];O=R/'results/final';v=json.loads((O/'board_validation.json').read_text());assert len(v['checks'])==2
for n in ['B0','B1']:assert v['checks'][n]['sample_comparisons']==19200 and v['checks'][n]['mismatches']==0
src=R/'release/formal/B1';dest=R/'release/final/B1';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(src,dest,dirs_exist_ok=True)
shutil.copy2(src/'manifest.json',dest/'build_manifest.json')
validation=dict(frozen_at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),recommended_hardware='B1',recommended_fast_path='SOFT for this 7-2-1 batch<=64 workload',board='Arty Z7-20',jtag='xc7z020',uart='COM10',benchmarks=v,cold_power_cycle_verified=False)
(dest/'VALIDATED.json').write_text(json.dumps(validation,indent=2))
manifest={str(p.relative_to(dest)):hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.rglob('*') if p.is_file() and p.name!='manifest.json'}
(dest/'manifest.json').write_text(json.dumps(manifest,indent=2))
# Verify that frozen executable hardware/software files equal the tested build.
for name in ['mlp.bit','mlp.xsa','mlp.elf','ps7_init.tcl']:assert hashlib.sha256((dest/name).read_bytes()).digest()==hashlib.sha256((src/name).read_bytes()).digest()
print('Frozen B1 bit/XSA/ELF/PS init unchanged from tested release')
