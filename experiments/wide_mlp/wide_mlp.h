#ifndef WIDE_MLP_H
#define WIDE_MLP_H

#include <stdint.h>

#ifndef WIDE_DEEP
#define WIDE_DEEP 0
#endif
#ifndef WIDE_PIPELINED
#define WIDE_PIPELINED 0
#endif

#if WIDE_DEEP && WIDE_PIPELINED
#define WIDE_PROTOCOL "MLP64DP"
#elif WIDE_DEEP
#define WIDE_PROTOCOL "MLP64DS"
#else
#define WIDE_PROTOCOL "MLP64"
#endif

enum {
    FEATURES = 7,
    HIDDEN = 64,
    HIDDEN_TERMS = FEATURES + 1,
    FIRST_WEIGHTS = HIDDEN * HIDDEN_TERMS,
    SECOND_HIDDEN = 8,
    SECOND_BIAS = FIRST_WEIGHTS,
    SECOND_WEIGHTS = SECOND_BIAS + SECOND_HIDDEN,
    OUTPUT_BIAS = WIDE_DEEP ? SECOND_WEIGHTS + SECOND_HIDDEN * HIDDEN : FIRST_WEIGHTS,
    OUTPUT_TERMS = WIDE_DEEP ? SECOND_HIDDEN : HIDDEN,
    WEIGHT_COUNT = OUTPUT_BIAS + 1 + OUTPUT_TERMS,
    WEIGHT_WORDS = (WEIGHT_COUNT + 3) / 4,
    MAX_BATCH = 64,
    INPUT_WORDS = 2 * MAX_BATCH,
    OUTPUT_WORDS = (MAX_BATCH + 1) / 2,
    THRESHOLD = 128
};

#ifndef WIDE_LANES
#define WIDE_LANES 8
#endif

#if WIDE_LANES != 4 && WIDE_LANES != 8 && WIDE_LANES != 16
#error WIDE_LANES must be 4, 8, or 16
#endif

/* AXI words carry consecutive bytes in increasing bit order. */
static inline uint32_t pack_bytes(const uint8_t *values, unsigned count)
{
    uint32_t word = 0;
    for (unsigned byte = 0; byte < count; ++byte)
        word |= (uint32_t)values[byte] << (8 * byte);
    return word;
}

static inline unsigned sigmoid_index(uint32_t accumulator)
{
    unsigned index = accumulator >> 8;
    return index > 255 ? 255 : index;
}

#endif
