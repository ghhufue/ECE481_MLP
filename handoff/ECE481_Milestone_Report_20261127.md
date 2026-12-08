# ECE481 Final Project — Milestone Report

**Topic 2.6: MLP Neural Network**  
**Group members:** Duan Yikun, Yuan Haotong, Zhao Tong, Zhao Ziyue  
**Date:** November 26, 2026

## Progress so far

Our project compares an ARM software implementation with an HLS implementation of a small MLP on the Arty Z7-20. We are using the supplied 7–2–1 network and pretrained weights. The system uses a Vitis bare-metal application, an AXI-Lite interface to the accelerator, and JTAG downloading. The PC sends input samples over UART and receives the prediction results.

Our early work focused on understanding the network calculations, setting up the tools, and building a software reference. Before the updated input file was available, we used separate synthetic inputs to check the calculation and interfaces. We received the updated input file on November 25. The corrected starter package subsequently supplied by the instructor also updates the weights and labels; we have incorporated these corrections into the reference model. It contains 64 samples with seven unsigned fixed-point integer inputs each. We use these values directly, without normalization or extra scaling, and keep the supplied weights, sigmoid table, and labels. The classification rule is `output >= 128`.

We have implemented a Python reference and the C/C++ inference code. The numerical rules are kept consistent across them, including the bias input of 256, scaling after accumulation, and sigmoid table indexing. This gives us a common set of expected outputs for checking the software and hardware paths.

The baseline HLS kernel and testbench are also in place. The kernel supports runtime loading of the 19 weights and batches of up to 64 samples. We have run C simulation and initial HLS synthesis using Vitis HLS 2022.1.2. The testbench covers the supplied inputs, changes of weights, and basic boundary cases. The ARM application and Python UART client have been prepared for the system-level checks.

## Preliminary results

The baseline HLS calculation matches the software reference on all 64 supplied samples. Against the supplied labels, the reference predicts 64 out of 64 correctly (100%). This result uses the corrected starter weights and labels, with the same arithmetic and threshold as before. Matching the reference calculation and classification accuracy remain separate checks.

The following figures are from the baseline HLS synthesis report for `xc7z020clg400-1`, with a 10 ns target clock period.

| Metric | Baseline result |
| --- | ---: |
| Estimated clock period | 6.939 ns |
| Reported maximum latency | 6,277 cycles |
| LUTs / flip-flops | 1,414 / 1,316 |
| DSP blocks | 5 |
| BRAM, 18 Kb units | 5 |

These figures give us a starting point for optimization. They are HLS estimates rather than routed resource counts or measured system latency. In particular, accelerator computation alone does not include all the work needed to move inputs and results through AXI-Lite. The final software/hardware comparison will account for that overhead and report UART round-trip time separately.

## Plan for finishing the project

We are keeping the original project schedule, with time reserved for another group member to reproduce the results and for problems found during integration.

| Dates | Planned work |
| --- | --- |
| Nov. 28–30 | Review the Zynq/HLS integration and matching ARM build. Verify the complete UART-to-inference path on the board, including weight changes and different batch sizes. |
| Dec. 1–4 | Compare pipelining, loop unrolling, and reduced fixed-point precision. Collect consistent ARM/HLS timings and examine the accuracy, resource, and latency tradeoffs. |
| Dec. 5–6 | Confirm the selected design through group verification, freeze the submission version, and prepare the demo and backup recording. |
| Dec. 7–9 | Finish the slides, rehearse the group presentation, and prepare for the December 9 demonstration. |
| Dec. 10–16 | Complete the final report, check the reproduction instructions and code package, and submit the required materials and individual peer evaluations. |
