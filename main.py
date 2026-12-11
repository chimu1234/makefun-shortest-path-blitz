#!/usr/bin/env python3
"""Shortest Path Blitz -- exact solver (Python 3.13, standard library only).

Reads one test case from /input/<id>.in and writes answers to
/output/<id>.out. Standard input is closed and standard output is not read.

Input:  first line "N M Q", then M lines "u v w" (a directed edge u -> v of
        weight w, 0 <= w <= 10^12), then Q lines "s t" (a query).
Output: Q lines, one per query in input order: the least total weight of a
        directed path from s to t as an exact integer, or -1 if t is
        unreachable from s. s == t answers 0.

Bounds (kit): N <= 25,000, M <= 60,000, Q <= 50,000, and the reach (nodes
reachable from each distinct query source plus edges leaving them, summed
over sources) is at most 160,000. Answers can pass 2^53, so all arithmetic
is exact Python integer arithmetic -- never float.

Strategy, shaped by those bounds:
  * Queries are grouped by source and duplicate (s, t) pairs are answered
    once, so the work is one Dijkstra search per distinct source, not one
    per query (50,000 queries may cover only a handful of pairs).
  * Each search stops as soon as every distinct target asked from that
    source has been settled; it never searches past the last target.
  * The distance array is allocated once and only the nodes a search
    actually touched are reset afterwards, so many sources over a large
    graph do not each pay for a fresh list of N entries.
  * Self-loops are dropped while reading: with weights >= 0 they can never
    improve a path (and s == t is 0 by definition).
  * The priority queue is chosen per test from benchmarked shapes:
    small weights (max <= 64, the many-ties shape) use Dial buckets keyed
    by distance, which avoids a heap operation per relaxation; dense
    large-weight graphs with few sources pack (distance, node) into one
    integer heap key; everything else (many sources, sparse chains,
    small distances) uses plain (distance, node) heap entries.
"""

import heapq
import os
import sys

INF = 1 << 62


def _search_tuple(adj, dist, is_target, s, targets, answers):
    """Dijkstra with (distance, node) heap entries."""
    remaining = len(targets)
    for t in targets:
        is_target[t] = 1
    touched = [s]
    dist[s] = 0
    heap = [(0, s)]
    heappop = heapq.heappop
    heappush = heapq.heappush
    while heap:
        d, u = heappop(heap)
        if d != dist[u]:
            continue
        if is_target[u]:
            is_target[u] = 0
            remaining -= 1
            if remaining == 0:
                break
        for v, w in adj[u]:
            nd = d + w
            dv = dist[v]
            if nd < dv:
                if dv == INF:
                    touched.append(v)
                dist[v] = nd
                heappush(heap, (nd, v))
    _finish(dist, is_target, targets, touched, answers)


def _search_intkey(adj, dist, is_target, s, targets, answers, shift, mask):
    """Dijkstra with (distance, node) packed into one integer heap key."""
    remaining = len(targets)
    for t in targets:
        is_target[t] = 1
    touched = [s]
    dist[s] = 0
    heap = [s]
    heappop = heapq.heappop
    heappush = heapq.heappush
    while heap:
        key = heappop(heap)
        u = key & mask
        d = key >> shift
        if d != dist[u]:
            continue
        if is_target[u]:
            is_target[u] = 0
            remaining -= 1
            if remaining == 0:
                break
        for v, w in adj[u]:
            nd = d + w
            dv = dist[v]
            if nd < dv:
                if dv == INF:
                    touched.append(v)
                dist[v] = nd
                heappush(heap, (nd << shift) | v)
    _finish(dist, is_target, targets, touched, answers)


def _search_dial(adj, dist, is_target, done, s, targets, answers):
    """Dial's algorithm: buckets keyed by distance, heap of bucket keys.

    With small integer weights many nodes share a distance, so one heap
    entry per distinct distance replaces one per relaxation. Zero-weight
    edges push into a fresh bucket for the current distance, which the
    bucket heap then returns next -- order among equal distances does not
    matter. Correct for any non-negative weights; used only when the
    maximum weight is small, where it benchmarked fastest.
    """
    remaining = len(targets)
    for t in targets:
        is_target[t] = 1
    touched = [s]
    dist[s] = 0
    buckets = {0: [s]}
    dheap = [0]
    heappop = heapq.heappop
    heappush = heapq.heappush
    while dheap and remaining:
        cur = heappop(dheap)
        bucket = buckets.pop(cur, None)
        if bucket is None:
            continue
        while bucket:
            u = bucket.pop()
            if dist[u] != cur or done[u]:
                continue
            done[u] = 1
            if is_target[u]:
                is_target[u] = 0
                remaining -= 1
                if remaining == 0:
                    break
            for v, w in adj[u]:
                nd = cur + w
                dv = dist[v]
                if nd < dv:
                    if dv == INF:
                        touched.append(v)
                    dist[v] = nd
                    slot = buckets.get(nd)
                    if slot is None:
                        buckets[nd] = [v]
                        heappush(dheap, nd)
                    else:
                        slot.append(v)
    for v in touched:
        done[v] = 0
    _finish(dist, is_target, targets, touched, answers)


def _finish(dist, is_target, targets, touched, answers):
    for t, idxs in targets.items():
        is_target[t] = 0
        dt = dist[t]
        if dt != INF:
            text = str(dt)
            for i in idxs:
                answers[i] = text
    for v in touched:
        dist[v] = INF


def solve(data):
    """Return the list of answer strings for one input file's bytes."""
    nums = list(map(int, data.split()))
    if not nums:
        return []
    n, m, q = nums[0], nums[1], nums[2]
    answers = ["-1"] * q
    edge_end = 3 + 3 * m

    if m == 0:
        # No edges: only s == t is reachable, at distance 0.
        for i, (s, t) in enumerate(zip(nums[3::2], nums[4::2])):
            if s == t:
                answers[i] = "0"
        return answers

    adj = [[] for _ in range(n)]
    for u, v, w in zip(nums[3:edge_end:3], nums[4:edge_end:3],
                       nums[5:edge_end:3]):
        if u != v:
            adj[u].append((v, w))
    wmax = max(nums[5:edge_end:3])

    # source -> {target: [query indices]}; duplicates share one search slot.
    by_source = {}
    for i, (s, t) in enumerate(zip(nums[edge_end::2], nums[edge_end + 1::2])):
        if s == t:
            answers[i] = "0"
        else:
            targets = by_source.get(s)
            if targets is None:
                by_source[s] = {t: [i]}
            else:
                slot = targets.get(t)
                if slot is None:
                    targets[t] = [i]
                else:
                    slot.append(i)

    dist = [INF] * n
    is_target = bytearray(n)
    if wmax <= 64:
        done = bytearray(n)
        for s, targets in by_source.items():
            _search_dial(adj, dist, is_target, done, s, targets, answers)
    elif len(by_source) <= 20 and m * 10 >= 17 * n and wmax >= 10 ** 6:
        shift = max(1, (n - 1).bit_length())
        mask = (1 << shift) - 1
        for s, targets in by_source.items():
            _search_intkey(adj, dist, is_target, s, targets, answers,
                           shift, mask)
    else:
        for s, targets in by_source.items():
            _search_tuple(adj, dist, is_target, s, targets, answers)
    return answers


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    jobs = []
    if os.path.isdir(in_dir):
        for name in sorted(os.listdir(in_dir)):
            if name.endswith(".in"):
                jobs.append((os.path.join(in_dir, name), name[:-3]))
    if not jobs and len(sys.argv) > 1:
        path = sys.argv[1]
        jobs.append((path, os.path.splitext(os.path.basename(path))[0]))
        if len(sys.argv) > 2:
            out_dir = sys.argv[2]
    if not jobs:
        return 0
    os.makedirs(out_dir, exist_ok=True)
    for in_path, case_id in jobs:
        with open(in_path, "rb") as fh:
            data = fh.read()
        answers = solve(data)
        out_path = os.path.join(out_dir, case_id + ".out")
        with open(out_path, "w", encoding="utf-8") as fh:
            if answers:
                fh.write("\n".join(answers))
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
