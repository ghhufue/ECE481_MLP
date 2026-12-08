from pathlib import Path
import shutil,json,subprocess,os,concurrent.futures,hashlib,zipfile,argparse
R=Path(__file__).resolve().parents[1];BASE=Path('D:/FPGA/ECE481/mlp_formal');OUT=R/'results/formal';REL=R/'release/formal'
CONFIGS={'B0':(16,8,0),'B1':(16,8,1),'B2':(16,8,2),'Q12':(12,6,1),'Q8':(8,4,1)}
def run(cmd,log,env=None,required=None):
 with log.open('w') as f: p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,env=env)
 text=log.read_text(errors='replace')
 if p.returncode or (required and required not in text):raise RuntimeError(str(log)+' failed')
def hardware(name,d):
 out=OUT/name;dest=REL/name;dest.mkdir(parents=True,exist_ok=True)
 run(['D:/Xilinx/Vivado/2022.1/bin/vivado.bat','-mode','batch','-source',str(d/'vivado/scripts/build.tcl'),'-log',str(out/'vivado_native.log'),'-journal',str(out/'vivado.jou')],out/'vivado.log',required='Successfully created Hardware Platform')
 run(['powershell','-ExecutionPolicy','Bypass','-File',str(d/'vitis/scripts/build_native.ps1')],out/'vitis.log',required='ELF32')
 for f in ['mlp.bit','mlp.xsa','mlp.elf','mlp.map','mlp_B0.zip']:shutil.copy2(d/'release'/f,dest/f)
 with zipfile.ZipFile(dest/'mlp.xsa') as z:
  for f in z.namelist():
   if f.endswith('ps7_init.tcl'):(dest/'ps7_init.tcl').write_bytes(z.read(f))
 shutil.copytree(d/'build/hls_B0/solution1/impl/ip/drivers',dest/'drivers',dirs_exist_ok=True)
 for f in (d/'results/B0').glob('*'):shutil.copy2(f,out/f.name)
 for folder in ['config','common','host','reference','tests','Ref/Starter','demo']:shutil.copytree(d/folder,dest/folder,dirs_exist_ok=True)
 manifest={str(p.relative_to(dest)):hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.rglob('*') if p.is_file() and p.name!='manifest.json'}
 (dest/'manifest.json').write_text(json.dumps(manifest,indent=2));(out/'hardware.PASS').write_text('Vivado timing/bit/XSA + HSI/BSP/GCC ELF PASS\n')
 print(name,'HARDWARE+ELF PASS',flush=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--variants',nargs='+',default=list(CONFIGS));ap.add_argument('--resume',action='store_true');args=ap.parse_args()
 futures=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
  for name in args.variants:
   bits,frac,opt=CONFIGS[name];d=BASE/name;out=OUT/name
   out.mkdir(parents=True,exist_ok=True);d.mkdir(parents=True,exist_ok=True)
   if not (args.resume and (out/'hls.PASS').exists()):
    for marker in ['hls.PASS','hardware.PASS']:
     (out/marker).unlink(missing_ok=True)
    for folder in ['hls','common','config','reference','tests','vitis','vivado','host','demo','Ref/Starter']:shutil.copytree(R/folder,d/folder,dirs_exist_ok=True)
    for folder in ['build','release','results/B0']:(d/folder).mkdir(parents=True,exist_ok=True)
    cfg=json.loads((d/'config/formal.json').read_text());cfg.update(bits=bits,frac=frac,variant=name);(d/'config/formal.json').write_text(json.dumps(cfg,indent=2))
    run(['python',str(d/'reference/generate.py')],out/'reference.log')
    env=os.environ.copy();env.update(MLP_VARIANT='B0',MLP_OPT=str(opt))
    run(['D:/Xilinx/Vitis_HLS/2022.1/bin/vitis_hls.bat','-f',str(d/'hls/scripts/build.tcl')],out/'hls.log',env,required='Generated output file')
    assert 'co-simulation finished: PASS' in (out/'hls.log').read_text()
    for folder in ['syn/report','sim/report']:shutil.copytree(d/'build/hls_B0/solution1'/folder,out/folder.replace('/','_'),dirs_exist_ok=True)
    shutil.copytree(d/'results/formal',out/'reference',dirs_exist_ok=True)
    (out/'hls.PASS').write_text('C simulation + synthesis + RTL cosim + export PASS\n')
    print(name,'HLS PASS',flush=True)
   if name in ['B0','B1'] and not (args.resume and (out/'hardware.PASS').exists()):futures.append(executor.submit(hardware,name,d))
  for f in futures:f.result()
