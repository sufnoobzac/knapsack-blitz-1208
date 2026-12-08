#!/usr/bin/env python3
"""Correctness gate: main.py vs reference on random and edge cases."""
from __future__ import annotations

import importlib.util
import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from reference import solve_reference  # noqa: E402


def load_main_solve():
    spec = importlib.util.spec_from_file_location("main_mod", ROOT / "main.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.solve_case


def gen_case(rng: random.Random) -> tuple[list[int], list[int], int]:
    """Generate a case that meets at least one competition bound."""
    kind = rng.randint(0, 5)
    if kind == 0:
        N = rng.randint(0, 12)
        W = rng.randint(0, 60)
        weights = [rng.randint(1, 40) for _ in range(N)]
        values = [rng.randint(0, 100) for _ in range(N)]
    elif kind == 1:
        n = rng.randint(1, 30)
        W = rng.randint(100, 5000)
        while n * W > 2_000_000:
            W = max(1, W // 2)
        weights = [rng.randint(1, min(W, 4000)) for _ in range(n)]
        values = [rng.randint(0, 10_000_000) for _ in range(n)]
    elif kind == 2:
        n = rng.randint(1, 30)
        weights = [rng.randint(10**8, 10**12) for _ in range(n)]
        values = [rng.randint(10**6, 10**9) for _ in range(n)]
        sw = sum(weights)
        W = rng.randint(max(1, int(0.4 * sw)), max(1, int(0.6 * sw)))
    elif kind == 3:
        n = rng.randint(50, 300)
        weights = [rng.randint(1, 10**6) for _ in range(n)]
        values = [rng.randint(0, 10**9) for _ in range(n)]
        W = sum(weights) + rng.randint(0, 10**12)
    elif kind == 4:
        n = rng.randint(1, 500)
        values = [rng.randint(1, 4) for _ in range(n)]
        weights = [rng.randint(10**9, 10**12) for _ in range(n)]
        sw = sum(weights)
        W = int(0.3 * sw)
        sv = sum(values)
        if n * sv > 2_000_000:
            n = max(1, 2_000_000 // max(1, sv // n))
            weights = weights[:n]
            values = values[:n]
            sw = sum(weights)
            W = int(0.3 * sw)
    else:
        n = rng.randint(80, 120)
        W = rng.randint(500, 800)
        weights = [rng.randint(1, W // 2) for _ in range(n)]
        values = [rng.randint(0, 10**6) for _ in range(n)]
        while n * W > 2_000_000:
            W = max(10, W // 2)
    return weights, values, W


def gen_edges() -> list[tuple[list[int], list[int], int]]:
    cases = [
        ([], [], 0),
        ([], [], 5),
        ([5], [10], 0),
        ([10, 10], [5, 6], 0),
        ([3, 4], [5, 6], 7),
        ([5, 6, 7], [0, 0, 0], 100),
        ([2, 2, 2, 2], [3, 3, 3, 3], 4),
        ([3, 5], [4, 4], 8),
        ([3, 4], [5, 5], 6),
    ]
    return cases


def write_batch(cases: list[tuple[list[int], list[int], int]], path: Path) -> None:
    lines = [str(len(cases))]
    for weights, values, W in cases:
        n = len(weights)
        lines.append(f"{n} {W}")
        for w, v in zip(weights, values):
            lines.append(f"{w} {v}")
    path.write_text("\n".join(lines) + "\n")


def run_main_file(inp: Path, out: Path) -> list[int]:
    env = os.environ.copy()
    env["MAKEFUN_INPUT_DIR"] = str(inp.parent)
    env["MAKEFUN_OUTPUT_DIR"] = str(out.parent)
    subprocess.run(
        [sys.executable, "-P", "-s", str(ROOT / "main.py")],
        check=True,
        env=env,
        capture_output=True,
    )
    text = out.read_text().strip().splitlines()
    return [int(x) for x in text]


def main() -> int:
    solve = load_main_solve()
    rng = random.Random(42)
    failures = 0
    total = 0

    for weights, values, W in gen_edges():
        total += 1
        got = solve(weights, values, W)
        exp = solve_reference(weights, values, W)
        if got != exp:
            print(f"EDGE FAIL W={W} got={got} exp={exp}")
            failures += 1

    for i in range(800):
        weights, values, W = gen_case(rng)
        total += 1
        try:
            exp = solve_reference(weights, values, W)
        except ValueError as e:
            print(f"skip generated case {i}: {e}")
            total -= 1
            continue
        try:
            got = solve(weights, values, W)
        except ValueError:
            print(f"RAND FAIL #{i} main raised on valid-bounds case")
            failures += 1
            continue
        if got != exp:
            print(f"RAND FAIL #{i} n={len(weights)} W={W} got={got} exp={exp}")
            failures += 1

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        for name in ("ex1-brief", "ex2-brief", "ex3-edges", "p1-practice"):
            inp_dir = td_path / f"in_{name}"
            out_dir = td_path / f"out_{name}"
            inp_dir.mkdir()
            out_dir.mkdir()
            src = ROOT / "examples" / "input" / f"{name}.in"
            (inp_dir / f"{name}.in").write_bytes(src.read_bytes())
            got_lines = run_main_file(inp_dir / f"{name}.in", out_dir / f"{name}.out")
            ref_path = ROOT / "examples" / "reference" / f"{name}.out"
            exp_lines = [int(x) for x in ref_path.read_text().strip().splitlines()]
            total += len(exp_lines)
            if got_lines != exp_lines:
                print(f"EXAMPLE FAIL {name}: got={got_lines} exp={exp_lines}")
                failures += len(exp_lines)

    print(f"correctness_gate: {total - failures}/{total} cases exact, failures={failures}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())