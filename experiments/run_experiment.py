import argparse
from contextlib import redirect_stdout
import csv
from importlib.util import module_from_spec, spec_from_file_location
from io import StringIO
import json
from pathlib import Path
import random
import sys
from time import perf_counter


EXPERIMENTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(EXPERIMENTS_DIR.parent))

from modules.parser import parse_netlist, parse_partition
from run import run_part


EXPERIMENTS = {
    "kahypar": EXPERIMENTS_DIR / "kahypar" / "kahypar_wrapper.py",
    "kl": EXPERIMENTS_DIR / "kernighan-lin" / "kernighan_lin.py",
    "improve-init-part": EXPERIMENTS_DIR / "improve-init-part" / "improved_start.py",
}
SUITES = {
    "visible": "option3_fm/tests/fm/visible",
    "fm-tests": "tests/fm_tests/fm_tests",
    "hidden-style": "tests/fm_tests/hidden_style",
}


def load_solver(path):
    spec = spec_from_file_location(path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.partition


def hypergraph_cut(netlist, side):
    return sum(len({side[cell] for cell in pins}) == 2 for pins in netlist.net_cells)


def format_partition(netlist, side):
    lines = [f"CUT {hypergraph_cut(netlist, side)}"]
    for part in (0, 1):
        names = [name for name, assignment in zip(netlist.cell_names, side)
                 if assignment == part]
        lines.append(" ".join([f"PART{part}", *names]))
    return "\n".join(lines) + "\n"


def save_result(path, output, seconds, netlist):
    path.write_text(output, encoding="utf-8")
    side = parse_partition(path, netlist)
    cut = hypergraph_cut(netlist, side)
    if output.splitlines()[0] != f"CUT {cut}":
        raise ValueError(f"Reported cut does not match the partition in {path}")
    return {
        "cut_nets": cut,
        "seconds": seconds,
        "part_sizes": [side.count(0), side.count(1)],
        "partition_file": path.name,
    }


def run_comparison(experiment, solve, input_path, results_dir, seed):
    start = perf_counter()
    netlist = parse_netlist(input_path)
    n = len(netlist.cell_names)
    initial_side = [0] * (n // 2) + [1] * (n - n // 2)
    rng = random.Random(seed)
    rng.shuffle(initial_side)
    if experiment == "kahypar":
        side = solve(netlist, seed=seed)
    elif experiment == "improve-init-part":
        side = solve(netlist, initial_side, rng=rng)
    else:
        side = solve(netlist, initial_side)
    alternative_output = format_partition(netlist, side)
    alternative_seconds = perf_counter() - start

    random.seed(seed)
    fm_output = StringIO()
    start = perf_counter()
    with redirect_stdout(fm_output):
        run_part(input_path)
    fm_seconds = perf_counter() - start

    results_dir.mkdir(parents=True, exist_ok=True)
    alternative = save_result(results_dir / f"{experiment}.out", alternative_output,
                              alternative_seconds, netlist)
    fm = save_result(results_dir / "fm.out", fm_output.getvalue(), fm_seconds, netlist)
    summary = {
        "input": str(input_path),
        "seed": seed,
        "cells": n,
        "nets": len(netlist.net_cells),
        "pins": sum(map(len, netlist.net_cells)),
        "methods": {experiment: alternative, "fm": fm},
    }
    summary_path = results_dir / "comparison.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"{input_path.name}: {experiment.upper()} cut {alternative['cut_nets']} "
          f"in {alternative_seconds:.6f}s, FM cut {fm['cut_nets']} in {fm_seconds:.6f}s")
    print(summary_path)


def write_batch_summary(batch_dir, experiment, seed):
    paths = sorted(batch_dir.glob(f"*/seed-{seed}/comparison.json"))
    path = batch_dir / f"summary-seed-{seed}.csv"
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow([
            "case", "cells", "nets", "pins", f"{experiment}_cut", "fm_cut",
            "cut_winner", f"{experiment}_seconds", "fm_seconds", "runtime_winner",
            "comparison",
        ])
        for comparison in paths:
            data = json.loads(comparison.read_text())
            alternative = data["methods"][experiment]
            fm = data["methods"]["fm"]
            cut_winner, runtime_winner = [
                "tie" if alternative[metric] == fm[metric]
                else min((experiment, "fm"), key=lambda method: data["methods"][method][metric])
                for metric in ("cut_nets", "seconds")
            ]
            writer.writerow([
                comparison.parent.parent.name, data["cells"], data["nets"], data["pins"],
                alternative["cut_nets"], fm["cut_nets"], cut_winner,
                alternative["seconds"], fm["seconds"], runtime_winner,
                comparison.relative_to(batch_dir).as_posix(),
            ])
    print(path)


def main():
    parser = argparse.ArgumentParser(description="Compare an experiment with the FM pipeline.")
    parser.add_argument("experiment", choices=EXPERIMENTS)
    parser.add_argument("inputs", nargs="*", type=Path, metavar="FILE")
    suites = parser.add_mutually_exclusive_group()
    for name, directory in SUITES.items():
        suites.add_argument(f"--{name}", dest="suite", action="store_const", const=name,
                            help=f"run every .txt input under {directory}")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    if bool(args.inputs) == bool(args.suite):
        parser.error("provide input files or select one suite")

    inputs = args.inputs
    if args.suite:
        directory = EXPERIMENTS_DIR.parent / SUITES[args.suite]
        inputs = sorted(path for path in directory.glob("*.txt") if path.is_file())
        if not inputs:
            parser.error(f"no .txt inputs found in {directory}")

    solver_path = EXPERIMENTS[args.experiment]
    solve = load_solver(solver_path)
    batch_dir = solver_path.parent / "results" / (args.suite or "files")
    for input_path in inputs:
        results_dir = batch_dir / input_path.stem / f"seed-{args.seed}"
        run_comparison(args.experiment, solve, input_path, results_dir, args.seed)
    write_batch_summary(batch_dir, args.experiment, args.seed)


if __name__ == "__main__":
    main()
