#include "wide_mlp.h"
#include "sigmoid_table.h"

enum { GROUPS = HIDDEN / WIDE_LANES };

int mlp(int op, int n, const uint32_t weights[WEIGHT_WORDS],
        const uint32_t inputs[INPUT_WORDS], uint32_t outputs[OUTPUT_WORDS])
{
#pragma HLS INTERFACE s_axilite port=return bundle=CTRL
#pragma HLS INTERFACE s_axilite port=op bundle=CTRL
#pragma HLS INTERFACE s_axilite port=n bundle=CTRL
#pragma HLS INTERFACE s_axilite port=weights bundle=CTRL
#pragma HLS INTERFACE s_axilite port=inputs bundle=CTRL
#pragma HLS INTERFACE s_axilite port=outputs bundle=CTRL
    static uint8_t hidden[GROUPS][WIDE_LANES][HIDDEN_TERMS];
    static uint8_t linear[GROUPS][WIDE_LANES];
    static uint8_t bias;
    static bool loaded = false;
    static const uint8_t sigmoid[WIDE_LANES][256] = {
        WIDE_SIGMOID, WIDE_SIGMOID, WIDE_SIGMOID, WIDE_SIGMOID,
#if WIDE_LANES >= 8
        WIDE_SIGMOID, WIDE_SIGMOID, WIDE_SIGMOID, WIDE_SIGMOID,
#endif
#if WIDE_LANES == 16
        WIDE_SIGMOID, WIDE_SIGMOID, WIDE_SIGMOID, WIDE_SIGMOID,
        WIDE_SIGMOID, WIDE_SIGMOID, WIDE_SIGMOID, WIDE_SIGMOID,
#endif
    };
#pragma HLS ARRAY_PARTITION variable=hidden complete dim=2
#pragma HLS ARRAY_PARTITION variable=hidden complete dim=3
#pragma HLS ARRAY_PARTITION variable=linear complete dim=2
#pragma HLS ARRAY_PARTITION variable=sigmoid complete dim=1

    if (op == 0) {
        for (unsigned neuron = 0; neuron < HIDDEN; ++neuron) {
            unsigned group = neuron / WIDE_LANES;
            unsigned lane = neuron % WIDE_LANES;
            for (unsigned word = 0; word < 2; ++word) {
                uint32_t packed = weights[2 * neuron + word];
                for (unsigned b = 0; b < 4; ++b) {
#pragma HLS UNROLL
                    hidden[group][lane][word * 4 + b] = (uint8_t)(packed >> (8 * b));
                }
            }
        }
        /* Bias is the first byte after hidden weights; read each AXI word once. */
        uint32_t packed = weights[OUTPUT_BIAS / 4];
        bias = (uint8_t)packed;
        for (unsigned neuron = 0; neuron < HIDDEN; ++neuron) {
            unsigned index = OUTPUT_BIAS + 1 + neuron;
            if (index % 4 == 0)
                packed = weights[index / 4];
            linear[neuron / WIDE_LANES][neuron % WIDE_LANES] =
                (uint8_t)(packed >> (8 * (index % 4)));
        }
        loaded = true;
        return 0;
    }
    if (op != 1) return -1;
    if (n < 1 || n > MAX_BATCH) return -2;
    if (!loaded) return -3;

    uint32_t packed_scores = 0;
    for (int sample = 0; sample < n; ++sample) {
#pragma HLS LOOP_TRIPCOUNT min=1 max=64
        const uint32_t first = inputs[2 * sample];
        const uint32_t second = inputs[2 * sample + 1];
        uint8_t x[FEATURES] = {
            (uint8_t)first, (uint8_t)(first >> 8),
            (uint8_t)(first >> 16), (uint8_t)(first >> 24),
            (uint8_t)second, (uint8_t)(second >> 8), (uint8_t)(second >> 16)
        };
#pragma HLS ARRAY_PARTITION variable=x complete
        uint32_t output = (uint32_t)bias << 8;
        for (unsigned group = 0; group < GROUPS; ++group) {
#pragma HLS PIPELINE II=1
            uint16_t partial[WIDE_LANES];
#pragma HLS ARRAY_PARTITION variable=partial complete
            for (unsigned lane = 0; lane < WIDE_LANES; ++lane) {
#pragma HLS UNROLL
                uint32_t sum = (uint32_t)hidden[group][lane][0] << 8;
                for (unsigned i = 0; i < FEATURES; ++i) {
#pragma HLS UNROLL
                    uint16_t product = (uint16_t)((uint32_t)x[i] * hidden[group][lane][i + 1]);
                    sum += product;
                }
                partial[lane] = (uint16_t)((uint32_t)sigmoid[lane][sigmoid_index(sum)]
                                           * linear[group][lane]);
            }
            uint32_t group_sum = 0;
            for (unsigned lane = 0; lane < WIDE_LANES; ++lane) {
#pragma HLS UNROLL
                group_sum += partial[lane];
            }
            output += group_sum;
        }
        /* Even using 255 for every activation, the score is at most 16511. */
        uint32_t score = output >> 8;
        if (sample % 2 == 0)
            packed_scores = score;
        else
            packed_scores |= score << 16;
        if (sample % 2 == 1 || sample == n - 1)
            outputs[sample / 2] = packed_scores;
    }
    return 0;
}
