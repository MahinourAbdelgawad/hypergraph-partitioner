"""Build Matplotlib figures and Markdown summaries from saved KL–FM runs."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt


EXPERIMENT_DIR = Path(__file__).resolve().parent
RESULTS = EXPERIMENT_DIR / "results"
METHODS = {"kl": ("Kernighan–Lin", "#a14a18"), "fm": ("Fiduccia–Mattheyses", "#135eab")}


def load_rows():
    rows = []
    for path in RESULTS.glob("*/*/*/comparison.json"):
        data = json.loads(path.read_text())
        rows.append({
            "batch": path.parents[2].name,
            "case": Path(data["input"]).stem,
            "seed": data["seed"],
            "cells": data["cells"],
            "nets": data["nets"],
            "pins": data["pins"],
            **data["methods"],
        })
    return sorted(rows, key=lambda row: (row["cells"], row["case"], row["seed"], row["batch"]))


def winner(row, metric):
    kl, fm = (row[method][metric] for method in METHODS)
    if kl == fm:
        return "Tie"
    return "KL" if kl < fm else "FM"


def size_groups(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["cells"]].append(row)
    return sorted(groups.items())


def save_plot(rows, path, metric, title, unit, scale=1):
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for (method, (label, color)), marker in zip(METHODS.items(), ("o", "s")):
        ax.scatter([row["cells"] for row in rows],
                   [row[method][metric] * scale for row in rows],
                   label=label, color=color, marker=marker, alpha=.7)
    ax.set(title=title, xlabel="Input size (cells, log scale)", ylabel=unit, xscale="log")
    if metric == "seconds":
        ax.set_yscale("log")
    if len(size_groups(rows)) <= 8:
        sizes = [size for size, _ in size_groups(rows)]
        ax.set_xticks(sizes, labels=[str(size) for size in sizes])
        ax.tick_params(axis="x", which="minor", labelbottom=False)
    ax.grid(alpha=.25)
    ax.legend(title="Each marker is one case and seed")
    fig.savefig(path, dpi=180)
    plt.close(fig)


def table_figure(headers, values, title, width):
    fig, ax = plt.subplots(figsize=(width, max(2, .32 * len(values) + 1.1)))
    ax.set_axis_off()
    ax.set_title(title, loc="left", weight="bold")
    table = ax.table(cellText=values, colLabels=headers, loc="center", cellLoc="center")
    table.auto_set_font_size(False)
    table.set_fontsize(8)
    table.auto_set_column_width(list(range(len(headers))))
    table.scale(1, 1.35)
    for (row, _), cell in table.get_celld().items():
        cell.set_edgecolor("#d3dce3")
        cell.set_facecolor("#dee8f1" if row == 0 else ("#f4f7f9" if row % 2 else "white"))
    return fig


def save_tables(rows, directory):
    groups = size_groups(rows)
    size_values = [
        (size, len(group),
         *(f"{median(row[method]['cut_nets'] for row in group):g}" for method in METHODS),
         *(f"{1000 * median(row[method]['seconds'] for row in group):.4g}" for method in METHODS))
        for size, group in groups
    ]
    fig = table_figure(
        ("Cells", "Runs", "KL median cut", "FM median cut", "KL median ms", "FM median ms"),
        size_values, "Median cut and runtime by input size", 9,
    )
    fig.savefig(directory / "size_table.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    headers = ("Case", "Batch", "Seed", "Cells", "Nets", "Pins", "KL cut", "FM cut",
               "Cut winner", "KL ms", "FM ms", "Faster", "KL sizes", "FM sizes")
    values = [
        (row["case"], row["batch"], row["seed"], row["cells"], row["nets"], row["pins"],
         row["kl"]["cut_nets"], row["fm"]["cut_nets"], winner(row, "cut_nets"),
         *(row[method]["seconds"] * 1000 for method in METHODS),
         winner(row, "seconds"),
         *(" / ".join(map(str, row[method]["part_sizes"])) for method in METHODS))
        for row in rows
    ]
    with (directory / "case_table.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(headers)
        writer.writerows(values)


def write_report(rows, directory):
    directory.mkdir(parents=True, exist_ok=True)
    save_plot(rows, directory / "quality.png", "cut_nets", "Hypergraph cut by input size", "Cut nets (count)")
    save_plot(rows, directory / "runtime.png", "seconds", "Runtime by input size", "Elapsed time (ms, log scale)", 1000)
    save_tables(rows, directory)

    cuts = Counter(winner(row, "cut_nets") for row in rows)
    times = Counter(winner(row, "seconds") for row in rows)
    gap = median(row["kl"]["cut_nets"] - row["fm"]["cut_nets"] for row in rows)
    ratio = median(row["fm"]["seconds"] / row["kl"]["seconds"] for row in rows)
    minimum, maximum = rows[0]["cells"], rows[-1]["cells"]
    seeds = ", ".join(map(str, sorted({row["seed"] for row in rows})))
    by_batch = defaultdict(list)
    for row in rows:
        by_batch[row["batch"]].append(row)
    batch_lines = []
    for batch, cases in sorted(by_batch.items()):
        quality = Counter(winner(row, "cut_nets") for row in cases)
        runtime = Counter(winner(row, "seconds") for row in cases)
        batch_lines.append(
            f"- **{batch}** ({len(cases)} comparisons). FM had the lower cut in {quality['FM']}, "
            f"KL in {quality['KL']}, with {quality['Tie']} ties. FM was faster in "
            f"{runtime['FM']}, KL in {runtime['KL']}, with {runtime['Tie']} ties."
        )
    winners = chr(10).join(batch_lines)
    summary = f"""# Kernighan–Lin and Fiduccia–Mattheyses

{len(rows)} saved comparisons spanning {minimum}–{maximum} cells. Seeds used are {seeds}.

- **Cut nets.** FM wins {cuts['FM']}, KL wins {cuts['KL']}, and {cuts['Tie']} tie.
  The median paired cut difference (KL minus FM) is {gap:+g} nets.
- **Runtime.** FM wins {times['FM']}, KL wins {times['KL']}, and {times['Tie']} tie.
  The median paired FM-to-KL elapsed time ratio is {ratio:.2f}×.

{winners}

## Cut and runtime by input size

![Hypergraph cut by input size](quality.png)

![Elapsed time by input size](runtime.png)

![Median cut and elapsed time at each input size](size_table.png)

The plots show one point per saved case and seed. Net count, pin count, and
connectivity also vary across cases. Use multiple sizes from the same input
family and repeated measurements to assess scaling. KL scans remaining
cross-side pairs at each swap, which gives cubic pair-selection work per
pass on near-equal partitions.

## Case-by-case winners

[Download the case table (CSV)](case_table.csv). It shows both
cuts, elapsed times, winners, and partition sizes for each case and seed.

## Interpreting the comparison

FM directly optimizes cut nets and can change side sizes within the balance
limits. KL preserves the starting sizes and optimizes crossing clique-edge
weight. A four-pin net split 2–2 contributes four crossing clique edges,
while a 1–3 split contributes three. The report counts either split as one
cut net.

KL uses one start. FM can use up to 50 starts on inputs without `.init`.
On inputs with `.init`, FM uses the supplied split and KL uses its seeded
shuffle. The timing comparison reflects these search settings and includes
parsing, initialization, solving, and output formatting.

Source is the saved `comparison.json` files under
`experiments/kernighan-lin/results/`.
"""
    (directory / "summary.md").write_text(summary, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=EXPERIMENT_DIR / "kl_fm_report")
    args = parser.parse_args()
    rows = load_rows()
    if not rows:
        parser.error(f"no saved comparisons found under {RESULTS}")

    write_report(rows, args.output_dir)
    batches = defaultdict(list)
    for row in rows:
        batches[row["batch"]].append(row)
    for batch, batch_rows in batches.items():
        write_report(batch_rows, RESULTS / batch)
    print(f"Wrote Markdown and Matplotlib reports from {len(rows)} saved comparisons.")


if __name__ == "__main__":
    main()
