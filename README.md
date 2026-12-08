[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/sufnoobzac/knapsack-blitz-1208/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/sufnoobzac/knapsack-blitz-1208/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

# Knapsack Blitz

Exact 0/1 knapsack batch solver for [make.fun's Knapsack Blitz bounty](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313). Python 3.13, standard library only.

## Approach

Each case picks an exact algorithm from the competition bounds (usable item count `n`, capacity `W`, total usable value `V`):

| Regime | Condition | Method |
|--------|-----------|--------|
| All fit | total usable weight ≤ `W` | Sum usable values |
| Capacity DP | `n × W` ≤ 2,000,000 | 1D max-value DP over capacity |
| Value DP | `n × V` ≤ 2,000,000 | 1D min-weight DP over total value |
| Meet in the middle | `n` ≤ 30 | Enumerate halves, merge by weight |

Input is read from `MAKEFUN_INPUT_DIR` (default `/input`): the single `*.in` file in that directory. Output goes to `MAKEFUN_OUTPUT_DIR` (default `/output`) as `<id>.out`.

## Local testing

```sh
mkdir -p /tmp/in /tmp/out
cp examples/input/p1-practice.in /tmp/in/
MAKEFUN_INPUT_DIR=/tmp/in MAKEFUN_OUTPUT_DIR=/tmp/out python3 -P -s main.py
diff /tmp/out/p1-practice.out examples/reference/p1-practice.out
python3 scripts/check.py    # random + edge correctness gate
python3 scripts/bench.py    # frozen local timing harness
```