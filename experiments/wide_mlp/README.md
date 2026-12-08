# FPGA MLP 性能实验

实验版和课程的 7→2→1 正式模型分别构建。所有实验使用 Arty Z7-20 和 100 MHz PL 时钟。ARM C 对照启用 Cortex-A9 I/D Cache，以 `-O3` 编译，每个测点的 ARM 和 FPGA 使用相同的权重、输入和定点规则。

- `wide` 使用 7→64→1，支持 4、8、16 路并行。每路独立读 sigmoid ROM，组循环达到 `II=1`。
- `deep-serial` 与 `deep-pipeline` 使用相同的 7→64→8→1 双 sigmoid 隐藏层。串行版按样本依次计算各层。流水版用两条 64 位 FIFO 连接首层、第二隐藏层和输出层，允许同一个批次中的多个样本处于不同阶段。两个版本均以 8 项为一组并行乘加。

ARM 每样本写 2 个 32 位 AXI-Lite 字，按对读取 16 位分数。64 条样本合计写 128 字、读 32 字。ARM 计时包含打包、写入、启动和等待、读取和解包。UART 和权重装载在计时区间之外，PC UART 往返单列。

## 单隐藏层实测

使用 577 项非零参数，每批长重复 10 次。FPGA 时间为 ARM 侧量到的完整调用时间中位数。

| 并行路数 | FPGA，1 条 | FPGA，7 条 | FPGA，64 条 | 64 条相对 ARM 加速 | DSP | LUT |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 2.122 µs | 6.934 µs | 51.291 µs | 3.92× | 32 | 2,263 |
| 8 | 2.065 µs | 6.366 µs | 46.120 µs | 4.36× | 64 | 2,970 |
| 16 | 2.120 µs | 5.975 µs | 43.054 µs | 4.67× | 128 | 3,050 |

64 条批次的 ARM C 对照约为 **200.9 µs**。16 路比 8 路缩短 **3.07 µs** 的完整调用时间，DSP 从 64 增至 128。满批的单独输入写入约 **25.7 µs**。各版本均通过 100 MHz 布局布线时序。 [4 路板测](../../results/wide_mlp/lanes4/board.summary.json) · [8 路板测](../../results/wide_mlp/lanes8/board.summary.json) · [16 路板测](../../results/wide_mlp/lanes16/board.summary.json) · [HLS 对比](../../results/wide_mlp/hls.csv)

## 双隐藏层流水线实测

两个实现使用相同的 1,041 项非零权重、输入、批长和 100 MHz PL 时钟。每个批长预热后各测 10 次。表中为 ARM 侧计时中位数。

| 批大小 | ARM C（流水版固件） | FPGA 层间串行 | FPGA 层间流水 | 流水版相对 ARM 加速 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 6.417 µs | 2.106 µs | 2.117 µs | 3.03× |
| 7 | 44.283 µs | 7.343 µs | 6.086 µs | 7.28× |
| 64 | 403.631 µs | 56.315 µs | 42.620 µs | 9.47× |

64 条批次使用流水线后，启动和等待由 **25.395 µs** 降至 **11.692 µs**，完整调用耗时减少 **24.3%**。单条样本基本持平。两版均使用 128 个 DSP，串行版占 4,903 个 LUT，流水版占 5,276 个 LUT，100 MHz 时序均通过。两版各通过 2,224 次板上分数和标签校验。 [串行板测](../../results/wide_mlp/deep-serial/board.summary.json) · [流水板测](../../results/wide_mlp/deep-pipeline/board.summary.json) · [流水综合报告](../../results/wide_mlp/deep-pipeline/infer_batch_csynth.rpt) · [流水时序](../../results/wide_mlp/deep-pipeline/timing_summary.rpt)

## 验证与构建

从仓库根目录运行。主机检查需要 C++14 编译器。生成 bitstream 和 ELF 使用 Vitis HLS、Vivado 和 Vitis 2022.1。选择本机无空格的构建目录。

```powershell
python -B experiments/wide_mlp/build.py check
python -B experiments/wide_mlp/build.py check --model deep-serial
python -B experiments/wide_mlp/build.py check --model deep-pipeline
python -B experiments/wide_mlp/build.py all --lanes 8 --xilinx D:/Xilinx --work-dir C:/ece481_wide
python -B experiments/wide_mlp/build.py all --model deep-serial --xilinx D:/Xilinx --work-dir C:/ece481_wide
python -B experiments/wide_mlp/build.py all --model deep-pipeline --xilinx D:/Xilinx --work-dir C:/ece481_wide
```

默认 `check` 检查单隐藏层的 4、8、16 路。需要单独比较综合结果时，可以用 `hls --lanes 4 8 16`。同一目录完成 HLS 后可用 `hardware` 和同一组模型、并行度参数继续实现。工具日志位于对应的 `lanesN/results` 或 `deep-*/results`，HLS 原始报告位于各构建目录的 `build/hls_B0/solution1`，可下载到板上的产物位于各构建目录的 `release`。

## 板测

启动 Xilinx `hw_server`，再用现有 JTAG 脚本下载仓库中的 8 路板测包。把 `COM4` 替换成当前的串口。使用本机构建产物时，将包路径指向对应的 `lanesN/release`。

```powershell
python -m pip install -r handoff/requirements-board.txt
python -B scripts/verify_bundle.py release/wide_mlp/lanes8
& D:/Xilinx/Vitis/2022.1/bin/xsct.bat demo/run_jtag.tcl release/wide_mlp/lanes8
python -B experiments/wide_mlp/benchmark.py --lanes 8 --port COM4 --bundle release/wide_mlp/lanes8 --out results/wide_mlp/board_replay.csv --require-speedup
```

复测 4 路或 16 路时，同时修改包路径和 `--lanes`。复测双隐藏层时，包路径改为 `release/wide_mlp/deep-serial` 或 `release/wide_mlp/deep-pipeline`，并为基准脚本传入对应的 `--model`，并行度为 8。

板测先验证每组权重下 ARM 和 FPGA 的分数及标签，再用非零参数测试 1、7、64 条样本的批次。每个批长预热后默认测 10 次并取中位数。`--require-speedup` 要求满批 FPGA 调用快于 ARM。单隐藏层还验证了老师的权重，额外 62 个神经元的输出权重设为 0 时，原始样本的 64 个分数逐项复现。双隐藏层使用固定种子生成的性能测试权重。

## 数据与接口

- 第一隐藏层每个神经元依次存偏置和 7 个特征权重。双隐藏层在其后存 8 个第二层偏置，再按神经元存 8×64 项第二层权重。末尾为输出偏置和输出权重，总计 577 或 1,041 个无符号字节。偏置输入是 256。累加后右移 8 位，隐藏层索引饱和到 255，输出保留完整分数，分类固定为 `score >= 128`。
- UART 115200 8N1。握手为 `PING` → `PONG <profile> <lanes> <timer_hz>`，三个模型依次为 `MLP64`、`MLP64DS`、`MLP64DP`。发送 `W <十进制权重字节>` 后等待 `OK W`。运行发送 `R <mode> <batch_id> <n>`，收到 `OK DATA` 后发送 n 行输入。模式 0 为 ARM，模式 1 为 FPGA。
- 每批返回 `Y <batch_id> <sample> <score> <label>`，然后返回 `T <batch_id> <total_ticks> <write_ticks> <start_wait_ticks> <read_ticks>`。ARM 模式只有总时间。
