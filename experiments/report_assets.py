"""Shared plots and tables for comparisons against FM."""

import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt


def load_rows(results):
    rows = []
    for path in results.glob("*/*/*/comparison.json"):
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


def winner(row, metric, alternative, label):
    alt, fm = row[alternative][metric], row["fm"][metric]
    if alt == fm:
        return "Tie"
    return label if alt < fm else "FM"


def size_groups(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["cells"]].append(row)
    return sorted(groups.items())


def save_plot(rows, path, metric, title, unit, methods, scale=1):
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for (method, (label, color)), marker in zip(methods.items(), ("o", "s")):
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


def save_tables(rows, directory, methods, alternative, label):
    groups = size_groups(rows)
    size_values = [
        (size, len(group),
         *(f"{median(row[method]['cut_nets'] for row in group):g}" for method in methods),
         *(f"{1000 * median(row[method]['seconds'] for row in group):.4g}" for method in methods))
        for size, group in groups
    ]
    fig = table_figure(
        ("Cells", "Runs", f"{label} median cut", "FM median cut", f"{label} median ms", "FM median ms"),
        size_values, "Median cut and runtime by input size", 9,
    )
    fig.savefig(directory / "size_table.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    headers = ("Case", "Batch", "Seed", "Cells", "Nets", "Pins", f"{label} cut", "FM cut",
               "Cut winner", f"{label} ms", "FM ms", "Faster", f"{label} sizes", "FM sizes")
    values = [
        (row["case"], row["batch"], row["seed"], row["cells"], row["nets"], row["pins"],
         row[alternative]["cut_nets"], row["fm"]["cut_nets"], winner(row, "cut_nets", alternative, label),
         *(row[method]["seconds"] * 1000 for method in methods),
         winner(row, "seconds", alternative, label),
         *(" / ".join(map(str, row[method]["part_sizes"])) for method in methods))
        for row in rows
    ]
    with (directory / "case_table.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(headers)
        writer.writerows(values)


def save_figures_and_tables(rows, directory, methods, alternative, label):
    directory.mkdir(parents=True, exist_ok=True)
    save_plot(rows, directory / "quality.png", "cut_nets", "Hypergraph cut by input size",
              "Cut nets (count)", methods)
    save_plot(rows, directory / "runtime.png", "seconds", "Runtime by input size",
              "Elapsed time (ms, log scale)", methods, 1000)
    save_tables(rows, directory, methods, alternative, label)
