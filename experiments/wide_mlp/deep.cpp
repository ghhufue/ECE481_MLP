#include "wide_mlp.h"
#include "sigmoid_table.h"

#if WIDE_PIPELINED
#ifdef WIDE_NATIVE
#include <queue>
template <typename T>
class Stream {
    std::queue<T> fifo;

public:
    void write(T value) { fifo.push(value); }
    T read()
    {
        T value = fifo.front();
        fifo.pop();
        return value;
    }
};
#else
#include <hls_stream.h>
template <typename T> using Stream = hls::stream<T>;
#endif
#endif

static_assert(WIDE_DEEP && WIDE_LANES == 8, "The deep datapath uses eight channels per group");
enum { LANES = WIDE_LANES, GROUPS = HIDDEN / LANES };

static uint8_t first_weights[GROUPS][LANES][HIDDEN_TERMS];
static uint8_t second_bias[SECOND_HIDDEN];
static uint8_t second_weights[SECOND_HIDDEN][GROUPS][LANES];
static uint8_t output_weights[SECOND_HIDDEN + 1];

static void load_weights(const uint32_t weights[WEIGHT_WORDS])
{
    for (unsigned group = 0; group < GROUPS; ++group) {
        for (unsigned lane = 0; lane < LANES; ++lane) {
            for (unsigned word = 0; word < 2; ++word) {
                uint32_t packed = weights[(group * LANES + lane) * 2 + word];
                for (unsigned byte = 0; byte < 4; ++byte) {
#pragma HLS UNROLL
                    first_weights[group][lane][word * 4 + byte] = (uint8_t)(packed >> (8 * byte));
                }
            }
        }
    }
    for (unsigned offset = 0; offset < SECOND_HIDDEN; offset += 4) {
        uint32_t packed = weights[(SECOND_BIAS + offset) / 4];
        for (unsigned byte = 0; byte < 4; ++byte) {
#pragma HLS UNROLL
            second_bias[offset + byte] = (uint8_t)(packed >> (8 * byte));
        }
    }
    for (unsigned neuron = 0; neuron < SECOND_HIDDEN; ++neuron) {
        for (unsigned group = 0; group < GROUPS; ++group) {
            for (unsigned word = 0; word < LANES / 4; ++word) {
                unsigned offset = SECOND_WEIGHTS + neuron * HIDDEN + group * LANES + word * 4;
                uint32_t packed = weights[offset / 4];
                for (unsigned byte = 0; byte < 4; ++byte) {
#pragma HLS UNROLL
                    second_weights[neuron][group][word * 4 + byte] = (uint8_t)(packed >> (8 * byte));
                }
            }
        }
    }
    uint32_t packed = 0;
    for (unsigned term = 0; term < SECOND_HIDDEN + 1; ++term) {
        if (term % 4 == 0)
            packed = weights[(OUTPUT_BIAS + term) / 4];
        output_weights[term] = (uint8_t)(packed >> (8 * (term % 4)));
    }
}

static void read_features(const uint32_t inputs[INPUT_WORDS], int sample, uint8_t x[FEATURES])
{
#pragma HLS INLINE
    uint32_t first = inputs[2 * sample];
    uint32_t second = inputs[2 * sample + 1];
    for (unsigned i = 0; i < 4; ++i) {
#pragma HLS UNROLL
        x[i] = (uint8_t)(first >> (8 * i));
    }
    for (unsigned i = 0; i < 3; ++i) {
#pragma HLS UNROLL
        x[i + 4] = (uint8_t)(second >> (8 * i));
    }
}

template <int Layer>
static uint64_t activate(const uint32_t sums[LANES])
{
#pragma HLS INLINE
    // Each layer has its own set of read ports while both stages run.
    static const uint8_t rom[LANES][256] = {
        WIDE_SIGMOID, WIDE_SIGMOID, WIDE_SIGMOID, WIDE_SIGMOID,
        WIDE_SIGMOID, WIDE_SIGMOID, WIDE_SIGMOID, WIDE_SIGMOID,
    };
#pragma HLS ARRAY_PARTITION variable=rom complete dim=1
    uint64_t packed = 0;
    for (unsigned lane = 0; lane < LANES; ++lane) {
#pragma HLS UNROLL
        packed |= (uint64_t)rom[lane][sigmoid_index(sums[lane])] << (8 * lane);
    }
    return packed;
}

static uint64_t first_group(const uint8_t x[FEATURES], unsigned group)
{
#pragma HLS INLINE
    uint32_t sums[LANES];
#pragma HLS ARRAY_PARTITION variable=sums complete
    for (unsigned lane = 0; lane < LANES; ++lane) {
#pragma HLS UNROLL
        uint32_t sum = (uint32_t)first_weights[group][lane][0] << 8;
        for (unsigned feature = 0; feature < FEATURES; ++feature) {
#pragma HLS UNROLL
            sum += (uint32_t)x[feature] * first_weights[group][lane][feature + 1];
        }
        sums[lane] = sum;
    }
    return activate<1>(sums);
}

static void init_second(uint32_t sums[SECOND_HIDDEN])
{
#pragma HLS INLINE
    for (unsigned neuron = 0; neuron < SECOND_HIDDEN; ++neuron) {
#pragma HLS UNROLL
        sums[neuron] = (uint32_t)second_bias[neuron] << 8;
    }
}

static void second_group(uint64_t packed, unsigned group, uint32_t sums[SECOND_HIDDEN])
{
#pragma HLS INLINE
    for (unsigned neuron = 0; neuron < SECOND_HIDDEN; ++neuron) {
#pragma HLS UNROLL
        uint32_t subtotal = 0;
        for (unsigned lane = 0; lane < LANES; ++lane) {
#pragma HLS UNROLL
            uint8_t value = (uint8_t)(packed >> (8 * lane));
            subtotal += (uint32_t)value * second_weights[neuron][group][lane];
        }
        sums[neuron] += subtotal;
    }
}

static void write_score(uint64_t packed, int sample, int n, uint32_t &pair,
                        uint32_t outputs[OUTPUT_WORDS])
{
#pragma HLS INLINE
    uint32_t output = (uint32_t)output_weights[0] << 8;
    for (unsigned neuron = 0; neuron < SECOND_HIDDEN; ++neuron) {
#pragma HLS UNROLL
        uint8_t value = (uint8_t)(packed >> (8 * neuron));
        output += (uint32_t)value * output_weights[neuron + 1];
    }
    uint32_t score = output >> 8;
    pair = (sample % 2) ? pair | (score << 16) : score;
    if (sample % 2 || sample == n - 1)
        outputs[sample / 2] = pair;
}

#if WIDE_PIPELINED
static void first_stage(int n, const uint32_t inputs[INPUT_WORDS], Stream<uint64_t> &out)
{
#pragma HLS INLINE off
    for (int sample = 0; sample < n; ++sample) {
#pragma HLS LOOP_TRIPCOUNT min=1 max=64
        uint8_t x[FEATURES];
#pragma HLS ARRAY_PARTITION variable=x complete
        read_features(inputs, sample, x);
        for (unsigned group = 0; group < GROUPS; ++group) {
#pragma HLS PIPELINE II=1
            out.write(first_group(x, group));
        }
    }
}

static void second_stage(int n, Stream<uint64_t> &in, Stream<uint64_t> &out)
{
#pragma HLS INLINE off
    for (int sample = 0; sample < n; ++sample) {
#pragma HLS LOOP_TRIPCOUNT min=1 max=64
        uint32_t sums[SECOND_HIDDEN];
#pragma HLS ARRAY_PARTITION variable=sums complete
        init_second(sums);
        for (unsigned group = 0; group < GROUPS; ++group) {
#pragma HLS PIPELINE II=1
            second_group(in.read(), group, sums);
        }
        out.write(activate<2>(sums));
    }
}

static void output_stage(int n, Stream<uint64_t> &in, uint32_t outputs[OUTPUT_WORDS])
{
#pragma HLS INLINE off
    uint32_t pair = 0;
    for (int sample = 0; sample < n; ++sample) {
#pragma HLS LOOP_TRIPCOUNT min=1 max=64
#pragma HLS PIPELINE II=1
        write_score(in.read(), sample, n, pair, outputs);
    }
}

static void infer_batch(int n, const uint32_t inputs[INPUT_WORDS], uint32_t outputs[OUTPUT_WORDS])
{
#pragma HLS INLINE off
#pragma HLS DATAFLOW
    Stream<uint64_t> hidden_groups;
    Stream<uint64_t> second_hidden;
#pragma HLS STREAM variable=hidden_groups depth=16
#pragma HLS STREAM variable=second_hidden depth=4
    first_stage(n, inputs, hidden_groups);
    second_stage(n, hidden_groups, second_hidden);
    output_stage(n, second_hidden, outputs);
}
#else
static void infer_batch(int n, const uint32_t inputs[INPUT_WORDS], uint32_t outputs[OUTPUT_WORDS])
{
    uint32_t pair = 0;
    for (int sample = 0; sample < n; ++sample) {
#pragma HLS LOOP_TRIPCOUNT min=1 max=64
        uint8_t x[FEATURES];
        uint64_t groups[GROUPS];
        uint32_t sums[SECOND_HIDDEN];
#pragma HLS ARRAY_PARTITION variable=x complete
#pragma HLS ARRAY_PARTITION variable=sums complete
        read_features(inputs, sample, x);
        for (unsigned group = 0; group < GROUPS; ++group) {
#pragma HLS PIPELINE II=1
            groups[group] = first_group(x, group);
        }
        init_second(sums);
        for (unsigned group = 0; group < GROUPS; ++group) {
#pragma HLS PIPELINE II=1
            second_group(groups[group], group, sums);
        }
        write_score(activate<2>(sums), sample, n, pair, outputs);
    }
}
#endif

int mlp(int op, int n, const uint32_t weights[WEIGHT_WORDS],
        const uint32_t inputs[INPUT_WORDS], uint32_t outputs[OUTPUT_WORDS])
{
#pragma HLS INTERFACE s_axilite port=return bundle=CTRL
#pragma HLS INTERFACE s_axilite port=op bundle=CTRL
#pragma HLS INTERFACE s_axilite port=n bundle=CTRL
#pragma HLS INTERFACE s_axilite port=weights bundle=CTRL
#pragma HLS INTERFACE s_axilite port=inputs bundle=CTRL
#pragma HLS INTERFACE s_axilite port=outputs bundle=CTRL
#pragma HLS ARRAY_PARTITION variable=first_weights complete dim=2
#pragma HLS ARRAY_PARTITION variable=first_weights complete dim=3
#pragma HLS ARRAY_PARTITION variable=second_bias complete
#pragma HLS ARRAY_PARTITION variable=second_weights complete dim=1
#pragma HLS ARRAY_PARTITION variable=second_weights complete dim=3
#pragma HLS ARRAY_PARTITION variable=output_weights complete
    static bool loaded = false;
    if (op == 0) {
        load_weights(weights);
        loaded = true;
        return 0;
    }
    if (op != 1) return -1;
    if (n < 1 || n > MAX_BATCH) return -2;
    if (!loaded) return -3;
    infer_batch(n, inputs, outputs);
    return 0;
}
