# Shortest Path Blitz: Fastest Solver Wins

[![make.fun](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/chimu1234/makefun-shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/chimu1234/makefun-shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

An exact shortest-path solver in Python 3.13 (standard library only), built
for speed. Entry for the
[make.fun bounty](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
($2 pool, 3 paid places, $0 entry fee, entries close 2026-12-13 07:00 Beijing).

## How it runs

`main.py` reads one test case from `/input/<id>.in` and writes answers to
`/output/<id>.out`. Input: first line `N M Q`, then `M` lines `u v w` (a
directed edge `u -> v` of weight `w`, `0 <= w <= 10^12`), then `Q` lines
`s t` (a query). Output: one line per query, in order — the least total
weight of a directed path from `s` to `t` as an exact integer, or `-1` if
`t` is unreachable. Standard input is closed and standard output is not read.

## Solver

Dijkstra, shaped by the kit's bounds (N ≤ 25,000, M ≤ 60,000, Q ≤ 50,000,
reach ≤ 160,000, answers past 2^53 so all arithmetic is exact integer):

- Queries are grouped by source and duplicate `(s, t)` pairs are answered
  once — one search per distinct source, never one per query.
- Each search stops the moment every distinct target asked from that source
  is settled; it never searches past the last target.
- The distance array is allocated once; only touched nodes are reset, so
  many sources do not each pay for a fresh list of N entries.
- Self-loops are dropped while reading (weights are ≥ 0, so they can never
  improve a path), and an edgeless test is answered directly.
- The priority queue is picked per test from benchmarked shapes: Dial
  buckets keyed by distance for small weights (max ≤ 64, the many-ties
  shape), `(distance, node)` packed into one integer heap key for dense
  large-weight graphs with few sources, and plain tuple heap entries
  otherwise (many sources, sparse chains, small distances).

## Benchmarks (local, Python 3.12; grader runs Python 3.13)

Solver time only, excluding interpreter startup (the null-entry control
subtracts startup from the graded CPU time):

| Input | Size | Solver time |
|---|---|---|
| ex1-brief | 4 nodes | 0.01 ms |
| ex2-edges | 93 nodes | 0.12 ms |
| ex3-single | 1 node | 0.00 ms |
| p1-practice | 13,003 nodes, 27,207 edges, 10,000 queries | 72 ms |
| synthetic many-ties (weights 0–2) | 12,345 nodes, 35,249 edges | 63 ms |
| synthetic road grid | 11,990 nodes, 27,313 edges | 51 ms |
| synthetic fan-out | 21,003 nodes, 37,000 edges | 67 ms |

Correctness: all 4 kit examples match their references byte-for-byte; 362
random instances (small weights, dense large weights, sparse, zero-weight
cycles, self-loops, parallel edges, edgeless) cross-checked against an
independent Bellman-Ford reference with 0 mismatches; a double run is
byte-identical; a run from a read-only copy of the repo exits 0 with
matching output.

## Files

- `main.py` — the solver (entrypoint)
- `LICENSE` — MIT
- `.makefun/owner.json` — entry owner wallet
