#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "xmlp.h"
#include "xil_cache.h"
#include "xparameters.h"
#include "xtime_l.h"
#include "xuartps_hw.h"
#include "soft.h"

static XMlp ip;
static uint8_t weights[WEIGHT_COUNT];
static uint8_t inputs[MAX_BATCH][FEATURES];
static uint16_t scores[MAX_BATCH];
static char line[4 * WEIGHT_COUNT + 3];
static int loaded;

static int get_line(void)
{
    XTime start, now;
    unsigned len = 0;
    int overflow = 0;
    XTime_GetTime(&start);
    do {
        if (XUartPs_IsReceiveData(STDIN_BASEADDRESS)) {
            char c = (char)XUartPs_ReadReg(STDIN_BASEADDRESS, XUARTPS_FIFO_OFFSET);
            if (c == '\n') {
                line[len] = '\0';
                return overflow ? -2 : 0;
            }
            if (c != '\r') {
                if (len < sizeof(line) - 1)
                    line[len++] = c;
                else
                    overflow = 1;
            }
        }
        XTime_GetTime(&now);
    } while (now - start < 5 * COUNTS_PER_SECOND);
    return len ? -2 : -1;
}

static int parse(const char *cursor, unsigned count, int limit, int *ints, uint8_t *bytes)
{
    for (unsigned i = 0; i < count; ++i) {
        char *end;
        errno = 0;
        long value = strtol(cursor, &end, 10);
        if (end == cursor || errno || value < 0 || value > limit)
            return -1;
        if (*end != '\0' && *end != ' ' && *end != '\t')
            return -1;
        if (ints)
            ints[i] = (int)value;
        else
            bytes[i] = (uint8_t)value;
        cursor = end;
    }
    while (*cursor == ' ' || *cursor == '\t')
        ++cursor;
    return *cursor ? -1 : 0;
}

static int wait_ip(XTime start)
{
    XTime now;
    while (!XMlp_IsDone(&ip)) {
        XTime_GetTime(&now);
        if (now - start >= COUNTS_PER_SECOND)
            return -99;
    }
    return (int)XMlp_Get_return(&ip);
}

static int configure_weights(const uint8_t pending[WEIGHT_COUNT])
{
    if (!XMlp_IsIdle(&ip))
        return -99;
    loaded = 0;
    for (unsigned i = 0; i < WEIGHT_WORDS; ++i) {
        unsigned count = i + 1 == WEIGHT_WORDS ? WEIGHT_COUNT - 4 * i : 4;
        XMlp_WriteReg(ip.Ctrl_BaseAddress, XMLP_CTRL_ADDR_WEIGHTS_BASE + 4 * i,
                      pack_bytes(pending + 4 * i, count));
    }
    XMlp_Set_op(&ip, 0);
    XTime start;
    XTime_GetTime(&start);
    XMlp_Start(&ip);
    int rc = wait_ip(start);
    if (rc == 0) {
        memcpy(weights, pending, sizeof(weights));
        loaded = 1;
    }
    return rc;
}

static void run_batch(int mode, int id, int n)
{
    XTime start, end, write_done, kernel_done;
    XTime write_ticks = 0, kernel_ticks = 0, read_ticks = 0;
    XTime_GetTime(&start);
    if (mode == 0) {
        for (int i = 0; i < n; ++i)
            scores[i] = wide_soft(inputs[i], weights);
        XTime_GetTime(&end);
    } else {
        for (int i = 0; i < n; ++i) {
            unsigned offset = XMLP_CTRL_ADDR_INPUTS_BASE + 8 * i;
            XMlp_WriteReg(ip.Ctrl_BaseAddress, offset, pack_bytes(inputs[i], 4));
            XMlp_WriteReg(ip.Ctrl_BaseAddress, offset + 4, pack_bytes(inputs[i] + 4, 3));
        }
        XTime_GetTime(&write_done);
        XMlp_Set_op(&ip, 1);
        XMlp_Set_n(&ip, (unsigned)n);
        XMlp_Start(&ip);
        int rc = wait_ip(write_done);
        XTime_GetTime(&kernel_done);
        if (rc != 0) {
            loaded = 0;
            printf("ERR HW %d\n", rc);
            return;
        }
        for (int i = 0; i < n; i += 2) {
            unsigned offset = XMLP_CTRL_ADDR_OUTPUTS_BASE + 2 * i;
            uint32_t packed = XMlp_ReadReg(ip.Ctrl_BaseAddress, offset);
            scores[i] = (uint16_t)packed;
            if (i + 1 < n)
                scores[i + 1] = (uint16_t)(packed >> 16);
        }
        XTime_GetTime(&end);
        write_ticks = write_done - start;
        kernel_ticks = kernel_done - write_done;
        read_ticks = end - kernel_done;
    }

    for (int i = 0; i < n; ++i)
        printf("Y %d %d %u %d\n", id, i, (unsigned)scores[i], scores[i] >= THRESHOLD);
    printf("T %d %llu %llu %llu %llu\n", id, (unsigned long long)(end - start),
           (unsigned long long)write_ticks, (unsigned long long)kernel_ticks,
           (unsigned long long)read_ticks);
}

int main(void)
{
    Xil_ICacheEnable();
    Xil_DCacheEnable();
    setvbuf(stdout, NULL, _IONBF, 0);
    if (XMlp_Initialize(&ip, XPAR_MLP_0_DEVICE_ID) != XST_SUCCESS)
        return 1;
    if (XMlp_Get_weights_Depth(&ip) != WEIGHT_WORDS ||
        XMlp_Get_inputs_Depth(&ip) != INPUT_WORDS ||
        XMlp_Get_outputs_Depth(&ip) != OUTPUT_WORDS)
        return 2;

    printf("READY " WIDE_PROTOCOL " %d %lu\n", WIDE_LANES, (unsigned long)COUNTS_PER_SECOND);
    for (;;) {
        int rc = get_line();
        if (rc == -1)
            continue;
        if (rc != 0) {
            puts("ERR LINE");
        } else if (strcmp(line, "PING") == 0) {
            printf("PONG " WIDE_PROTOCOL " %d %lu\n", WIDE_LANES, (unsigned long)COUNTS_PER_SECOND);
        } else if (line[0] == 'W' && line[1] == ' ') {
            uint8_t pending[WEIGHT_COUNT];
            if (parse(line + 2, WEIGHT_COUNT, UINT8_MAX, NULL, pending) != 0) {
                puts("ERR WEIGHTS");
                continue;
            }
            rc = configure_weights(pending);
            if (rc)
                printf("ERR HW %d\n", rc);
            else
                puts("OK W");
        } else if (line[0] == 'R' && line[1] == ' ') {
            int args[3];
            if (!loaded || parse(line + 2, 3, INT_MAX, args, NULL) != 0 ||
                args[0] > 1 || args[2] < 1 || args[2] > MAX_BATCH) {
                puts("ERR REQUEST");
                continue;
            }
            puts("OK DATA");
            int bad = 0;
            for (int i = 0; i < args[2]; ++i) {
                if (get_line() != 0) {
                    bad = 1;
                    break;
                }
                if (parse(line, FEATURES, UINT8_MAX, NULL, inputs[i]) != 0)
                    bad = 1;
            }
            if (bad)
                puts("ERR DATA");
            else
                run_batch(args[0], args[1], args[2]);
        } else {
            puts("ERR COMMAND");
        }
    }
}
