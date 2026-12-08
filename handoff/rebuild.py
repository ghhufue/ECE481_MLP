"""Prepare/run the existing build in a fresh short ASCII directory.
Only machine-specific script paths change; algorithm source is copied unchanged.
"""
from pathlib import Path
import argparse, shutil, subprocess, sys, json
R=Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser()
ap.add_argument('--work',required=True,help='New, nonexistent short ASCII directory without spaces')
ap.add_argument('--xilinx-root',default='C:/Xilinx')
ap.add_argument('--variants',nargs='+',choices=['B0','B1','B2','Q12','Q8'],default=['B0','B1','B2','Q12','Q8'])
ap.add_argument('--prepare-only',action='store_true')
a=ap.parse_args();work=Path(a.work).resolve();xr=Path(a.xilinx_root).resolve()
for p in [work,xr]:
    if not str(p).isascii() or any(c.isspace() for c in str(p)):
        ap.error('Xilinx and build paths must be ASCII without spaces')
if work.exists():ap.error('Use a new work directory; existing files will not be overwritten')
for n in ['Vivado/2022.1/bin/vivado.bat','Vitis_HLS/2022.1/bin/vitis_hls.bat','Vitis/2022.1/bin/xsct.bat']:
    if not (xr/n).is_file():ap.error('Missing '+str(xr/n))
project=work/'project';mirror=work/'variants';project.mkdir(parents=True)
for folder in ['common','config','hls','vitis','vivado','reference','host','tests','demo','scripts','Ref/Starter']:
    shutil.copytree(R/folder,project/folder,ignore=shutil.ignore_patterns('__pycache__'))
(project/'results/formal').mkdir(parents=True)
(project/'release/formal').mkdir(parents=True)
def change(file,old,new):
    p=project/file;s=p.read_text()
    if old not in s:raise RuntimeError(f'Expected machine path absent: {file}: {old}')
    p.write_text(s.replace(old,new))
change('scripts/build_formal.py','D:/FPGA/ECE481/mlp_formal',mirror.as_posix())
change('scripts/build_formal.py','D:/Xilinx',xr.as_posix())
change('scripts/build_formal.py',"['python',str(d/'reference/generate.py')]","["+repr(sys.executable)+",str(d/'reference/generate.py')]")
change('vitis/scripts/build_native.ps1','D:/Xilinx',xr.as_posix())
(work/'REBUILD.json').write_text(json.dumps(dict(source=str(R),work=str(work),xilinx=str(xr),variants=a.variants,changed_only_machine_paths=True),indent=2))
print('Prepared independent rebuild:',project,flush=True)
if a.prepare_only:sys.exit(0)
for command in [[sys.executable,str(project/'reference/generate.py')],
                [sys.executable,str(project/'scripts/build_formal.py'),'--variants',*a.variants],
                [sys.executable,str(project/'scripts/analyze_formal.py')]]:
    subprocess.run(command,cwd=project,check=True)
print('REBUILD PASS. Reports:',project/'results/formal')
print('B0/B1 bit/XSA/ELF/BSP build outputs:',project/'release/formal')
print('HLS IP, generated RTL, BSP and intermediate builds:',mirror)
print('Original frozen artifacts and measurements have not been overwritten.')
