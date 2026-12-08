// ==============================================================
// Vitis HLS - High-Level Synthesis from C, C++ and OpenCL v2022.1.2 (64-bit)
// Tool Version Limit: 2022.04
// Copyright 1986-2022 Xilinx, Inc. All Rights Reserved.
// ==============================================================
/***************************** Include Files *********************************/
#include "xmlp.h"

/************************** Function Implementation *************************/
#ifndef __linux__
int XMlp_CfgInitialize(XMlp *InstancePtr, XMlp_Config *ConfigPtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(ConfigPtr != NULL);

    InstancePtr->Ctrl_BaseAddress = ConfigPtr->Ctrl_BaseAddress;
    InstancePtr->IsReady = XIL_COMPONENT_IS_READY;

    return XST_SUCCESS;
}
#endif

void XMlp_Start(XMlp *InstancePtr) {
    u32 Data;

    Xil_AssertVoid(InstancePtr != NULL);
    Xil_AssertVoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    Data = XMlp_ReadReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_AP_CTRL) & 0x80;
    XMlp_WriteReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_AP_CTRL, Data | 0x01);
}

u32 XMlp_IsDone(XMlp *InstancePtr) {
    u32 Data;

    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    Data = XMlp_ReadReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_AP_CTRL);
    return (Data >> 1) & 0x1;
}

u32 XMlp_IsIdle(XMlp *InstancePtr) {
    u32 Data;

    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    Data = XMlp_ReadReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_AP_CTRL);
    return (Data >> 2) & 0x1;
}

u32 XMlp_IsReady(XMlp *InstancePtr) {
    u32 Data;

    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    Data = XMlp_ReadReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_AP_CTRL);
    // check ap_start to see if the pcore is ready for next input
    return !(Data & 0x1);
}

void XMlp_EnableAutoRestart(XMlp *InstancePtr) {
    Xil_AssertVoid(InstancePtr != NULL);
    Xil_AssertVoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    XMlp_WriteReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_AP_CTRL, 0x80);
}

void XMlp_DisableAutoRestart(XMlp *InstancePtr) {
    Xil_AssertVoid(InstancePtr != NULL);
    Xil_AssertVoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    XMlp_WriteReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_AP_CTRL, 0);
}

u32 XMlp_Get_return(XMlp *InstancePtr) {
    u32 Data;

    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    Data = XMlp_ReadReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_AP_RETURN);
    return Data;
}
void XMlp_Set_op(XMlp *InstancePtr, u32 Data) {
    Xil_AssertVoid(InstancePtr != NULL);
    Xil_AssertVoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    XMlp_WriteReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_OP_DATA, Data);
}

u32 XMlp_Get_op(XMlp *InstancePtr) {
    u32 Data;

    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    Data = XMlp_ReadReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_OP_DATA);
    return Data;
}

void XMlp_Set_n(XMlp *InstancePtr, u32 Data) {
    Xil_AssertVoid(InstancePtr != NULL);
    Xil_AssertVoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    XMlp_WriteReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_N_DATA, Data);
}

u32 XMlp_Get_n(XMlp *InstancePtr) {
    u32 Data;

    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    Data = XMlp_ReadReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_N_DATA);
    return Data;
}

u32 XMlp_Get_weights_BaseAddress(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return (InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_WEIGHTS_BASE);
}

u32 XMlp_Get_weights_HighAddress(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return (InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_WEIGHTS_HIGH);
}

u32 XMlp_Get_weights_TotalBytes(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return (XMLP_CTRL_ADDR_WEIGHTS_HIGH - XMLP_CTRL_ADDR_WEIGHTS_BASE + 1);
}

u32 XMlp_Get_weights_BitWidth(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return XMLP_CTRL_WIDTH_WEIGHTS;
}

u32 XMlp_Get_weights_Depth(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return XMLP_CTRL_DEPTH_WEIGHTS;
}

u32 XMlp_Write_weights_Words(XMlp *InstancePtr, int offset, word_type *data, int length) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr -> IsReady == XIL_COMPONENT_IS_READY);

    int i;

    if ((offset + length)*4 > (XMLP_CTRL_ADDR_WEIGHTS_HIGH - XMLP_CTRL_ADDR_WEIGHTS_BASE + 1))
        return 0;

    for (i = 0; i < length; i++) {
        *(int *)(InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_WEIGHTS_BASE + (offset + i)*4) = *(data + i);
    }
    return length;
}

u32 XMlp_Read_weights_Words(XMlp *InstancePtr, int offset, word_type *data, int length) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr -> IsReady == XIL_COMPONENT_IS_READY);

    int i;

    if ((offset + length)*4 > (XMLP_CTRL_ADDR_WEIGHTS_HIGH - XMLP_CTRL_ADDR_WEIGHTS_BASE + 1))
        return 0;

    for (i = 0; i < length; i++) {
        *(data + i) = *(int *)(InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_WEIGHTS_BASE + (offset + i)*4);
    }
    return length;
}

u32 XMlp_Write_weights_Bytes(XMlp *InstancePtr, int offset, char *data, int length) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr -> IsReady == XIL_COMPONENT_IS_READY);

    int i;

    if ((offset + length) > (XMLP_CTRL_ADDR_WEIGHTS_HIGH - XMLP_CTRL_ADDR_WEIGHTS_BASE + 1))
        return 0;

    for (i = 0; i < length; i++) {
        *(char *)(InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_WEIGHTS_BASE + offset + i) = *(data + i);
    }
    return length;
}

u32 XMlp_Read_weights_Bytes(XMlp *InstancePtr, int offset, char *data, int length) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr -> IsReady == XIL_COMPONENT_IS_READY);

    int i;

    if ((offset + length) > (XMLP_CTRL_ADDR_WEIGHTS_HIGH - XMLP_CTRL_ADDR_WEIGHTS_BASE + 1))
        return 0;

    for (i = 0; i < length; i++) {
        *(data + i) = *(char *)(InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_WEIGHTS_BASE + offset + i);
    }
    return length;
}

u32 XMlp_Get_outputs_BaseAddress(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return (InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_OUTPUTS_BASE);
}

u32 XMlp_Get_outputs_HighAddress(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return (InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_OUTPUTS_HIGH);
}

u32 XMlp_Get_outputs_TotalBytes(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return (XMLP_CTRL_ADDR_OUTPUTS_HIGH - XMLP_CTRL_ADDR_OUTPUTS_BASE + 1);
}

u32 XMlp_Get_outputs_BitWidth(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return XMLP_CTRL_WIDTH_OUTPUTS;
}

u32 XMlp_Get_outputs_Depth(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return XMLP_CTRL_DEPTH_OUTPUTS;
}

u32 XMlp_Write_outputs_Words(XMlp *InstancePtr, int offset, word_type *data, int length) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr -> IsReady == XIL_COMPONENT_IS_READY);

    int i;

    if ((offset + length)*4 > (XMLP_CTRL_ADDR_OUTPUTS_HIGH - XMLP_CTRL_ADDR_OUTPUTS_BASE + 1))
        return 0;

    for (i = 0; i < length; i++) {
        *(int *)(InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_OUTPUTS_BASE + (offset + i)*4) = *(data + i);
    }
    return length;
}

u32 XMlp_Read_outputs_Words(XMlp *InstancePtr, int offset, word_type *data, int length) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr -> IsReady == XIL_COMPONENT_IS_READY);

    int i;

    if ((offset + length)*4 > (XMLP_CTRL_ADDR_OUTPUTS_HIGH - XMLP_CTRL_ADDR_OUTPUTS_BASE + 1))
        return 0;

    for (i = 0; i < length; i++) {
        *(data + i) = *(int *)(InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_OUTPUTS_BASE + (offset + i)*4);
    }
    return length;
}

u32 XMlp_Write_outputs_Bytes(XMlp *InstancePtr, int offset, char *data, int length) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr -> IsReady == XIL_COMPONENT_IS_READY);

    int i;

    if ((offset + length) > (XMLP_CTRL_ADDR_OUTPUTS_HIGH - XMLP_CTRL_ADDR_OUTPUTS_BASE + 1))
        return 0;

    for (i = 0; i < length; i++) {
        *(char *)(InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_OUTPUTS_BASE + offset + i) = *(data + i);
    }
    return length;
}

u32 XMlp_Read_outputs_Bytes(XMlp *InstancePtr, int offset, char *data, int length) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr -> IsReady == XIL_COMPONENT_IS_READY);

    int i;

    if ((offset + length) > (XMLP_CTRL_ADDR_OUTPUTS_HIGH - XMLP_CTRL_ADDR_OUTPUTS_BASE + 1))
        return 0;

    for (i = 0; i < length; i++) {
        *(data + i) = *(char *)(InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_OUTPUTS_BASE + offset + i);
    }
    return length;
}

u32 XMlp_Get_inputs_BaseAddress(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return (InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_INPUTS_BASE);
}

u32 XMlp_Get_inputs_HighAddress(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return (InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_INPUTS_HIGH);
}

u32 XMlp_Get_inputs_TotalBytes(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return (XMLP_CTRL_ADDR_INPUTS_HIGH - XMLP_CTRL_ADDR_INPUTS_BASE + 1);
}

u32 XMlp_Get_inputs_BitWidth(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return XMLP_CTRL_WIDTH_INPUTS;
}

u32 XMlp_Get_inputs_Depth(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return XMLP_CTRL_DEPTH_INPUTS;
}

u32 XMlp_Write_inputs_Words(XMlp *InstancePtr, int offset, word_type *data, int length) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr -> IsReady == XIL_COMPONENT_IS_READY);

    int i;

    if ((offset + length)*4 > (XMLP_CTRL_ADDR_INPUTS_HIGH - XMLP_CTRL_ADDR_INPUTS_BASE + 1))
        return 0;

    for (i = 0; i < length; i++) {
        *(int *)(InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_INPUTS_BASE + (offset + i)*4) = *(data + i);
    }
    return length;
}

u32 XMlp_Read_inputs_Words(XMlp *InstancePtr, int offset, word_type *data, int length) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr -> IsReady == XIL_COMPONENT_IS_READY);

    int i;

    if ((offset + length)*4 > (XMLP_CTRL_ADDR_INPUTS_HIGH - XMLP_CTRL_ADDR_INPUTS_BASE + 1))
        return 0;

    for (i = 0; i < length; i++) {
        *(data + i) = *(int *)(InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_INPUTS_BASE + (offset + i)*4);
    }
    return length;
}

u32 XMlp_Write_inputs_Bytes(XMlp *InstancePtr, int offset, char *data, int length) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr -> IsReady == XIL_COMPONENT_IS_READY);

    int i;

    if ((offset + length) > (XMLP_CTRL_ADDR_INPUTS_HIGH - XMLP_CTRL_ADDR_INPUTS_BASE + 1))
        return 0;

    for (i = 0; i < length; i++) {
        *(char *)(InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_INPUTS_BASE + offset + i) = *(data + i);
    }
    return length;
}

u32 XMlp_Read_inputs_Bytes(XMlp *InstancePtr, int offset, char *data, int length) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr -> IsReady == XIL_COMPONENT_IS_READY);

    int i;

    if ((offset + length) > (XMLP_CTRL_ADDR_INPUTS_HIGH - XMLP_CTRL_ADDR_INPUTS_BASE + 1))
        return 0;

    for (i = 0; i < length; i++) {
        *(data + i) = *(char *)(InstancePtr->Ctrl_BaseAddress + XMLP_CTRL_ADDR_INPUTS_BASE + offset + i);
    }
    return length;
}

void XMlp_InterruptGlobalEnable(XMlp *InstancePtr) {
    Xil_AssertVoid(InstancePtr != NULL);
    Xil_AssertVoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    XMlp_WriteReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_GIE, 1);
}

void XMlp_InterruptGlobalDisable(XMlp *InstancePtr) {
    Xil_AssertVoid(InstancePtr != NULL);
    Xil_AssertVoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    XMlp_WriteReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_GIE, 0);
}

void XMlp_InterruptEnable(XMlp *InstancePtr, u32 Mask) {
    u32 Register;

    Xil_AssertVoid(InstancePtr != NULL);
    Xil_AssertVoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    Register =  XMlp_ReadReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_IER);
    XMlp_WriteReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_IER, Register | Mask);
}

void XMlp_InterruptDisable(XMlp *InstancePtr, u32 Mask) {
    u32 Register;

    Xil_AssertVoid(InstancePtr != NULL);
    Xil_AssertVoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    Register =  XMlp_ReadReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_IER);
    XMlp_WriteReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_IER, Register & (~Mask));
}

void XMlp_InterruptClear(XMlp *InstancePtr, u32 Mask) {
    Xil_AssertVoid(InstancePtr != NULL);
    Xil_AssertVoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    //XMlp_WriteReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_ISR, Mask);
}

u32 XMlp_InterruptGetEnabled(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    return XMlp_ReadReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_IER);
}

u32 XMlp_InterruptGetStatus(XMlp *InstancePtr) {
    Xil_AssertNonvoid(InstancePtr != NULL);
    Xil_AssertNonvoid(InstancePtr->IsReady == XIL_COMPONENT_IS_READY);

    // Current Interrupt Clear Behavior is Clear on Read(COR).
    return XMlp_ReadReg(InstancePtr->Ctrl_BaseAddress, XMLP_CTRL_ADDR_ISR);
}

