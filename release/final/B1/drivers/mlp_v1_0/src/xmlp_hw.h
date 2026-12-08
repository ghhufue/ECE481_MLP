// ==============================================================
// Vitis HLS - High-Level Synthesis from C, C++ and OpenCL v2022.1.2 (64-bit)
// Tool Version Limit: 2022.04
// Copyright 1986-2022 Xilinx, Inc. All Rights Reserved.
// ==============================================================
// CTRL
// 0x000 : Control signals
//         bit 0  - ap_start (Read/Write/COH)
//         bit 1  - ap_done (Read/COR)
//         bit 2  - ap_idle (Read)
//         bit 3  - ap_ready (Read/COR)
//         bit 7  - auto_restart (Read/Write)
//         bit 9  - interrupt (Read)
//         others - reserved
// 0x004 : Global Interrupt Enable Register
//         bit 0  - Global Interrupt Enable (Read/Write)
//         others - reserved
// 0x008 : IP Interrupt Enable Register (Read/Write)
//         bit 0 - enable ap_done interrupt (Read/Write)
//         bit 1 - enable ap_ready interrupt (Read/Write)
//         others - reserved
// 0x00c : IP Interrupt Status Register (Read/COR)
//         bit 0 - ap_done (Read/COR)
//         bit 1 - ap_ready (Read/COR)
//         others - reserved
// 0x010 : Data signal of ap_return
//         bit 31~0 - ap_return[31:0] (Read)
// 0x018 : Data signal of op
//         bit 31~0 - op[31:0] (Read/Write)
// 0x01c : reserved
// 0x020 : Data signal of n
//         bit 31~0 - n[31:0] (Read/Write)
// 0x024 : reserved
// 0x080 ~
// 0x0ff : Memory 'weights' (19 * 32b)
//         Word n : bit [31:0] - weights[n]
// 0x100 ~
// 0x1ff : Memory 'outputs' (64 * 32b)
//         Word n : bit [31:0] - outputs[n]
// 0x800 ~
// 0xfff : Memory 'inputs' (448 * 32b)
//         Word n : bit [31:0] - inputs[n]
// (SC = Self Clear, COR = Clear on Read, TOW = Toggle on Write, COH = Clear on Handshake)

#define XMLP_CTRL_ADDR_AP_CTRL      0x000
#define XMLP_CTRL_ADDR_GIE          0x004
#define XMLP_CTRL_ADDR_IER          0x008
#define XMLP_CTRL_ADDR_ISR          0x00c
#define XMLP_CTRL_ADDR_AP_RETURN    0x010
#define XMLP_CTRL_BITS_AP_RETURN    32
#define XMLP_CTRL_ADDR_OP_DATA      0x018
#define XMLP_CTRL_BITS_OP_DATA      32
#define XMLP_CTRL_ADDR_N_DATA       0x020
#define XMLP_CTRL_BITS_N_DATA       32
#define XMLP_CTRL_ADDR_WEIGHTS_BASE 0x080
#define XMLP_CTRL_ADDR_WEIGHTS_HIGH 0x0ff
#define XMLP_CTRL_WIDTH_WEIGHTS     32
#define XMLP_CTRL_DEPTH_WEIGHTS     19
#define XMLP_CTRL_ADDR_OUTPUTS_BASE 0x100
#define XMLP_CTRL_ADDR_OUTPUTS_HIGH 0x1ff
#define XMLP_CTRL_WIDTH_OUTPUTS     32
#define XMLP_CTRL_DEPTH_OUTPUTS     64
#define XMLP_CTRL_ADDR_INPUTS_BASE  0x800
#define XMLP_CTRL_ADDR_INPUTS_HIGH  0xfff
#define XMLP_CTRL_WIDTH_INPUTS      32
#define XMLP_CTRL_DEPTH_INPUTS      448

