from pathlib import Path
import json,shutil,hashlib,zipfile,csv,re
R=Path(__file__).resolve().parents[1];O=R/'results/formal';REL=R/'release/formal'
for n in ['B0','B1','B2','Q12','Q8']:assert (O/n/'hls.PASS').exists(),n
for n in ['B0','B1']:assert (O/n/'hardware.PASS').exists(),n
for n in ['B0','B1','B2','Q12','Q8']:
 d=Path('D:/FPGA/ECE481/mlp_formal')/n;dest=REL/n;dest.mkdir(parents=True,exist_ok=True)
 shutil.copy2(d/'release/mlp_B0.zip',dest/'mlp_ip.zip')
 with zipfile.ZipFile(dest/'source.zip','w',zipfile.ZIP_DEFLATED) as z:
  for folder in ['common','config','reference','hls','vitis','vivado','tests','Ref/Starter']:
   for p in (d/folder).rglob('*'):
    if p.is_file() and '__pycache__' not in str(p):z.write(p,p.relative_to(d))
 if n in ['B0','B1']:
  shutil.copytree(R/'demo',dest/'demo',dirs_exist_ok=True)
  shutil.copy2(R/'host/summarize_board.py',dest/'host/summarize_board.py')
 info=dict(variant=n,part='xc7z020clg400-1',clock_ns=10,config=json.loads((d/'config/formal.json').read_text()),opt={'B0':0,'B1':1,'B2':2,'Q12':1,'Q8':1}[n],board_tested=False,hardware_exported=n in ['B0','B1'])
 (dest/'BUILD.json').write_text(json.dumps(info,indent=2))
 (dest/'manifest.json').write_text(json.dumps({str(p.relative_to(dest)):hashlib.sha256(p.read_bytes()).hexdigest() for p in dest.rglob('*') if p.is_file() and p.name!='manifest.json'},indent=2))
rows=list(csv.DictReader((O/'dse_summary.csv').open()))
status='2026-11-25 FORMAL PC acceptance\nS0/S1: confirmed raw U0.8 X, bias=256, original LUT/weights, threshold >=128. Official reference: 64/64 (100%), score range48..195. X_old excluded.\nS2/S3: all five designs C simulation, synthesis, RTL co-simulation and IP export PASS. Official score agreement checked independently against Python and shared SOFT; 5 weight sets plus boundary requests and zero/max input diagnostics.\nS4/S5: B0 and B1 complete Vivado implementation, timing checks, bitstream/XSA, HSI BSP and ARM GCC ELF. Host parsing test PASS; no actual UART/JTAG test yet.\n'
for a in rows:
 status+=f"{a['variant']}: accuracy {a['correct']}/64, RMSE_raw={a['RMSE_raw']}, HLS cycles={a['hls_cycles']}, LUT/FF/DSP/BRAM18K={a['LUT']}/{a['FF']}/{a['DSP']}/{a['BRAM_18K']}"
 if a.get('implemented_WNS_ns'):status+=f", routed WNS/WHS={a['implemented_WNS_ns']}/{a['implemented_WHS_ns']} ns"
 status+='\n'
status+='S7 offline five-point DSE complete; only B0/B1 implemented. HLS estimates are not board timing. B0/B1 exact scores match; Q12/Q8 intentionally approximate, no threshold tuning.\nPending physical board: JTAG detection/download, PS DDR/UART validation, official and diagnostic weight inference, B0/B1 SOFT/HARD and PC roundtrip benchmarks. Power and actual speedup NOT measured. Report/PPT not prepared per user request; milestone needs1-2pages with synthesis/implementation, no board demo.\n'
(R/'results/STATUS.txt').write_text(status,encoding='utf8')
p=R/'Ref/ECE481_MLP_Project_Plan.md';backup=R/'archive/ECE481_MLP_Project_Plan_before_formal.md'
if not backup.exists():shutil.copy2(p,backup)
s=p.read_text(encoding='utf8')
if s.startswith('> 2026-11-25 实际状态更新'):s=s.split('\n\n',1)[1]
intro='> 2026-11-25 实际状态更新：老师已确认新版 X.csv 为无表头 unsigned Q0.8 原始整数，直接使用；现有权重/LUT/labels 配套，分类固定 >=128。偏置选用课程允许的256。S1正式参考64/64（100%）；五组设计C/RTL仿真和HLS综合通过，B0/B1完成bitstream/XSA/BSP/ELF。S6及S7板测待连接开发板。11月27日仅需1–2页综合/实现进度报告，不要求上板。以下早期数据疑问和环境状态为历史记录，以本更新及[实际状态](../results/STATUS.txt)、[正式实验数据](../results/formal/dse_summary.csv)、[工程README](../README.md)为准。\n\n'
s=intro+s
for text in ['确认输入预处理、配套关系与分类阈值。','确认 11 月 27 日检查内容。','选择有写权限的工程/构建目录，建立源码与版本记录。','实际运行工具版本和构建检查。','完成软件参考和测试向量。','HLS C Simulation 通过。','HLS 综合及 C/RTL co-simulation 通过。','Vivado 实现、时序审阅、bitstream/XSA 完成。','ARM SOFT 与硬件调用编译通过。']:s=s.replace('- [ ] '+text,'- [x] '+text)
s=s.replace('- [ ] 定点及架构 DSE 完成。','- [ ] 定点及架构 DSE 完成。（五点离线实验已完成，板上测量待做）');p.write_text(s,encoding='utf8')
with zipfile.ZipFile(REL/'project_sources.zip','w',zipfile.ZIP_DEFLATED) as z:
 for folder in ['common','config','reference','hls','vitis','vivado','host','demo','scripts','tests','docs','Ref']:
  for p in (R/folder).rglob('*'):
   if p.is_file() and '__pycache__' not in str(p):z.write(p,p.relative_to(R))
 z.write(R/'README.md','README.md')
print(status)

