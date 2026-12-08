"""Deterministic fixtures and an integer oracle for the 64-neuron experiment."""

import csv
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STARTER = ROOT / "Ref" / "Starter"
FEATURES = 7
HIDDEN = 64
TERMS = FEATURES + 1
OUTPUT_BIAS = HIDDEN * TERMS
WEIGHT_COUNT = OUTPUT_BIAS + 1 + HIDDEN
THRESHOLD = 128
SECOND_HIDDEN = 8
SECOND_WEIGHTS = OUTPUT_BIAS + SECOND_HIDDEN
DEEP_OUTPUT_BIAS = SECOND_WEIGHTS + SECOND_HIDDEN * HIDDEN
PROTOCOLS = {"wide": "MLP64", "deep-serial": "MLP64DS", "deep-pipeline": "MLP64DP"}
BENCH_FIXTURES = {"wide": "dense_64", "deep-serial": "dense_64_8", "deep-pipeline": "dense_64_8"}


def read_csv(name):
    with (STARTER / name).open(newline="") as f:
        return [[int(value) for value in row] for row in csv.reader(f)]


def flatten(rows):
    return [value for row in rows for value in row]


def activated_dot(inputs, weights, bias, lut):
    accum = 256 * bias + sum(a * b for a, b in zip(inputs, weights, strict=True))
    return lut[min(255, accum // 256)]


def infer(x, weights, lut, model="wide"):
    rows = (weights[i:i + TERMS] for i in range(0, OUTPUT_BIAS, TERMS))
    hidden = [activated_dot(x, row, bias, lut) for bias, *row in rows]
    output_bias = OUTPUT_BIAS
    if model != "wide":
        biases = weights[OUTPUT_BIAS:SECOND_WEIGHTS]
        rows = (weights[i:i + HIDDEN] for i in range(SECOND_WEIGHTS, DEEP_OUTPUT_BIAS, HIDDEN))
        hidden = [activated_dot(hidden, row, bias, lut)
                  for bias, row in zip(biases, rows, strict=True)]
        output_bias = DEEP_OUTPUT_BIAS
    output = sum(a * b for a, b in zip(hidden, weights[output_bias + 1:], strict=True))
    return weights[output_bias] + output // 256


def fixtures(model="wide"):
    lut = flatten(read_csv("sigmoid.csv"))
    inputs = read_csv("X.csv")
    if model != "wide":
        rng = random.Random(48108)
        dense = [rng.randrange(1, 49) for _ in range(OUTPUT_BIAS)]
        dense += [rng.randrange(1, 49) for _ in range(SECOND_HIDDEN)]
        dense += [rng.randrange(1, 10) for _ in range(SECOND_HIDDEN * HIDDEN)]
        dense += [rng.randrange(1, 256) for _ in range(SECOND_HIDDEN + 1)]
        equal = [0] * len(dense)
        equal[-SECOND_HIDDEN - 1] = THRESHOLD
        return lut, inputs, {
            BENCH_FIXTURES[model]: dense,
            "max_weights": [255] * len(dense),
            "zero_weights": [0] * len(dense),
            "threshold_equality": equal,
            "reordered_dense": list(reversed(dense)),
        }
    labels = flatten(read_csv("labels.csv"))
    old_hidden = read_csv("w_hid.csv")
    output_bias, *old_output = flatten(read_csv("w_out.csv"))

    # Embed the instructor's two neurons; the extra output weights are zero.
    original = flatten(zip(*old_hidden, strict=True))
    embedded = original + [0] * (OUTPUT_BIAS - len(original))
    embedded += [output_bias, *old_output] + [0] * (HIDDEN - len(old_output))
    assert [int(infer(x, embedded, lut) >= THRESHOLD) for x in inputs] == labels

    rng = random.Random(481)
    dense = [rng.randrange(1, 49) for _ in range(OUTPUT_BIAS)]
    dense += [rng.randrange(1, 256) for _ in range(HIDDEN + 1)]
    equal = [0] * WEIGHT_COUNT
    equal[OUTPUT_BIAS] = THRESHOLD
    cases = {
        "embedded_starter": embedded,
        "dense_64": dense,
        "max_weights": [255] * WEIGHT_COUNT,
        "zero_weights": [0] * WEIGHT_COUNT,
        "threshold_equality": equal,
    }
    return lut, inputs, cases


def initializer(values):
    return "{" + ", ".join(
        str(v) if isinstance(v, int) else initializer(v) for v in values
    ) + "}"


def write_headers(directory, model="wide"):
    lut, inputs, cases = fixtures(model)
    edges = [[0] * FEATURES, [255] * FEATURES]
    assert len(lut) == 256 and all(0 <= item <= 255 for item in lut)
    assert len(inputs) == 64 and all(len(x) == FEATURES for x in inputs)
    weight_count = WEIGHT_COUNT if model == "wide" else DEEP_OUTPUT_BIAS + 1 + SECOND_HIDDEN
    assert all(len(w) == weight_count for w in cases.values())
    (directory / "sigmoid_table.h").write_text(
        "#pragma once\n#define WIDE_SIGMOID " + initializer(lut) + "\n", encoding="ascii"
    )
    data = [
        ("uint8_t", "test_inputs[MAX_BATCH][FEATURES]", inputs),
        ("uint8_t", "test_weights[][WEIGHT_COUNT]", cases.values()),
        ("uint16_t", "test_scores[][MAX_BATCH]", [
            [infer(x, w, lut, model) for x in inputs] for w in cases.values()
        ]),
        ("uint16_t", "test_edge_scores[][2]", [
            [infer(x, w, lut, model) for x in edges] for w in cases.values()
        ]),
    ]
    (directory / "test_vectors.h").write_text(
        "#pragma once\n#include \"wide_mlp.h\"\n" + "".join(
            f"static const {kind} {name} = {initializer(values)};\n"
            for kind, name, values in data
        ), encoding="ascii"
    )
