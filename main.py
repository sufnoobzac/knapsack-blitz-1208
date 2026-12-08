"""Exact 0/1 knapsack batch solver for make.fun Knapsack Blitz."""
import os

def _pair_ints(line: bytes) -> tuple[int, int]:
    sp = line.find(32)
    return int(line[:sp]), int(line[sp + 1 :])


def _lane_bits(max_value: int) -> int:
    """Bits per DP lane: value fits in B-1 bits, top bit is guard."""
    need = max(1, max_value.bit_length())
    return max(16, (need + 1 + 7) & ~7)


def _swar_ones(W: int, B: int) -> int:
    return ((1 << ((W + 1) * B)) - 1) // ((1 << B) - 1)


def _swar_lane_max(D: int, S: int, B: int, H: int, LANEMASK: int, VALMASK: int) -> int:
    T = ((D | H) - S) & H
    M = T - (T >> (B - 1))
    return ((D & M) | (S & ~M)) & LANEMASK & VALMASK


def _swar_build(W: int, B: int) -> tuple[int, int, int, list[int], int]:
    ONES = _swar_ones(W, B)
    H = ONES << (B - 1)
    LANEMASK = (1 << ((W + 1) * B)) - 1
    VALMASK = LANEMASK & ~H
    ones_from = [((ONES >> (w * B)) << (w * B)) & LANEMASK for w in range(W + 1)]
    lane_value_mask = (1 << (B - 1)) - 1
    return H, LANEMASK, VALMASK, ones_from, lane_value_mask


def solve_capacity_list(pw: list[int], pv: list[int], W: int) -> int:
    dp = [0] * (W + 1)
    best = 0
    n = len(pw)
    for i in range(n):
        w = pw[i]
        v = pv[i]
        d = dp
        for c in range(W, w - 1, -1):
            nv = d[c - w] + v
            if nv > d[c]:
                d[c] = nv
                if nv > best:
                    best = nv
    return best


def solve_capacity_swar(pw: list[int], pv: list[int], W: int, max_value: int) -> int:
    B = _lane_bits(max_value)
    H, LANEMASK, VALMASK, ones_from, lane_value_mask = _swar_build(W, B)
    D = 0
    for w, v in zip(pw, pv, strict=False):
        S = ((D << (w * B)) + v * ones_from[w]) & LANEMASK
        D = _swar_lane_max(D, S, B, H, LANEMASK, VALMASK)
    return (D >> (W * B)) & lane_value_mask


def _use_capacity_swar(n: int, W: int, max_value: int) -> bool:
    B = _lane_bits(max_value)
    packed_bits = (W + 1) * B
    if packed_bits > 1 << 20:
        return False
    if n * W < 2500 and packed_bits >= 1 << 14:
        return False
    return True


def solve_capacity(
    pw: list[int], pv: list[int], W: int, *, max_value: int | None = None, _alt: bool = False
) -> int:
    n = len(pw)
    if not n:
        return 0
    if n * W > 2_000_000:
        if _alt:
            raise ValueError("capacity DP too large")
        return solve_value(pw, pv, W, _alt=True)
    if max_value is None:
        max_value = sum(pv)
    if _use_capacity_swar(n, W, max_value):
        return solve_capacity_swar(pw, pv, W, max_value)
    return solve_capacity_list(pw, pv, W)


def solve_value(pw: list[int], pv: list[int], W: int, *, _alt: bool = False) -> int:
    if not pw:
        return 0
    total_v = sum(pv)
    if len(pw) * total_v > 2_000_000:
        if _alt:
            raise ValueError("value DP too large")
        return solve_capacity(pw, pv, W, _alt=True)
    INF = W + 1
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    for w, v in zip(pw, pv, strict=False):
        for val in range(total_v, v - 1, -1):
            nw = dp[val - v] + w
            if nw < dp[val]:
                dp[val] = nw
    for val in range(total_v, -1, -1):
        if dp[val] <= W:
            return val
    return 0


def _needs_topk_prune(pw: list[int], W: int) -> bool:
    counts: dict[int, int] = {}
    for w in pw:
        c = counts.get(w, 0) + 1
        if c > W // w:
            return True
        counts[w] = c
    return False


def _prune_topk(pw: list[int], pv: list[int], W: int) -> tuple[list[int], list[int]]:
    from collections import defaultdict

    groups: dict[int, list[int]] = defaultdict(list)
    for w, v in zip(pw, pv, strict=False):
        groups[w].append(v)
    npw: list[int] = []
    npv: list[int] = []
    for w, vs in groups.items():
        k = W // w
        if k <= 0:
            continue
        vs.sort(reverse=True)
        for v in vs[:k]:
            npw.append(w)
            npv.append(v)
    return npw, npv


def _enumerate_half(items: list[tuple[int, int]]) -> list[tuple[int, int]]:
    pairs: list[tuple[int, int]] = [(0, 0)]
    for w, v in items:
        base = len(pairs)
        for i in range(base):
            pw, pv = pairs[i]
            pairs.append((pw + w, pv + v))
    return pairs


def _pareto_pairs(pairs: list[tuple[int, int]]) -> list[tuple[int, int]]:
    pairs.sort()
    out: list[tuple[int, int]] = []
    best_v = -1
    for w, v in pairs:
        if v > best_v:
            out.append((w, v))
            best_v = v
    return out


def solve_bruteforce(pw: list[int], pv: list[int], W: int) -> int:
    n = len(pw)
    best = 0
    for mask in range(1 << n):
        tw = 0
        tv = 0
        for i in range(n):
            if (mask >> i) & 1:
                tw += pw[i]
                if tw > W:
                    break
                tv += pv[i]
        else:
            if tv > best:
                best = tv
    return best


def solve_mitm(pw: list[int], pv: list[int], W: int) -> int:
    import bisect

    n = len(pw)
    if not n:
        return 0
    items = list(zip(pw, pv, strict=False))
    mid = n // 2
    left = _pareto_pairs(_enumerate_half(items[:mid]))
    right = _pareto_pairs(_enumerate_half(items[mid:]))
    rw = [r[0] for r in right]
    pref: list[int] = []
    best_v = 0
    for _, v in right:
        if v > best_v:
            best_v = v
        pref.append(best_v)
    ans = 0
    for lw, lv in left:
        if lw > W:
            continue
        rem = W - lw
        j = bisect.bisect_right(rw, rem) - 1
        if j >= 0:
            s = lv + pref[j]
        else:
            s = lv
        if s > ans:
            ans = s
    return ans


def solve_usable(pw: list[int], pv: list[int], W: int, sw: int, sv: int) -> int:
    n = len(pw)
    if not n:
        return 0
    if sw <= W:
        return sv
    if _needs_topk_prune(pw, W):
        pw, pv = _prune_topk(pw, pv, W)
        n = len(pw)
        if not n:
            return 0
        sw = 0
        sv = 0
        for w, v in zip(pw, pv, strict=False):
            sw += w
            sv += v
        if sw <= W:
            return sv
    if n * W <= 2_000_000:
        return solve_capacity(pw, pv, W, max_value=sv)
    if n * sv <= 2_000_000:
        return solve_value(pw, pv, W)
    if n <= 30:
        return solve_mitm(pw, pv, W)
    if n <= 20:
        return solve_bruteforce(pw, pv, W)
    raise ValueError("case exceeds competition bounds")


def solve_batch(data: bytes) -> list[int]:
    lines = data.splitlines()
    if not lines:
        return []
    t = int(lines[0])
    answers: list[int] = []
    idx = 1
    for _ in range(t):
        n, W = _pair_ints(lines[idx])
        idx += 1
        pw: list[int] = []
        pv: list[int] = []
        sw = 0
        sv = 0
        for _j in range(n):
            w, v = _pair_ints(lines[idx])
            idx += 1
            if v > 0 and w <= W:
                pw.append(w)
                pv.append(v)
                sw += w
                sv += v
        if sw <= W:
            answers.append(sv)
        else:
            answers.append(solve_usable(pw, pv, W, sw, sv))
    return answers


def main() -> None:
    indir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    in_files = [f for f in os.listdir(indir) if f.endswith(".in")]
    if not in_files:
        raise SystemExit("no .in file in input dir")
    in_name = in_files[0]
    out_name = in_name[:-3] + ".out"
    with open(os.path.join(indir, in_name), "rb") as f:
        data = f.read()
    answers = solve_batch(data)
    out = bytearray()
    for i, a in enumerate(answers):
        if i:
            out.append(10)
        out.extend(f"{a}".encode("ascii"))
    out.append(10)
    with open(os.path.join(outdir, out_name), "wb") as f:
        f.write(out)


if __name__ == "__main__":
    main()


def solve_case(weights: list[int], values: list[int], W: int) -> int:
    """API for correctness harness."""
    pw: list[int] = []
    pv: list[int] = []
    sw = 0
    sv = 0
    for w, v in zip(weights, values, strict=False):
        if v > 0 and w <= W:
            pw.append(w)
            pv.append(v)
            sw += w
            sv += v
    return solve_usable(pw, pv, W, sw, sv)