"""Build or simulate the wide MLP on the existing Arty Z7-20 toolchain."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from vectors import HERE, PROTOCOLS, ROOT, write_headers

LANES = (4, 8, 16)
HLS_FILES = ("hls.tcl", "test.cpp", "wide_mlp.h", "soft.h")
VERSION = "2022.1"


def flags(model, lanes):
    return [f"-DWIDE_LANES={lanes}", f"-DWIDE_DEEP={int(model != 'wide')}",
            f"-DWIDE_PIPELINED={int(model == 'deep-pipeline')}"]


def kernel_name(model):
    return "kernel.cpp" if model == "wide" else "deep.cpp"


def run(command, cwd, log, env=None):
    print(f"{log.name} -> {log}", flush=True)
    with log.open("w") as output:
        result = subprocess.run([str(arg) for arg in command], cwd=cwd, env=env,
                                stdout=output, stderr=subprocess.STDOUT)
    if result.returncode:
        tail = "\n".join(log.read_text(errors="replace").splitlines()[-30:])
        raise RuntimeError(f"{command[0]} exited {result.returncode}\n{tail}")


def check(model, lanes, compiler):
    with tempfile.TemporaryDirectory(prefix="wide_mlp_") as temp:
        work = Path(temp)
        write_headers(work, model)
        executable = work / ("wide_test.exe" if os.name == "nt" else "wide_test")
        for lane_count in lanes:
            subprocess.run([compiler, "-std=c++14", "-O2", "-Wall", "-Wextra", "-Werror",
                            "-Wno-unknown-pragmas", "-DWIDE_NATIVE", *flags(model, lane_count),
                            "-I", str(work), "-I", str(HERE),
                            str(HERE / kernel_name(model)), str(HERE / "test.cpp"),
                            "-o", str(executable)], check=True)
            subprocess.run([str(executable)], check=True)


def prepare(work, model):
    for relative in ("build", "release", "results/B0", "source"):
        (work / relative).mkdir(parents=True, exist_ok=True)
    for name in (*HLS_FILES, kernel_name(model)):
        destination = work if name == "hls.tcl" else work / "source"
        shutil.copy2(HERE / name, destination / name)
    for relative in ("vivado/scripts", "vitis/linker"):
        shutil.copytree(ROOT / relative, work / relative, dirs_exist_ok=True)
    (work / "vitis/scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "vitis/scripts/generate_bsp.tcl", work / "vitis/scripts")
    write_headers(work / "source", model)


def hls_identity(work, model, lanes):
    files = [work / "hls.tcl"] + sorted((work / "source").glob("*.h"))
    files.extend(work / "source" / name for name in (kernel_name(model), "test.cpp"))
    return {
        "model": model,
        "lanes": lanes,
        "inputs": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
    }


def build(work, model, lanes, xilinx, stage):
    prepare(work, model)
    artifact = work / "release"
    logs = work / "results"
    stamp = logs / "hls_pass.json"
    identity = hls_identity(work, model, lanes)
    project = work / "build/hls_B0/solution1"
    if stage in ("all", "hls"):
        stamp.unlink(missing_ok=True)
        (artifact / "manifest.json").unlink(missing_ok=True)
        (artifact / "mlp_ip.zip").unlink(missing_ok=True)
        env = dict(os.environ, WIDE_FLAGS=" ".join(flags(model, lanes)), WIDE_KERNEL=kernel_name(model))
        run([xilinx / f"Vitis_HLS/{VERSION}/bin/vitis_hls.bat", "-f", work / "hls.tcl"],
            work, logs / "hls.log", env)
        log = (logs / "hls.log").read_text(errors="replace")
        if "co-simulation finished: PASS" not in log or not (artifact / "mlp_ip.zip").is_file():
            raise RuntimeError(f"HLS C/RTL verification or IP export failed. See {logs / 'hls.log'}")
        stamp.write_text(json.dumps(identity, indent=2), encoding="utf-8")
        print(f"{model}, {lanes} lanes: C simulation, synthesis, RTL co-simulation and IP export PASS",
              flush=True)
    if stage == "hls":
        return
    if (not stamp.is_file() or json.loads(stamp.read_text()) != identity
            or not (project / "impl/ip").is_dir()
            or not (artifact / "mlp_ip.zip").is_file()):
        raise RuntimeError("HLS sources or vectors changed. Run the HLS stage before implementation.")
    shutil.copy2(HERE / "firmware.c", work / "source")
    (artifact / "manifest.json").unlink(missing_ok=True)
    vivado = xilinx / f"Vivado/{VERSION}/bin/vivado.bat"
    run([vivado, "-mode", "batch", "-source", work / "vivado/scripts/build.tcl",
         "-log", logs / "vivado_native.log", "-journal", logs / "vivado.jou"],
        work, logs / "vivado.log")
    if "Successfully created Hardware Platform" not in (logs / "vivado.log").read_text(errors="replace"):
        raise RuntimeError(f"Vivado did not export a hardware platform. See {logs / 'vivado.log'}")
    vitis = xilinx / f"Vitis/{VERSION}"
    run([vitis / "bin/xsct.bat", work / "vitis/scripts/generate_bsp.tcl"],
        work, logs / "bsp.log")
    bsp = work / "build/bsp_native"
    bsp_cpu = bsp / "ps7_cortexa9_0"
    gcc = vitis / "gnu/aarch32/nt/gcc-arm-none-eabi/bin"
    make = vitis / "gnuwin/bin"
    env = dict(os.environ, RDI_PLATFORM="win64", PATH=os.pathsep.join(
        [str(gcc), str(make), os.environ["PATH"]]))
    run([make / "make.exe", "all"], bsp, logs / "make.log", env)
    linker = work / "vitis/linker"
    run([gcc / "arm-none-eabi-gcc.exe", "-mcpu=cortex-a9", "-mfpu=vfpv3",
         "-mfloat-abi=hard", "-O3", "-g", "-std=gnu99", "-Wall", "-Wextra",
         *flags(model, lanes), f"-I{bsp_cpu / 'include'}", f"-T{linker / 'lscript.ld'}",
         f"-specs={linker / 'Xilinx.spec'}", f"-L{bsp_cpu / 'lib'}",
         f"-Wl,-Map={artifact / 'mlp.map'}", "-o", artifact / "mlp.elf",
         work / "source/firmware.c", "-Wl,--start-group,-lxil,-lgcc,-lc,--end-group"],
        work, logs / "gcc.log", env)
    with zipfile.ZipFile(artifact / "mlp.xsa") as package:
        init = next(name for name in package.namelist() if name.endswith("/ps7_init.tcl")
                    or name == "ps7_init.tcl")
        (artifact / "ps7_init.tcl").write_bytes(package.read(init))
    files = ("mlp.bit", "mlp.elf", "mlp.xsa", "mlp.map", "mlp_ip.zip", "ps7_init.tcl")
    manifest = {name: hashlib.sha256((artifact / name).read_bytes()).hexdigest() for name in files}
    (artifact / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"{model}, {lanes} lanes: timing and ARM link PASS. Artifacts: {artifact}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("check", "hls", "hardware", "all"))
    parser.add_argument("--model", choices=PROTOCOLS, default="wide")
    parser.add_argument("--lanes", type=int, nargs="+", choices=LANES)
    parser.add_argument("--compiler", default="g++")
    parser.add_argument("--xilinx", type=Path, default=Path("D:/Xilinx"))
    parser.add_argument("--work-dir", type=Path, default=Path(tempfile.gettempdir()) / "ece481_wide")
    args = parser.parse_args()
    if args.model != "wide" and args.lanes not in (None, [8]):
        parser.error("the deep datapath uses eight channels per group")
    if args.stage == "check":
        check(args.model, args.lanes or (LANES if args.model == "wide" else (8,)), args.compiler)
    else:
        root = args.work_dir.resolve()
        for lanes in args.lanes or (8,):
            name = f"lanes{lanes}" if args.model == "wide" else args.model
            build(root / name, args.model, lanes, args.xilinx.resolve(), args.stage)


if __name__ == "__main__":
    main()
