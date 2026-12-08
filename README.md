> 2026-11-27 Fixed Starter 更新：只替换老师的新权重和标签；输入/LUT、计算规则及硬件/ELF不变。五组新数据C/RTL复验通过，日志为各variant的revalidate_20261127.log。原综合/布局布线报告继续适用。历史模型结果已归档于archive/pre_fixed_20261127.zip；本次未重复物理断电，11月25日相同可执行产物的断电证据仍保留。

<!-- BOARD_STATUS_START -->
## 2026-11-27 实机验收与最终入口

S6通过：B0/B1各19,200次比较、合计38,400次分数和标签比较无误；正式64条准确率64/64（100%），已独立复核。

64样本ARM计时中位数：SOFT 16.245 µs，B0 HARD 159.471 µs，B1 HARD 123.011 µs。B1对B0硬件调用改善1.296×，但SOFT更快。HARD包含AXI传输/启动/等待/读取；UART往返另列，不能与HLS周期直接混比。

冻结推荐硬件为 `release/final/B1`，性能优先时使用SOFT路径。运行 `powershell -ExecutionPolicy Bypass -File demo/run_demo.ps1` 自动识别串口、校验哈希、重新下载并显示正式64条结果和动态权重验证。当前板卡COM10；也可显式 `-Port COM10`。本次物理断电复验状态：False。

实验素材：[实测表](results/final/board_performance.csv)、[五点DSE与实测合表](results/final/combined_dse.csv)、[实测图](results/final/board_performance.png)、[验证日志索引](results/final/board_validation.json)、[独立计算核对](results/board/independent_check.json)。板上测试不改变任何正式模型数据。
<!-- BOARD_STATUS_END -->




# ECE481 正式模型工程

当前入口为正式数据版：`Ref/Starter/X.csv` 为老师确认的 64×7、无表头 unsigned Q0.8 原始整数。直接发送，不做归一化或额外缩放。旧版浮点 `X_old.csv` 不参与计算。

数值规则见 `docs/FORMAL_NUMERICS.txt`。偏置输入选择课程允许的 256；乘加后统一向下取整，索引饱和到 255，使用原始 sigmoid.csv；输出保留完整分数；分类固定 `out >= 128`。正式参考正确 64/64（100%），逐样本中间值见 `results/formal/predictions.csv`。这不是实现错误率；软硬件必须逐分数匹配参考。

## 构建、结果与版本

保留已有 Lab 2 PS 配置及 Windows Xilinx 2022.1.2 / Vitis 2022.1 / HSI / Make / ARM GCC 路线。工具不能可靠处理空格路径，因此真实构建目录为 `D:/FPGA/ECE481/mlp_formal/{B0,B1,B2,Q12,Q8}`；工作区保留源码、日志和发布包。

```powershell
python reference/generate.py
python scripts/build_formal.py
python scripts/analyze_formal.py
python scripts/finalize_formal.py
```

只继续一次未完成的相同源码构建：`python scripts/build_formal.py --resume`。**修改源码或配置后不要使用 --resume**；重新构建所选点，例如 `--variants B0 B1`。脚本会验收 C/RTL PASS、IP 导出、时序和 ELF，不依赖 Eclipse。仅改 ARM 源码时，将更新的 `vitis/src` 复制到对应短路径镜像，再执行镜像下 `vitis/scripts/build_native.ps1`；重新发布并更新 manifest 后才可用于测试。

- `results/formal/{variant}`：原始 HLS 日志、综合/co-sim 报告、独立参考；B0/B1 另含 Vivado 时序/资源/DRC 和 ELF 编译日志。
- `results/formal/dse_summary.csv`、`dse.png`：正式样本精度、HLS 资源/延迟、已测试集合中的 Pareto 比较。
- `release/formal/B0`、`B1`：分别为基础版、流水线版，含匹配的 bitstream、XSA、ELF、初始化 Tcl、驱动、数值头、测试向量、Host 和哈希清单。
- B2 为展开版；Q12/Q8 为 unsigned 12-bit/6-frac、8-bit/4-frac 的近似运算实验（接口仍是原始 Q0.8），仅完成离线 HLS 流程，不替代精确正式模型。
- 原合成项目保存在 `archive/synthetic_20261124.zip`，旧发布包与结果位于 archive；不能混用旧 MLP1 固件和正式 MLP2 工具。
- `config/formal.json`、`reference/generate.py`、`common/mlp_numeric.h` 集中定义数值规则。`common/numeric_config.h` 是生成文件。

## 连接开发板后

1. 确认 Arty Z7-20 / xc7z020。若正在运行 Linux，先正常关机；断电后将 JP4 设为板上 **JTAG** 标识位置。JP2 保持默认级联 JTAG 配置，不切换 Independent JTAG。
2. 仅 USB 供电时将 JP5 设为 **USB**。连接支持数据传输的 Micro-USB 线到 **J14 / PROG-UART** 与 PC，开启电源。无需写 SD 卡，也不要改 JP2/JP3。跳线变化需要重新上电才生效。
3. 关闭 PuTTY/Vitis Terminal 等占用串口的程序。运行 `python -m serial.tools.list_ports -v`，选择本板实际 COM 口。
4. 在工程根目录执行以下命令（将 COMx 替换为实际端口）：

```powershell
powershell -ExecutionPolicy Bypass -File demo/test_board.ps1 -Port COMx -Variant B0
powershell -ExecutionPolicy Bypass -File demo/test_board.ps1 -Port COMx -Variant B1
```

脚本先验证 manifest，按需启动 hw_server，下载对应 bitstream、初始化 PS/DDR、下载 ELF，然后测试批长 1/7/64、每种重复 10 次，含预热与五组权重。第一组为老师模型，其余是动态权重及边界诊断，不能用于报告正式准确率。输出保存于 `results/board`：逐样本 CSV、UART 原始日志、统计 JSON、所用版本清单。任何数值/标签不一致会报错停止；不默默重试掩盖故障。

底层手动入口：`xsct demo/run_jtag.tcl <发布包绝对路径>`；或 `python release/formal/B0/host/serial_client.py --port COMx --batch-size 64 --repeat 10 --out results/board_manual.csv`。

ARM 采用 -O2 并启用 I/D Cache。SOFT 计时包含 ARM 推理；HARD 包含 AXI 输入传输、启动、等待及读取；两者均排除权重配置、UART。另存 PC 往返时间。每行重复批次计时，汇总必须按 batch 去重，已经由 `host/summarize_board.py` 实现。尾批与满批不能混成单一每批速度结论；当前正式 64 条数据批长 7 的末批为 1 条。

继承的 DDR skew 警告保留；本次 JTAG、DDR 程序执行和 UART 推理均正常，未做全容量 DDR 压力测试。板上耗时和加速比已实测，见顶部结果；功耗未测量。

接线依据：[Digilent Arty Z7 Reference Manual](https://assets.testequity.com/te1/Documents/pdf/digilent/Digilent_Arty_Z7_Reference_Manual.pdf)，Sections 1、3、6。
