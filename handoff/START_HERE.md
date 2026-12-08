> 2026-11-27 更新：Fixed starter 权重/标签已替换；下文性能数字已更新，完整最新数据见 results/final/board_performance.csv。此次同一硬件重新通过新模型板测；断电证据仅对应11月25日相同可执行产物。

# 组员交接与完整验证入口

这是 ECE481 Topic 2.6 四人组 HARD_HLS + ARM SOFT 工程交接包，适用 **Arty Z7-20 / xc7z020clg400-1**。包含正式模型、所有当前源码、五组HLS实验、B0/B1板上产物、原始实测日志、最终冻结B1及验收材料。不是 Arty Z7-10 版本。

**先使用本文件中的 handoff 入口。** 原 README/demo/build 脚本保留了作者机器的 `D:/Xilinx`、`D:/FPGA` 历史路径；不要直接照搬那些路径。新增入口支持本地工具目录，并将组员结果单独存放。

## 1. 本地准备

- Windows 10/11；Python 3.10 或更高版本。本工程原机 Python 3.13.5、pyserial 3.5。
- 运行已有bit/ELF：安装 Xilinx Vitis 2022.1（含 XSCT、hw_server 和 USB/JTAG cable driver）。推荐与原工程匹配的2022.1工具链；其他版本未验证。工具安装程序、许可证和Python安装程序不包含在ZIP中。
- 如需重跑全部 HLS/Vivado：另需 Vitis HLS 2022.1、Vivado 2022.1；原机 Vivado/HLS为2022.1.2补丁版本。用适用工具许可。无需重新训练模型。
- 将整个ZIP解压到短英文路径，例如 `C:\FPGA\ECE481_MLP`。不要只解压bit/ELF，也不要直接在ZIP预览窗口中运行。建议避开空格、中文、OneDrive同步目录。
- 打开PowerShell，进入包含 README.md、handoff、release 的工程根目录；下文所有命令在此运行。Python命令若不在PATH，将命令中的python替换为解释器绝对路径，PowerShell入口支持 `-Python 'C:\...\python.exe'`。

```powershell
python -m pip install -r handoff/requirements-board.txt
python handoff/verify_package.py
powershell -ExecutionPolicy Bypass -File handoff/verify.ps1 -Mode Check -ToolBin 'C:\Xilinx\Vitis\2022.1\bin'
```

`verify_package.py` 不需要开发板、Xilinx或第三方Python包，检查整个包的SHA256、三个发布包manifest和正式模型64条计算。Check额外检查pyserial和工具路径，不连接或下载开发板。工具可由XILINX_VITIS环境变量/PATH/C或D盘常见路径发现；无法发现时明确传 `-ToolBin`。

## 2. 开发板连接

1. 断电设置 Arty Z7-20：JP4=JTAG、JP5=USB供电、JP2未短接；无需SD卡。不改其他跳线。
2. USB数据线连接板上 **PROG/UART (J14)** 与PC，再上电。确认电源灯亮。
3. 关闭PuTTY、Vitis Terminal等占用UART的程序，仅连接这一块目标板，避免XSCT选中另一设备。
4. `python -m serial.tools.list_ports -v` 查看端口。入口自动识别FTDI VID0403/PID6010；多板或无法唯一识别时传 `-Port COM7` 等实际值，**不要照搬原机COM10**。

## 3. 快速验证最终冻结版

```powershell
powershell -ExecutionPolicy Bypass -File handoff/verify.ps1 -Mode Demo -ToolBin 'C:\Xilinx\Vitis\2022.1\bin'
```

流程：包校验 → JTAG下载冻结B1 → PS/DDR初始化 → ELF运行 → UART发送正式输入和五组运行时权重 → SOFT/HARD输出比对 → 显示64条正式预测。

通过条件：`VALIDATION PASS`，640次分数/分类比较零失配，正式准确率64/64（100%）。此处包括诊断权重的640次比较，准确率只使用官方权重的64个不同样本。输出在 `results/peer/<时间>_Demo`，含JTAG、UART、CSV、统计、版本manifest和PASS.json。

## 4. 完整B0/B1板上验证与性能对比

```powershell
powershell -ExecutionPolicy Bypass -File handoff/verify.ps1 -Mode Full -ToolBin 'C:\Xilinx\Vitis\2022.1\bin' -Port COM7
```

预计数分钟至十余分钟；慢批次仍可能正常，请等待终端最终结果。B0/B1分别测试批长1/7/64、五组动态权重、SOFT/HARD各10轮并排除预热。每版19,200次比较，合计38,400次；最后再次下载冻结B1做640次Demo验证。不要同时运行多个入口。

- `results/peer/<时间>_Full/B0`、`B1` 下保留新CSV、原始UART、JTAG日志和 `batch*.summary.json`。
- summary中mode0=SOFT、mode1=HARD；`by_batch_length` 区分满批与尾批，`soft_over_hard_median_speedup` 为实测加速比。每样本CSV会重复批次计时，不能逐行累加当成总耗时。
- ARM计时：SOFT计算；HARD包含AXI写入/启动/等待/读取。均不含UART和运行时权重加载。PC时间另含完整请求/数据/输出往返。由返回PONG读取计时频率，原机ARM650MHz、timer325MHz、PL100MHz。
- 原机B1 batch64约SOFT16.245µs、HARD123.011µs，SOFT/HARD≈0.1321×；B1比B0硬件调用快约1.296×。PC完整串口往返约239ms。换电脑的PC时间可变化，**不以速度逐位相等为通过条件，也不要求FPGA更快**。
- 原有 `results/board`、`results/formal`、`results/final` 是作者历史证据；组员的新测试独立存放，不混入作者结果。不要运行旧的freeze/finish/update/finalize脚本覆盖这些证据。

断电复验：上述测试结束后，关闭板电源、确认灯灭、等约5秒再上电，然后再运行Demo（如COM变化使用新端口）。保存该次目录并人工注明确实断过电。脚本不把软件复位当成物理断电，PASS.json也不自动声称完成了物理操作。JTAG方案每次断电后都需重新下载；不期望断电自动启动。

## 5. 可选：独立重跑全部PC构建

板上验证不需要重新构建。若组员要复核C仿真、RTL co-simulation、综合和实现，可用以下入口；必须使用一个**尚不存在**的短英文工作目录，避免覆盖原工程。

```powershell
python -m pip install -r handoff/requirements-analysis.txt
python handoff/rebuild.py --work C:/mlp_peer_build --xilinx-root C:/Xilinx
```

默认构建B0/B1/B2/Q12/Q8的C sim、HLS synthesis、RTL co-sim和IP；B0/B1再进行Vivado实现、bit/XSA、HSI BSP和ARM GCC ELF。可用 `--variants B0 B1` 缩小范围；`--prepare-only` 只准备目录并检查路径，不运行构建。

入口复制原源码到 `<work>/project`，仅将构建脚本中的本机工具/镜像路径改成本地路径，并固定所用Python解释器；模型与核心代码不改。HLS目标目录历史名称hls_B0在各variant独立镜像内复用，B1/B2通过MLP_OPT区分，并不是五组使用同一个优化配置。

输出：`<work>/project/results/formal`报告，`<work>/project/release/formal/B0或B1` bit/XSA/ELF，`<work>/variants/<variant>`含完整HLS/Vivado/BSP中间文件。原始冻结包不变。工具版本/时间戳可能使重建二进制哈希不同，应比较功能、配置和报告，不要求重建文件与原bit逐字节一致。该入口不自动将新构建认定为已上板验收，也不调用会覆盖历史状态的finalize脚本。

## 6. 交付内容与审查依据

- `Ref`：Manual、项目计划、老师CSV；X_old.csv仅备份不参与模型。
- `common/config/reference/hls/vitis/vivado/host/tests/demo/scripts`：源码、数值配置、testbench、构建与通信脚本；PS/IP约束由Tcl生成，IP包也含XDC。
- `release/formal`：五组HLS IP和源码快照；B0/B1完整板上产物、驱动与哈希。
- `release/final/B1`：最终冻结推荐架构；`technical_snapshot.zip`及其SHA保留；`BUILD.json`的board_tested=false为构建时历史记录，后续实测见VALIDATED.json。
- `results`：原始构建/板测日志、准确率、资源、时序、DSE/Pareto、性能表图、断电复验和最终技术审查。`results/final/ACCEPTANCE_AUDIT.md`为逐项要求对照。
- `docs/SOURCE_ATTRIBUTION.txt`、`AI_USAGE.txt`、`AI_AUDIT_ADDENDUM.txt`：来源与AI披露。老师允许AI是用户明确转述；原始书面许可如有应随报告保留。
- `handoff/FILES_SHA256.json`：外层当前所有交接文件校验清单（不含清单自身，忽略后续新日志）。ZIP外另附整包SHA256。

旧发布manifest把Python 3.13生成的`__pycache__/*.pyc`也列入了清单；B0/B1其中的reference缓存在后续运行时已更新。这不涉及源代码或板上二进制变化。交接验证对这些明确列出的可再生缓存不做发布验收，所有其他清单项仍严格校验；旧manifest不改写。正式B0/B1不携带缓存，冻结B1的原缓存和完整历史快照照原样保留。交接UART入口使用Python的-B选项避免写回缓存；源码、bit/XSA/ELF、PS init、权重/输入均不作例外。

未包含可再生的庞大build缓存、工具安装包、过时合成数据开发归档；当前正式源码、正式产物与原始证据均已包含。无需访问作者D盘旧Lab目录即可重新构建，所需PS配置已在包内。

最终报告、PPT、演示视频、个人互评尚未制作；Milestone Markdown已更新，本包是完整**工程技术交接包**，不是宣称这些文书交付已经完成。组员还须核对各人分工并能解释实现。B2/Q12/Q8只离线验证；不应编造它们的板测或功耗。

## 7. 常见定位

- hash失败：先重新完整解压，勿编辑release或数据后继续称冻结版；改源码后需在独立构建目录重建。
- 没有JTAG目标：检查电源、USB数据线、JP4和Xilinx cable driver；查看该次jtag.log。不要反复盲目插拔。
- 串口占用/超时：关终端软件，检查COM和是否刚换了USB口；查看UART/JTAG日志，不以修改阈值或数据解决。
- 3121端口被其他hw_server占用：先确认其连接的是本地目标板；需要时关闭旧Xilinx会话再重试。
- 工具返回失败时入口停止，不生成PASS.json；保留失败目录交回定位。
