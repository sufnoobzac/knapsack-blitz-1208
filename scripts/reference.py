"""Trusted reference solvers for correctness checking (not used in production)."""
from __future__ import annotations


def solve_bruteforce(weights: list[int], values: list[int], W: int) -> int:
    n = len(weights)
    best = 0
    for mask in range(1 << n):
        tw = tv = 0
        for i in range(n):
            if mask >> i & 1:
                tw += weights[i]
                tv += values[i]
                if tw > W:
                    break
        else:
            if tv > best:
                best = tv
    return best


def prune_items(weights: list[int], values: list[int]) -> tuple[list[int], list[int]]:
    pw, pv = [], []
    for w, v in zip(weights, values, strict=False):
        if v > 0:
            pw.append(w)
            pv.append(v)
    return pw, pv


def usable(weights: list[int], values: list[int], W: int) -> tuple[list[int], list[int]]:
    pw, pv = [], []
    for w, v in zip(weights, values):
        if w <= W:
            pw.append(w)
            pv.append(v)
    pw, pv = prune_items(pw, pv)
    return pw, pv


def solve_all_fit(sw: int, sv: int, W: int) -> int | None:
    if sw <= W:
        return sv
    return None


def solve_capacity(weights: list[int], values: list[int], W: int) -> int:
    pw = [w for w in weights if w <= W]
    pv = [v for w, v in zip(weights, values, strict=False) if w <= W]
    pw, pv = prune_items(pw, pv)
    dp = [0] * (W + 1)
    for w, v in zip(pw, pv):
        for c in range(W, w - 1, -1):
            nv = dp[c - w] + v
            if nv > dp[c]:
                dp[c] = nv
    return max(dp)


def solve_value(weights: list[int], values: list[int], W: int) -> int:
    pw, pv = usable(weights, values, W)
    if not pw:
        return 0
    total_v = sum(pv)
    INF = W + 1
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    for w, v in zip(pw, pv):
        for val in range(total_v, v - 1, -1):
            nw = dp[val - v] + w
            if nw < dp[val]:
                dp[val] = nw
    for val in range(total_v, -1, -1):
        if dp[val] <= W:
            return val
    return 0


def _enumerate_half(items: list[tuple[int, int]]) -> list[tuple[int, int]]:
    pairs: list[tuple[int, int]] = [(0, 0)]
    for w, v in items:
        ext = [(pw + w, pv + v) for pw, pv in pairs]
        pairs.extend(ext)
    return pairs


def solve_mitm(weights: list[int], values: list[int], W: int) -> int:
    items = [(w, v) for w, v in zip(weights, values) if w <= W]
    if not items:
        return 0
    mid = len(items) // 2
    left = _enumerate_half(items[:mid])
    right = _enumerate_half(items[mid:])
    right.sort(key=lambda x: x[0])
    m = len(right)
    pref_max = [0] * m
    best_v = 0
    for i, (_, v) in enumerate(right):
        best_v = max(best_v, v)
        pref_max[i] = best_v
    ans = 0
    import bisect

    rw = [right[i][0] for i in range(m)]
    for lw, lv in left:
        if lw > W:
            continue
        rem = W - lw
        j = bisect.bisect_right(rw, rem) - 1
        if j >= 0:
            ans = max(ans, lv + pref_max[j])
        else:
            ans = max(ans, lv)
    return ans


def solve_reference(weights: list[int], values: list[int], W: int) -> int:
    """Pick a slow trusted method by bounds (mirrors grader logic)."""
    pw, pv = usable(weights, values, W)
    n = len(pw)
    if n == 0:
        return 0
    sw = sum(pw)
    sv = sum(pv)
    if sw <= W:
        return sv
    if n * W <= 2_000_000:
        return solve_capacity(pw, pv, W)
    if n * sv <= 2_000_000:
        return solve_value(pw, pv, W)
    if n <= 30:
        return solve_mitm(pw, pv, W)
    if n <= 20:
        return solve_bruteforce(pw, pv, W)
    raise ValueError(f"no method for n={n} W={W} sw={sw} sv={sv}")