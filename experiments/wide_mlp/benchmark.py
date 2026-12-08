"""Verify a programmed MLP board and compare FPGA calls against ARM C."""

import argparse
import csv
import json
import statistics
import sys
import time
from pathlib import Path

from vectors import BENCH_FIXTURES, PROTOCOLS, ROOT, THRESHOLD, fixtures, infer

sys.path.insert(0, str(ROOT))
from host.serial_client import Client

LENGTHS = (1, 7, 64)
TIMERS = ("total", "input_write", "start_wait", "output_read")


class WideClient(Client):
    def connect(self, lanes, model="wide"):
        protocol = PROTOCOLS[model]
        self.send("PING")
        response = self.read().split()
        if response[:2] == ["READY", protocol]:
            response = self.read().split()
        if len(response) != 4 or response[:3] != ["PONG", protocol, str(lanes)]:
            raise RuntimeError(f"Unexpected firmware configuration: {response}")
        hz = int(response[3])
        if hz <= 0:
            raise RuntimeError(f"Invalid ARM timer rate: {hz}")
        return hz

    def run(self, mode, batch, inputs):
        started = time.perf_counter()
        self.send(f"R {mode} {batch} {len(inputs)}")
        self.expect("OK DATA")
        for row in inputs:
            self.send(" ".join(map(str, row)))
        scores = []
        for sample in range(len(inputs)):
            row = self.read().split()
            if len(row) != 5 or row[:3] != ["Y", str(batch), str(sample)]:
                raise RuntimeError(f"Unexpected prediction: {row}")
            scores.append(tuple(map(int, row[3:])))
        row = self.read().split()
        if len(row) != 6 or row[:2] != ["T", str(batch)]:
            raise RuntimeError(f"Unexpected timing record: {row}")
        ticks = list(map(int, row[2:]))
        valid_split = ticks[0] == sum(ticks[1:]) if mode == 1 else ticks[1:] == [0, 0, 0]
        if not valid_split or any(tick < 0 for tick in ticks) or ticks[0] == 0:
            raise RuntimeError(f"Inconsistent timing record: {row}")
        return scores, ticks, time.perf_counter() - started


def checked_run(client, mode, batch, inputs, expected):
    rows, ticks, pc_seconds = client.run(mode, batch, inputs)
    for i, ((score, label), target) in enumerate(zip(rows, expected, strict=True)):
        if (score, label) != (target, int(target >= THRESHOLD)):
            raise RuntimeError(f"Batch {batch}, mode {mode}, sample {i}: "
                               f"expected {target}, received {(score, label)}")
    return ticks, pc_seconds


def measure(client, hz, repeat, writer, model="wide"):
    lut, inputs, cases = fixtures(model)
    summary = {}
    batch = 0
    comparisons = 0
    for name, weights in cases.items():
        client.load(weights)
        expected = [infer(x, weights, lut, model) for x in inputs]
        for mode in (0, 1):
            batch += 1
            checked_run(client, mode, batch, inputs, expected)
            comparisons += len(inputs)
        if name != BENCH_FIXTURES[model]:
            continue
        for n in LENGTHS:
            timings = {"ARM": [], "FPGA": []}
            for mode in (0, 1):
                batch += 1
                checked_run(client, mode, batch, inputs[:n], expected[:n])
                comparisons += n
            for trial in range(repeat):
                start = trial * n % (len(inputs) - n + 1)
                # Alternate which engine runs first.
                for mode in (trial % 2, 1 - trial % 2):
                    batch += 1
                    engine = "ARM" if mode == 0 else "FPGA"
                    ticks, pc_seconds = checked_run(
                        client, mode, batch, inputs[start:start + n], expected[start:start + n])
                    timings[engine].append([*(tick * 1e6 / hz for tick in ticks), pc_seconds * 1e3])
                    writer.writerow([name, n, trial + 1, start, engine, *ticks, pc_seconds])
                    comparisons += n
            medians = {
                engine: dict(zip([*(f"{key}_us" for key in TIMERS), "pc_ms"],
                                 map(statistics.median, zip(*runs)), strict=True))
                for engine, runs in timings.items()
            }
            medians["speedup"] = medians["ARM"]["total_us"] / medians["FPGA"]["total_us"]
            summary[n] = medians
    return comparisons, summary


def bind_manifest(bundle):
    from handoff.verify_release import verify

    verify(bundle)
    return json.loads((bundle / "manifest.json").read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True)
    parser.add_argument("--model", choices=PROTOCOLS, default="wide")
    parser.add_argument("--lanes", type=int, choices=(4, 8, 16), default=8)
    parser.add_argument("--repeat", type=int, default=10)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, help="Verify and record the programmed bundle's hashes")
    parser.add_argument("--require-speedup", action="store_true", help="Require >1x on the 64-sample batch")
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat must be positive")
    if args.model != "wide" and args.lanes != 8:
        parser.error("the deep datapath uses eight channels per group")

    import serial

    manifest = bind_manifest(args.bundle) if args.bundle else None
    args.out.parent.mkdir(parents=True, exist_ok=True)
    report_path = args.out.with_suffix(".summary.json")
    with serial.Serial(args.port, 115200, timeout=8, write_timeout=8) as port:
        port.reset_input_buffer()
        report_path.unlink(missing_ok=True)
        with (args.out.open("w", newline="") as output,
              args.out.with_suffix(".uart.log").open("w") as log):
            client = WideClient(port, log)
            hz = client.connect(args.lanes, args.model)
            writer = csv.writer(output)
            writer.writerow(["fixture", "batch_size", "trial", "first_sample", "engine",
                             *(f"{key}_ticks" for key in TIMERS), "pc_seconds"])
            comparisons, timings = measure(client, hz, args.repeat, writer, args.model)
    summary = {
        "board_measured": True,
        "model": [7, 64, 1] if args.model == "wide" else [7, 64, 8, 1],
        "implementation": args.model,
        "lanes": args.lanes,
        "fixture": BENCH_FIXTURES[args.model],
        "repeats": args.repeat,
        "ticks_per_second": hz,
        "sample_comparisons": comparisons,
        "mismatches": 0,
        "bundle_manifest": manifest,
        "by_batch_size": timings,
    }
    report_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"{comparisons} score/label checks PASS")
    for n, medians in timings.items():
        print(f"{n:2d} samples: ARM {medians['ARM']['total_us']:.3f} us, "
              f"FPGA {medians['FPGA']['total_us']:.3f} us, {medians['speedup']:.2f}x")
    print(report_path)
    return int(args.require_speedup and timings[64]["speedup"] <= 1)


if __name__ == "__main__":
    sys.exit(main())
