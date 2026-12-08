#include <cstdio>
#include "soft.h"
#include "test_vectors.h"

int mlp(int op, int n, const uint32_t weights[WEIGHT_WORDS],
        const uint32_t inputs[INPUT_WORDS], uint32_t outputs[OUTPUT_WORDS]);

int main()
{
    uint32_t weights[WEIGHT_WORDS] = {};
    uint32_t inputs[INPUT_WORDS] = {};
    uint32_t outputs[OUTPUT_WORDS] = {};
    if (mlp(1, 1, weights, inputs, outputs) != -3 ||
        mlp(2, 1, weights, inputs, outputs) != -1 ||
        mlp(1, 0, weights, inputs, outputs) != -2 ||
        mlp(1, 65, weights, inputs, outputs) != -2)
        return 1;

    const unsigned cases = sizeof(test_weights) / sizeof(test_weights[0]);
    unsigned comparisons = 0;
    for (unsigned k = 0; k < cases; ++k) {
        for (unsigned i = 0; i < WEIGHT_WORDS; ++i) {
            unsigned count = i + 1 == WEIGHT_WORDS ? WEIGHT_COUNT - 4 * i : 4;
            weights[i] = pack_bytes(test_weights[k] + 4 * i, count);
        }
        if (mlp(0, 0, weights, inputs, outputs) != 0)
            return 2;

        for (unsigned i = 0; i < MAX_BATCH; ++i) {
            inputs[2 * i] = pack_bytes(test_inputs[i], 4);
            inputs[2 * i + 1] = pack_bytes(test_inputs[i] + 4, 3);
        }
        const int lengths[] = {1, 7, 64};
        for (int n : lengths) {
            for (unsigned i = 0; i < OUTPUT_WORDS; ++i)
                outputs[i] = 0xffffffff;
            if (mlp(1, n, weights, inputs, outputs) != 0)
                return 3;
            for (int i = 0; i < n; ++i) {
                uint16_t score = (uint16_t)(outputs[i / 2] >> (16 * (i % 2)));
                unsigned soft = wide_soft(test_inputs[i], test_weights[k]);
                if (score != test_scores[k][i] || soft != test_scores[k][i]) {
                    std::printf("Case %u, batch %d, sample %d: expected %u, FPGA %u, ARM %u\n",
                                k, n, i, (unsigned)test_scores[k][i], (unsigned)score, soft);
                    return 4;
                }
                ++comparisons;
            }
            if (n % 2 && (outputs[n / 2] >> 16) != 0)
                return 5;
#ifdef WIDE_NATIVE
            // Co-simulation initializes AXI output storage independently of the C sentinel.
            if ((n + 1) / 2 < OUTPUT_WORDS && outputs[(n + 1) / 2] != 0xffffffff)
                return 5;
#endif
        }
        inputs[0] = inputs[1] = 0;
        inputs[2] = 0xffffffff;
        inputs[3] = 0x00ffffff;
        if (mlp(1, 2, weights, inputs, outputs) != 0 ||
            outputs[0] != ((uint32_t)test_edge_scores[k][0]
                            | ((uint32_t)test_edge_scores[k][1] << 16)))
            return 6;
        comparisons += 2;
    }
    std::printf("WIDE PASS: %u score checks, %d lanes\n", comparisons, WIDE_LANES);
    return 0;
}
