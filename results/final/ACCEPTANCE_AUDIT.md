# 2026-11-27 Fixed 模型复验

2026-11-27 FIXED MODEL: input and sigmoid LUT unchanged; instructor weights/labels replaced. Arithmetic/threshold unchanged. B0/B1/B2=64/64 exact. Q12=64/64, RMSE12.3028198, max error16, all64 scores changed; Q8=32/64, RMSE86.8604304, max error121, all predictions0. Pareto objectives/flags unchanged within tested finite set. HLS estimates and B0/B1 routed reports reused: no hardware modification. New-model C/RTL logs: revalidate_20261127.log. Actual new B0/B1 performance in results/final/board_performance.csv; do not reuse old-model timings as new measurements.


- 新模型五组C/RTL仿真通过；B0/B1共38,400次板测比较零失配，最终冻结Demo 640次通过。
- bit/XSA/ELF/PS init哈希与11月25日实测版本完全一致；只更新模型配置、向量、预期结果和报告。
- 硬件资源/时序报告继续有效；新模型未重复物理断电，相同可执行产物的历史断电证据保留并明确标注。
- 保留7–2–1、动态权重、AXI-Lite、批处理、SOFT/HARD对比、定点DSE/Pareto与全部源代码及复现脚本。推荐B1硬件，SOFT为本网络更快路径。
- 旧完整证据：archive/pre_fixed_20261127.zip。当前记录：board_validation.json、board_performance.csv、combined_dse.csv、cold_power_cycle.json。
- 引用与AI披露沿用docs；Milestone已更新。最终报告、PPT、视频和个人互评仍待完成。
