import argparse
from copy import copy
import csv
from itertools import combinations
from pathlib import Path
import random
from statistics import median
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.fm import FM
from modules.parser import Netlist, parse_netlist


DEFAULT_INPUT = ROOT / "option3_fm/tests/fm/visible/part40.txt"
REPORT_OUTPUT = ROOT / "outputs/report/report_results"


def write_csv(path, headers, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(headers)
        writer.writerows(rows)


def balanced_starts(netlist, count, seed):
    rng = random.Random(seed)
    half = len(netlist.cell_names) // 2
    return [set(rng.sample(range(len(netlist.cell_names)), half)) for _ in range(count)]


def start_fm(netlist, part0):
    initialized = copy(netlist)
    initialized.init_part0 = part0
    fm = FM(initialized)
    fm.set_partition(initialized, use_init=True)
    return fm


def plot_first_pass(fm, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    cuts, keep = fm.run_pass()
    write_csv(output / "moves.csv", ["moves", "cut", "kept_prefix"],
              ((i, cut, i == keep) for i, cut in enumerate(cuts)))

    fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
    ax.plot(range(len(cuts)), cuts, ".-", color="#355575", label="Tentative cut")
    ax.scatter([keep], [cuts[keep]], s=80, color="#ba471b", zorder=3,
               label=f"Keep first {keep} moves (cut {cuts[keep]})")
    ax.axvline(keep, color="#ba471b", linestyle=":", linewidth=1)
    ax.set(title="First FM pass, start 1", xlabel="Number of moves", ylabel="Cut nets")
    ax.legend()
    fig.savefig(output / "first_pass.png", dpi=200)
    plt.close(fig)

    return cuts[0], keep


def record_passes(fm, initial_cut, output):
    # Pass zero is the initial split. Include the last non-improving pass.
    history = [initial_cut, fm.cutset]
    if fm.cutset < initial_cut:
        history.extend(fm.run())
    write_csv(output / "passes.csv", ["pass", "retained_cut"], enumerate(history))
    return history


def clique_netlist(original):
    graph = Netlist()
    graph.cell_names = original.cell_names.copy()
    for name, pins in zip(original.net_names, original.net_cells):
        for a, b in combinations(pins, 2):
            # Each original net contributes independently, including shared pairs.
            graph.net_cells.append([a, b])
            graph.net_names.append(f"{name}_{a}_{b}")
    return graph


def cut_count(netlist, side):
    return sum(len({side[cell] for cell in pins}) == 2 for pins in netlist.net_cells)


def measure_starts(netlist, starts, csv_path):
    rows = []
    best_cut = float("inf")
    for number, part0 in enumerate(starts, start=1):
        started = perf_counter()
        fm = start_fm(netlist, part0)
        initial_cut = fm.cutset
        history = fm.run()
        seconds = perf_counter() - started
        rows.append((number, initial_cut, fm.cutset, len(history), seconds))
        if fm.cutset < best_cut:
            best_cut = fm.cutset
            best_start = number
            best_side = fm.cell_parts.copy()
    write_csv(csv_path, ["start", "initial_cut", "final_cut", "passes", "seconds"], rows)
    return rows, best_side, best_start


def report_random_starts(netlist, starts, output):
    rows, best_side, best_start = measure_starts(netlist, starts, output / "hypergraph_starts.csv")
    cuts = [row[2] for row in rows]
    seconds = [row[4] for row in rows]
    summary = (
        f"Across {len(starts)} starts, the best, median and worst final cuts were "
        f"{min(cuts)}, {median(cuts):g} and {max(cuts)}. "
        f"Total FM time was {sum(seconds):.6f} s; median time per start was "
        f"{median(seconds):.6f} s. Timing includes FM initialization and refinement."
    )
    return best_side, best_start, summary


def compare_clique(netlist, starts, hyper_side, hyper_start, output):
    graph = clique_netlist(netlist)
    _, graph_side, graph_start = measure_starts(graph, starts, output / "clique_starts.csv")
    write_csv(output / "best_partitions.csv", ["cell", "hypergraph_side", "clique_side"],
              zip(netlist.cell_names, hyper_side, graph_side))
    hyper_cut = cut_count(netlist, hyper_side)
    graph_cut = cut_count(netlist, graph_side)
    return f"""Both models used the same starting splits and kept their lowest native cut.

| Partition | Start | Original cut nets | Crossing clique edges |
|---|---:|---:|---:|
| Hypergraph FM | {hyper_start} | {hyper_cut} | {cut_count(graph, hyper_side)} |
| Clique FM | {graph_start} | {graph_cut} | {cut_count(graph, graph_side)} |

Clique minus hypergraph, measured on original nets: {graph_cut - hyper_cut:+d}.
A net split across both sides contributes one cut net. With a pins on one side
and b on the other, its clique contributes a × b crossing edges. This changes
move gains and can change which partition FM keeps."""


def time_grid_passes(start_count, seed, output):
    """Time a single complete FM pass from each balanced start."""
    cases = ROOT / "tests/fm_tests/fm_tests"
    rows = []
    for name in ("k100_grid10", "k400_grid20", "k600_grid15x40", "k2500_grid50"):
        netlist = parse_netlist(cases / f"{name}.txt")
        times = []
        for number, part0 in enumerate(balanced_starts(netlist, start_count, seed), 1):
            fm = start_fm(netlist, part0)
            before = perf_counter()
            cuts, keep = fm.run_pass()
            elapsed = perf_counter() - before
            times.append(elapsed)
            rows.append((name, fm.n, number, len(cuts) - 1, keep, elapsed))
        print(f"{name}: median {1000 * median(times):.3f} ms per pass ({start_count} starts)")
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "pass_timings.csv",
              ["case", "cells", "start", "moves", "kept_moves", "pass_seconds"], rows)


def main():
    start = 10
    seed = 123
    parser = argparse.ArgumentParser(description="Generate the four FM report measurements.")
    parser.add_argument("input", nargs="?", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--time-passes", action="store_true",
                        help="time one FM pass per start on the four generated grids")
    args = parser.parse_args()
    if args.time_passes:
        time_grid_passes(start, seed, args.output or REPORT_OUTPUT / "grids")
        return
    netlist = parse_netlist(args.input)
    output = args.output or REPORT_OUTPUT / args.input.stem
    output.mkdir(parents=True, exist_ok=True)
    starts = balanced_starts(netlist, start, seed)

    # 1. Plot the cut after every move of one pass and mark the prefix kept.
    fm = start_fm(netlist, starts[0])
    initial_cut, keep = plot_first_pass(fm, output)

    # 2. Continue that run and record each pass until the cut stops improving.
    history = record_passes(fm, initial_cut, output)

    # 3. Measure best, median and worst cut and runtime across the ten starts.
    best_side, best_start, stats = report_random_starts(netlist, starts, output)

    # 4. Partition the clique expansion and score it on the original nets.
    comparison = compare_clique(netlist, starts, best_side, best_start, output)

    summary = f"""# FM report for {args.input.name}

Random seed: {seed}. Starts: {start}.

## 1. One pass
Keep the first {keep} moves of start 1.

![Cut after every move](first_pass.png)

## 2. Cut after each pass
Starting at pass zero: {', '.join(map(str, history))}.

## 3. Random balanced starts
{stats}

## 4. Clique expansion
{comparison}
"""
    (output / "summary.md").write_text(summary, encoding="utf-8")
    print(f"Report written to {output / 'summary.md'}")


if __name__ == "__main__":
    main()
