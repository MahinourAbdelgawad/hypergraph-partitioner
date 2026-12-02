#!/usr/bin/env python3
"""Generate FM partitioner test netlists + reference-bound proxies.

Usage: python3 gen_tests.py [outdir]     (default: fm_tests)

Bound types (all are UPPER bounds on the optimal balanced cut, i.e. a legal
partition we can exhibit, so a good solver should reach them or beat them):
  brute   exact optimum by exhaustive search (n <= 16)
  planted best whole-cluster assignment of a planted-cluster netlist
  repair  planted assignment that broke balance, then greedily repaired
  known   analytic optimum/upper bound (chain, ring, grid, ...)
  none    unstructured random netlist: no bound, just check legality and
          compare against your own multi-start best
allowed = bound + max(1, floor(0.15 * bound))   (the handout's tolerance)
"""
import json, os, random, sys

def lims(n):
    return (4 * n) // 10, (6 * n + 9) // 10      # floor(0.4n), ceil(0.6n)

def balanced(sz, n):
    lo, hi = lims(n)
    return lo <= sz <= hi and lo <= n - sz <= hi

def cut_of(nets, side):
    return sum(1 for net in nets if len({side[c] for c in net}) > 1)

# ---------------------------------------------------------------- names
def make_names(n, style, rng):
    if style == "c":
        names = ["c%d" % i for i in range(n)]
    elif style == "num":                       # "1","10","100","2" ... string order trap
        names = [str(i + 1) for i in range(n)]
    elif style == "hex":
        s = set()
        while len(s) < n:
            s.add("x%04x" % rng.randrange(65536))
        names = list(s)
    elif style == "mixed":                     # case / underscore / digit mix
        pre = ["U", "u", "a_", "Z", "cell", "_g", "B"]
        names = ["%s%d" % (pre[i % len(pre)], i) for i in range(n)]
    elif style == "inst":                      # hierarchical looking
        names = ["top/u%d/r%d" % (i // 7, i % 7) for i in range(n)]
    else:
        raise ValueError(style)
    rng.shuffle(names)                         # names carry no structure
    return names

# ---------------------------------------------------------------- bounds
def brute_opt(n, nets):
    masks = []
    for net in nets:
        m = 0
        for c in net:
            m |= 1 << c
        masks.append(m)
    best = None
    for mask in range(1 << max(n - 1, 0)):     # cell n-1 fixed to side 1 (symmetry)
        k = bin(mask).count("1")
        if not balanced(k, n):
            continue
        c = 0
        for m in masks:
            x = mask & m
            if x and x != m:
                c += 1
        if best is None or c < best:
            best = c
    return best

def repair(n, nets, side):
    lo, hi = lims(n)
    side = side[:]
    while True:
        s1 = sum(side)
        if lo <= s1 <= hi and lo <= n - s1 <= hi:
            return cut_of(nets, side)
        big = 1 if s1 > hi else 0
        best = None
        for c in range(n):
            if side[c] != big:
                continue
            side[c] ^= 1
            v = cut_of(nets, side)
            side[c] ^= 1
            if best is None or v < best[0]:
                best = (v, c)
        side[best[1]] ^= 1

def cluster_bound(sizes, members, nets, rng):
    n = sum(sizes)
    k = len(sizes)
    cl = {}
    for ci, mem in enumerate(members):
        for c in mem:
            cl[c] = ci
    cnets = {}
    for net in nets:
        s = frozenset(cl[c] for c in net)
        if len(s) > 1:
            cnets[s] = cnets.get(s, 0) + 1
    if 2 ** k <= 4096:
        subsets = range(1 << (k - 1))
    else:
        subsets = [rng.getrandbits(k) for _ in range(20000)]
    best = None
    for sub in subsets:
        sel = {i for i in range(k) if sub >> i & 1}
        sz = sum(sizes[i] for i in sel)
        if not balanced(sz, n):
            continue
        c = sum(w for s, w in cnets.items() if 0 < len(s & sel) < len(s))
        if best is None or c < best:
            best = c
    if best is not None:
        return best, "planted"
    # nothing balanced at cluster granularity: take best-cut split, repair it
    cand = None
    for sub in range(1, 1 << (k - 1)) if k <= 12 else []:
        sel = {i for i in range(k) if sub >> i & 1}
        c = sum(w for s, w in cnets.items() if 0 < len(s & sel) < len(s))
        if cand is None or c < cand[0]:
            cand = (c, sel)
    if cand is None or n > 300:                  # repair is O(n^2 * pins): small cases only
        return None, "none"
    side = [1 if cl[c] in cand[1] else 0 for c in range(n)]
    return repair(n, nets, side), "repair"

# ---------------------------------------------------------------- writers
CASES = []

def emit(name, n, nets, names, bound, kind, note, rng, fmt="plain"):
    """nets: list of lists of cell indices. names: index -> string."""
    cells = list(range(n))
    rng.shuffle(cells)
    nets = [rng.sample(net, len(net)) for net in nets]
    order = list(range(len(nets)))
    rng.shuffle(order)
    nnames = ["n%d" % i for i in range(len(nets))]
    lines = []
    if fmt == "stress":
        lines += ["# format stress: comments, blank lines, tabs, odd spacing", ""]
    lines.append(".cells " + " ".join(names[c] for c in cells))
    for i in order:
        pins = " ".join(names[c] for c in nets[i])
        if fmt == "stress":
            lines.append("  .net\t%s   %s   # net %d" % (nnames[i], pins.replace(" ", "\t"), i))
            if i % 3 == 0:
                lines.append("")
        else:
            lines.append(".net %s %s" % (nnames[i], pins))
    CASES.append((name, "\n".join(lines) + "\n", dict(
        n=n, nets=len(nets), bound=bound, kind=kind, note=note,
        allowed=None if bound is None else bound + max(1, int(0.15 * bound)))))

def small_exact(name, n, nets, note, seed, style="c", fmt="plain"):
    rng = random.Random(seed)
    emit(name, n, nets, make_names(n, style, rng),
         brute_opt(n, nets), "brute", note, rng, fmt)

def clusters(name, sizes, note, seed, density=1.5, inter=5, maxpin=5,
             inter_maxpin=None, style="c"):
    rng = random.Random(seed)
    n = sum(sizes)
    members, p = [], 0
    for s in sizes:
        members.append(list(range(p, p + s)))
        p += s
    nets = []
    for mem in members:
        order = mem[:]
        rng.shuffle(order)
        for a, b in zip(order, order[1:]):
            nets.append([a, b])                  # keeps cluster connected
        for _ in range(round(len(mem) * density)):
            k = min(len(mem), rng.randint(2, maxpin))
            if k >= 2:
                nets.append(rng.sample(mem, k))
    imp = inter_maxpin or maxpin
    if len(sizes) >= 2:
        for _ in range(inter):
            a, b = rng.sample(range(len(sizes)), 2)
            k = rng.randint(2, imp)
            ka = rng.randint(1, k - 1)
            pa = rng.sample(members[a], min(ka, len(members[a])))
            pb = rng.sample(members[b], min(k - ka, len(members[b])))
            nets.append(pa + pb)
    bound, kind = cluster_bound(sizes, members, nets, rng)
    emit(name, n, nets, make_names(n, style, rng), bound, kind, note, rng)

def random_net(name, n, ratio, maxpin, note, seed, style="c", heavy=False):
    rng = random.Random(seed)
    nets = []
    for _ in range(int(n * ratio)):
        if heavy and rng.random() < 0.1:
            k = rng.randint(maxpin // 2, maxpin)
        else:
            k = rng.randint(2, min(4, maxpin))
        nets.append(rng.sample(range(n), min(k, n)))
    emit(name, n, nets, make_names(n, style, rng), None, "none", note, rng)

# ---------------------------------------------------------------- the suite
def build():
    # ---- tiny / degenerate (exact optimum by brute force)
    small_exact("t01_one_cell", 1, [], "n=1, no nets; range [0,1]", 1)
    small_exact("t02_two_cells", 2, [[0, 1]], "n=2: range [0,2], all on one side is legal (cut 0)", 2)
    small_exact("t03_three_cells", 3, [[0, 1], [1, 2]], "n=3 range [1,2]", 3)
    small_exact("t04_four_giant", 4, [[0, 1, 2, 3]], "n=4 range [1,3], one 4-pin net -> cut 1", 4)
    small_exact("t05_no_nets", 8, [], "cells only, no nets -> cut 0", 5)
    small_exact("t06_giant_net", 12, [list(range(12))], "single net on every cell -> cut 1", 6)
    small_exact("t07_single_pin", 10, [[i] for i in range(10)] + [[0, 1], [5, 6, 7]],
                "1-pin nets are never cut", 7)
    small_exact("t08_isolated", 14, [[0, 1, 2], [2, 3], [3, 4, 5], [5, 6]],
                "cells 7..13 on no net at all", 8)
    small_exact("t09_two_cliques", 16,
                [[i, j] for i in range(8) for j in range(i + 1, 8)] +
                [[i, j] for i in range(8, 16) for j in range(i + 1, 16)] + [[3, 11]],
                "two 8-cliques + one bridge; optimum 1", 9)
    small_exact("t10_dup_nets", 10, [[0, 1, 2]] * 3 + [[2, 3]] * 2 + [[4, 5, 6, 7], [7, 8, 9], [0, 9]],
                "duplicate parallel nets (same pins, different names) count separately", 10)
    small_exact("t11_hyper_vs_graph", 9, [[0, 1, 2], [3, 4, 5], [6, 7, 8], [0, 3, 6], [1, 4, 7], [2, 5, 8]],
                "3-pin nets: graph-edge counting gives the wrong cut", 11)
    small_exact("t12_format_stress", 12,
                [[0, 1], [1, 2, 3], [3, 4], [4, 5, 6], [6, 7], [7, 8, 9], [9, 10], [10, 11], [0, 11]],
                "comments, blank lines, tabs, indented directives", 12, fmt="stress")
    for i, n in enumerate([5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16]):
        r = random.Random(100 + n)
        nets = [r.sample(range(n), r.randint(2, min(4, n))) for _ in range(int(n * 1.4))]
        small_exact("s%02d_random_n%d" % (n, n), n, nets, "random small netlist, exact optimum", 200 + n,
                    style=["c", "num", "hex", "mixed"][i % 4])

    # ---- hidden-style sizes (16 / 55 / 200)
    clusters("h16_planted", [8, 8], "16 cells, 2 clusters", 301, inter=3, maxpin=4)
    clusters("h16_three", [6, 5, 5], "16 cells, 3 clusters", 302, inter=4, maxpin=4, style="mixed")
    clusters("h30_four", [8, 8, 7, 7], "30 cells, 4 clusters", 303, inter=8, maxpin=5)
    clusters("h55_balanced", [28, 27], "55 cells, natural split is balanced", 304, inter=5, maxpin=5, style="hex")
    clusters("h55_unbal_3", [19, 19, 17], "55 cells, NO whole-cluster split is balanced", 305, inter=8, maxpin=5)
    clusters("h55_unbal_skew", [40, 15], "55 cells, natural 40/15 split breaks balance (range 22..33)",
             306, inter=4, maxpin=5, style="num")
    clusters("h55_unbal_extreme", [48, 7], "55 cells, 48/7 natural split", 307, inter=3, maxpin=5)
    clusters("h200_two", [100, 100], "200 cells, nets up to 6 pins", 308, inter=8, maxpin=6)
    clusters("h200_noisy", [100, 100], "200 cells, many crossing nets -> harder", 309, inter=45, maxpin=6, style="mixed")
    clusters("h200_k8", [25] * 8, "200 cells, 8 clusters (pick 4)", 310, inter=40, maxpin=6)
    clusters("h200_unbal", [140, 60], "200 cells, 140/60 natural split", 311, inter=10, maxpin=6)
    clusters("h200_unbal_4", [70, 70, 30, 30], "200 cells, uneven clusters", 312, inter=30, maxpin=6)

    # ---- structure that is easy to fool FM
    clusters("d100_disjoint", [10] * 10, "10 disconnected components -> cut 0 reachable", 320, inter=0, maxpin=4)
    clusters("d210_disjoint_7", [30] * 7, "7 equal disconnected components (3|4 split)", 321, inter=0, maxpin=5)
    clusters("d100_one_bridge", [50, 50], "two halves joined by exactly 1 net", 322, inter=1, maxpin=5)
    clusters("d120_many_tiny", [3] * 40, "40 tiny clusters, sparse", 323, inter=60, maxpin=4, density=0.5)
    clusters("d200_bignets", [100, 100], "intra and crossing nets up to 12 pins", 324,
             inter=20, maxpin=12, inter_maxpin=12, density=1.0)
    clusters("d200_hub_clusters", [20] * 10, "10 clusters of 20, heavy cross traffic", 325, inter=150, maxpin=5)

    # ---- unstructured
    random_net("r100_random", 100, 1.2, 4, "unstructured, no known bound", 401, style="hex")
    random_net("r200_random", 200, 1.3, 6, "unstructured, nets up to 6", 402, style="inst")
    random_net("r200_graph_only", 200, 1.5, 2, "only 2-pin nets (pure graph)", 403)
    random_net("r200_heavy", 200, 1.0, 20, "10% of nets have 10..20 pins", 404, heavy=True, style="mixed")
    random_net("r500_random", 500, 1.3, 6, "unstructured 500 cells", 405, style="num")
    random_net("r1000_random", 1000, 1.2, 5, "unstructured 1000 cells", 406)

    # ---- known-optimum structures
    for nm, n, k in (("k100_chain", 100, 1), ("k200_chain", 200, 1), ("k1000_chain", 1000, 1)):
        rng = random.Random(500 + n)
        emit(nm, n, [[i, i + 1] for i in range(n - 1)], make_names(n, "c", rng), 1, "known",
             "path of 2-pin nets; optimum 1", rng)
    rng = random.Random(510)
    emit("k200_ring", 200, [[i, (i + 1) % 200] for i in range(200)], make_names(200, "hex", rng),
         2, "known", "ring of 2-pin nets; optimum 2", rng)
    rng = random.Random(511)
    emit("k200_ring_hyper", 200, [[i, (i + 1) % 200, (i + 2) % 200] for i in range(200)],
         make_names(200, "c", rng), None, "none", "ring of overlapping 3-pin nets (no bound)", rng)

    def grid(name, r, c, style, seed):
        rng = random.Random(seed)
        nets = []
        for i in range(r):
            for j in range(c):
                if j + 1 < c:
                    nets.append([i * c + j, i * c + j + 1])
                if i + 1 < r:
                    nets.append([i * c + j, (i + 1) * c + j])
        # balanced cut along the shorter dimension is always available
        emit(name, r * c, nets, make_names(r * c, style, rng), min(r, c), "known",
             "%dx%d grid of 2-pin nets; cut <= %d" % (r, c, min(r, c)), rng)
    grid("k100_grid10", 10, 10, "c", 520)
    grid("k400_grid20", 20, 20, "mixed", 521)
    grid("k600_grid15x40", 15, 40, "hex", 522)
    grid("k2500_grid50", 50, 50, "c", 523)

    rng = random.Random(530)
    n = 200
    emit("k200_chain_plus_hub", n, [[i, i + 1] for i in range(n - 1)] + [list(range(n))],
         make_names(n, "c", rng), 2, "known", "path + one net on every cell; optimum 2", rng)
    rng = random.Random(531)
    n = 100
    emit("k100_star_nets", n, [[0] + list(range(1 + 9 * i, 10 + 9 * i)) for i in range(11)] +
         [[i, i + 1] for i in range(1, n - 1)], make_names(n, "num", rng), None, "none",
         "cell 0 is a hub in many 10-pin nets", rng)

    # ---- scale / time stress (120 s limit per run)
    clusters("z500_k2", [250, 250], "500 cells", 601, inter=15, maxpin=5, density=1.3)
    clusters("z500_k10", [50] * 10, "500 cells, 10 clusters", 602, inter=80, maxpin=6)
    clusters("z1000_k2", [500, 500], "1000 cells", 603, inter=25, maxpin=5, density=1.3)
    clusters("z1000_k20", [50] * 20, "1000 cells, 20 clusters", 604, inter=200, maxpin=6)
    clusters("z2000_k4", [500] * 4, "2000 cells", 605, inter=120, maxpin=6, density=1.3)
    clusters("z5000_k2", [2500, 2500], "5000 cells: time stress", 606, inter=60, maxpin=6, density=1.2)
    clusters("z5000_unbal", [3500, 1500], "5000 cells, natural split unbalanced", 607, inter=40, maxpin=6, density=1.2)

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "fm_tests"
    os.makedirs(out, exist_ok=True)
    build()
    meta = {}
    for name, text, info in CASES:
        with open(os.path.join(out, name + ".txt"), "w") as f:
            f.write(text)
        meta[name] = info
    with open(os.path.join(out, "bounds.json"), "w") as f:
        json.dump(meta, f, indent=1, sort_keys=True)
    print("wrote %d cases to %s/" % (len(CASES), out))

if __name__ == "__main__":
    main()
