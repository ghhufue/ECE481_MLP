from pathlib import Path
import csv,json,re,hashlib,zipfile
R=Path(__file__).resolve().parents[1];O=R/'results/final'
v=json.loads((O/'board_validation.json').read_text());assert len(v['checks'])==2
rows=list(csv.DictReader((O/'board_performance.csv').open()))
def point(n,mode):return next(a for a in rows if a['variant']==n and a['mode']==mode and a['configured_batch']=='64' and a['actual_batch']=='64')
a=point('B0','HARD_HLS');b=point('B1','HARD_HLS');s=point('B1','SOFT')
validated=json.loads((R/'release/final/B1/VALIDATED.json').read_text());cold=validated['cold_power_cycle_verified']
demos=[p for p in (R/'results/demo').glob('*') if (p/'release_manifest.json').exists()];assert demos,'Demo replay missing'
text=f'''2026-11-27 BOARD ACCEPTANCE
S6 COMPLETE: Arty Z7-20 xc7z020, COM10 FTDI0403:6010; both B0/B1 JTAG downloads, PS/DDR initialization and UART inference succeeded. 19,200 comparisons per design, 38,400 total, zero score/label mismatches. Five runtime weight sets, batch1/7/64, ten repeats per mode. Independent direct-CSV calculation verified64/64 (100%); instructor updated weights/labels; numerical rules and threshold unchanged.
S7 COMPLETE for selected technical scope: five-point offline precision/architecture DSE plus actual B0/B1 measurements. Official batch64 SOFT median {float(s['arm_median_us']):.6f} us; B0 HARD {float(a['arm_median_us']):.6f} us; B1 HARD {float(b['arm_median_us']):.6f} us. B1 SOFT/HARD speedup={float(b['soft_over_this_arm_speedup']):.6f}x (FPGA invocation is slower than ARM). B0/B1 hardware speedup={float(a['arm_median_us'])/float(b['arm_median_us']):.6f}x. Full throughput, min/max/p95, PC roundtrip in results/final/board_performance.csv.
Measurement boundary: ARM650MHz, global timer325MHz, PL100MHz, -O2, I/D Cache enabled. SOFT computation vs HARD AXI write/start/poll/read; both exclude weight loading/UART. PC measurements include full request/data/results. Global timer overhead not subtracted. Repeated prefixes are not independent accuracy samples.
S8 TECHNICAL FREEZE: release/final/B1 contains byte-identical tested bit/XSA/ELF and hashes; demo/run_demo.ps1 successfully reloads and verifies640 outputs across five weight sets. Physical power-cycle verification: {cold}. Demo log: {demos[-1].relative_to(R)}.
Recommendation: retain B1 as course HLS architecture (less area and faster than B0), use SOFT for maximum performance on this small7-2-1 workload. B2 is HLS-only: more DSP for lower kernel estimate; no board speedup claim. Q12 changes scores, Q8 collapses labels tozero (32/64); neither substitutes for exact official model.
Remaining: formal Report/PPT, team contribution/peer forms, demo video not produced per current scope. No board power measurement or exhaustive DDR stress test; no claim of either. {'Physical cold replay was not repeated for the new model; prior identical executable cold replay remains archived.' if not cold else 'Cold-power-cycle JTAG replay passed.'}
'''
(R/'results/STATUS.txt').write_text(text,encoding='utf8');(O/'TECHNICAL_SUMMARY.txt').write_text(text,encoding='utf8')
block=f'''<!-- BOARD_STATUS_START -->
## 2026-11-27 实机验收与最终入口

S6通过：B0/B1各19,200次比较、合计38,400次分数和标签比较无误；正式64条准确率64/64（100%），已独立复核。

64样本ARM计时中位数：SOFT {float(s['arm_median_us']):.3f} µs，B0 HARD {float(a['arm_median_us']):.3f} µs，B1 HARD {float(b['arm_median_us']):.3f} µs。B1对B0硬件调用改善{float(a['arm_median_us'])/float(b['arm_median_us']):.3f}×，但SOFT更快。HARD包含AXI传输/启动/等待/读取；UART往返另列，不能与HLS周期直接混比。

冻结推荐硬件为 `release/final/B1`，性能优先时使用SOFT路径。运行 `powershell -ExecutionPolicy Bypass -File demo/run_demo.ps1` 自动识别串口、校验哈希、重新下载并显示正式64条结果和动态权重验证。当前板卡COM10；也可显式 `-Port COM10`。本次物理断电复验状态：{cold}。

实验素材：[实测表](results/final/board_performance.csv)、[五点DSE与实测合表](results/final/combined_dse.csv)、[实测图](results/final/board_performance.png)、[验证日志索引](results/final/board_validation.json)、[独立计算核对](results/board/independent_check.json)。板上测试不改变任何正式模型数据。
<!-- BOARD_STATUS_END -->
'''
p=R/'README.md';old=p.read_text(encoding='utf8');old=re.sub(r'<!-- BOARD_STATUS_START -->.*?<!-- BOARD_STATUS_END -->\n?', '',old,flags=re.S);old=old.replace('当前没有板上耗时、功耗或加速比结论。','板上耗时和加速比已实测，见顶部结果；功耗未测量。').replace('继承 Lab 2 的 DDR skew 警告以及实际 UART/DDR/JTAG 稳定性留待上板确认。','继承的 DDR skew 警告保留；本次 JTAG、DDR 程序执行和 UART 推理均正常，未做全容量 DDR 压力测试。');p.write_text(block+'\n'+old,encoding='utf8')
p=R/'Ref/ECE481_MLP_Project_Plan.md';old=p.read_text(encoding='utf8');old=re.sub(r'^> 2026-11-27 板上更新：.*?\n\n','',old,flags=re.S)
note='> 2026-11-27 板上更新：S6通过，B0/B1合计38,400次比较零不一致；正式准确率64/64独立复核。S7五点离线DSE及B0/B1实测完成，FPGA调用慢于ARM，推荐B1硬件并保留SOFT快路径。S8已冻结B1并完成Demo重载复验；物理断电复验='+str(cold)+'，Demo视频未录制。以下旧进度为历史记录，以[当前状态](../results/STATUS.txt)为准。\n\n'
for item in ['完成一次 JTAG/UART 连接检查。','完整串口板上推理与更换权重验证通过。','ARM 与硬件端到端基准完成。']:old=old.replace('- [ ] '+item,'- [x] '+item)
old=old.replace('- [ ] 定点及架构 DSE 完成。（五点离线实验已完成，板上测量待做）','- [x] 定点及架构 DSE 完成。（五点离线实验+B0/B1板上实测）');p.write_text(note+old,encoding='utf8')
print(text)
