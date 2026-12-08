#ifndef WIDE_MLP_SOFT_H
#define WIDE_MLP_SOFT_H

#include "wide_mlp.h"
#include "sigmoid_table.h"

#if WIDE_DEEP
static inline uint8_t deep_activation(const uint8_t *x, const uint8_t *weights,
                                      uint8_t bias, unsigned count)
{
    static const uint8_t sigmoid[256] = WIDE_SIGMOID;
    uint32_t sum = (uint32_t)bias << 8;
    for (unsigned i = 0; i < count; ++i)
        sum += (uint32_t)x[i] * weights[i];
    return sigmoid[sigmoid_index(sum)];
}

static inline uint16_t wide_soft(const uint8_t x[FEATURES],
                                 const uint8_t weights[WEIGHT_COUNT])
{
    uint8_t hidden[HIDDEN];
    for (unsigned neuron = 0; neuron < HIDDEN; ++neuron) {
        const uint8_t *w = weights + neuron * HIDDEN_TERMS;
        hidden[neuron] = deep_activation(x, w + 1, w[0], FEATURES);
    }
    uint32_t output = (uint32_t)weights[OUTPUT_BIAS] << 8;
    for (unsigned neuron = 0; neuron < SECOND_HIDDEN; ++neuron) {
        uint8_t activation = deep_activation(hidden, weights + SECOND_WEIGHTS + neuron * HIDDEN,
                                             weights[SECOND_BIAS + neuron], HIDDEN);
        output += (uint32_t)activation * weights[OUTPUT_BIAS + 1 + neuron];
    }
    return (uint16_t)(output >> 8);
}
#else
static inline uint16_t wide_soft(const uint8_t x[FEATURES],
                                 const uint8_t weights[WEIGHT_COUNT])
{
    static const uint8_t sigmoid[256] = WIDE_SIGMOID;
    uint32_t output = (uint32_t)weights[OUTPUT_BIAS] << 8;
    for (unsigned neuron = 0; neuron < HIDDEN; ++neuron) {
        const uint8_t *w = weights + neuron * HIDDEN_TERMS;
        uint32_t sum = (uint32_t)w[0] << 8;
        for (unsigned i = 0; i < FEATURES; ++i)
            sum += (uint32_t)x[i] * w[i + 1];
        output += (uint32_t)sigmoid[sigmoid_index(sum)]
                  * weights[OUTPUT_BIAS + 1 + neuron];
    }
    return (uint16_t)(output >> 8);
}
#endif

#endif
