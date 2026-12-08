"""Revalidate updated vectors against existing synthesized designs; no resynthesis.
Run reference/generate.py in each configured build mirror after updating its
Ref/Starter and config provenance. The normal fresh-build entry remains build_formal.py.
"""
from pathlib import Path
import subprocess,shutil
R=Path(__file__).resolve().parents[1]
for variant in ['B0','B1','B2','Q12','Q8']:
    d=Path('D:/FPGA/ECE481/mlp_formal')/variant
    t=d/'revalidate.tcl'
    t.write_text('cd {'+d.as_posix()+'/build}\nopen_project hls_B0\nopen_solution solution1\ncsim_design -clean\ncosim_design -rtl verilog\nexit\n')
    out=R/'results/formal'/variant
    log=out/'revalidate_20261127.log'
    with log.open('w') as f:
        p=subprocess.run(['D:/Xilinx/Vitis_HLS/2022.1/bin/vitis_hls.bat','-f',str(t)],stdout=f,stderr=subprocess.STDOUT)
    assert p.returncode==0 and 'co-simulation finished: PASS' in log.read_text(errors='replace'),variant
    shutil.copytree(d/'build/hls_B0/solution1/sim/report',out/'sim_report',dirs_exist_ok=True)
    (out/'model_revalidation.PASS').write_text('2026-11-27 new weights/labels C simulation + existing RTL cosimulation PASS; synthesis/IP unchanged\n')
    print(variant,'NEW MODEL C/RTL PASS',flush=True)
