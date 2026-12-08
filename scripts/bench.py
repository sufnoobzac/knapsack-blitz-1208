#!/usr/bin/env python3
"""Frozen benchmark: median CPU user time per workload (resource.getrusage)."""
from __future__ import annotations

import os
import random
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def gen_p1_like(rng: random.Random) -> bytes:
    lines = ["20"]
    for _ in range(20):
        n = rng.randint(80, 120)
        W = rng.randint(500, 800)
        lines.append(f"{n} {W}")
        for _ in range(n):
            w = rng.randint(1, W // 2)
            v = rng.randint(0, 10**6)
            lines.append(f"{w} {v}")
    return ("\n".join(lines) + "\n").encode()


def gen_w60_n20k(rng: random.Random) -> bytes:
    n = 20000
    W = 60
    lines = ["1", f"{n} {W}"]
    for _ in range(n):
        w = rng.randint(1, 60)
        v = rng.randint(0, 10**9)
        lines.append(f"{w} {v}")
    return ("\n".join(lines) + "\n").encode()


def gen_big_fit(rng: random.Random) -> bytes:
    n = 15000
    lines = ["1"]
    weights = [rng.randint(1, 10**6) for _ in range(n)]
    values = [rng.randint(0, 10**9) for _ in range(n)]
    W = sum(weights)
    lines.append(f"{n} {W}")
    for w, v in zip(weights, values, strict=False):
        lines.append(f"{w} {v}")
    return ("\n".join(lines) + "\n").encode()


def gen_capacity_hard(rng: random.Random) -> bytes:
    lines = ["1"]
    n = 20000
    W = 4000
    lines.append(f"{n} {W}")
    for i in range(n):
        if i < 250:
            w = 4000
        else:
            w = rng.randint(4001, 10**12)
        v = rng.randint(0, 10**9)
        lines.append(f"{w} {v}")
    return ("\n".join(lines) + "\n").encode()


def gen_mitm(rng: random.Random) -> bytes:
    n = 28
    weights = [rng.randint(10**11, 10**12) for _ in range(n)]
    values = [rng.randint(10**8, 10**9) for _ in range(n)]
    sw = sum(weights)
    W = rng.randint(int(0.4 * sw), int(0.6 * sw))
    lines = ["1", f"{n} {W}"]
    for w, v in zip(weights, values, strict=False):
        lines.append(f"{w} {v}")
    return ("\n".join(lines) + "\n").encode()


def gen_value_dp(rng: random.Random) -> bytes:
    n = 500
    values = [rng.randint(1, 4) for _ in range(n)]
    weights = [rng.randint(10**9, 10**12) for _ in range(n)]
    sw = sum(weights)
    W = sw * 3 // 10
    lines = ["1", f"{n} {W}"]
    for w, v in zip(weights, values, strict=False):
        lines.append(f"{w} {v}")
    return ("\n".join(lines) + "\n").encode()


def gen_many_small(rng: random.Random) -> bytes:
    t = 1500
    lines = [str(t)]
    for _ in range(t):
        n = rng.randint(1, 12)
        W = rng.randint(0, 60)
        lines.append(f"{n} {W}")
        for _ in range(n):
            lines.append(f"{rng.randint(1, 40)} {rng.randint(0, 100)}")
    return ("\n".join(lines) + "\n").encode()


def load_example(name: str) -> bytes:
    return (ROOT / "examples" / "input" / f"{name}.in").read_bytes()


WORKLOADS = [
    ("p1_practice_file", lambda rng: load_example("p1-practice")),
    ("p1_practice_shape", gen_p1_like),
    ("n20k_W60", gen_w60_n20k),
    ("n15k_all_fit", gen_big_fit),
    ("n20k_W4000_sparse", gen_capacity_hard),
    ("mitm_n28", gen_mitm),
    ("value_dp_n500", gen_value_dp),
    ("t1500_small", gen_many_small),
]


def run_once(payload: bytes, inp_id: str = "bench") -> float:
    with tempfile.TemporaryDirectory() as td:
        inp = Path(td) / "in"
        out = Path(td) / "out"
        inp.mkdir()
        out.mkdir()
        (inp / f"{inp_id}.in").write_bytes(payload)
        env = os.environ.copy()
        env["MAKEFUN_INPUT_DIR"] = str(inp)
        env["MAKEFUN_OUTPUT_DIR"] = str(out)
        cmd = [sys.executable, "-P", "-s", str(ROOT / "main.py")]
        t0 = time.perf_counter()
        subprocess.run(cmd, check=True, env=env, capture_output=True)
        return time.perf_counter() - t0


def bench_workload(name: str, gen, rng: random.Random, runs: int = 7) -> float:
    payload = gen(rng)
    times = [run_once(payload) for _ in range(runs)]
    return statistics.median(times)


def main() -> int:
    rng = random.Random(20261208)
    print("benchmark_harness frozen_seed=20261208 runs=7 median_wall_seconds_subprocess")
    total = 0.0
    for name, gen in WORKLOADS:
        med = bench_workload(name, gen, rng)
        total += med
        print(f"  {name}: {med:.4f}")
    print(f"  TOTAL_median_sum: {total:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())