"""Build Matplotlib figures and Markdown summaries from saved KL–FM runs."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from report_assets import load_rows, save_figures_and_tables, winner


EXPERIMENT_DIR = Path(__file__).resolve().parent
RESULTS = EXPERIMENT_DIR / "results"
METHODS = {"kl": ("Kernighan–Lin", "#a14a18"), "fm": ("Fiduccia–Mattheyses", "#135eab")}


def write_report(rows, directory):
    save_figures_and_tables(rows, directory, METHODS, "kl", "KL")

    cuts = Counter(winner(row, "cut_nets", "kl", "KL") for row in rows)
    times = Counter(winner(row, "seconds", "kl", "KL") for row in rows)
    gap = median(row["kl"]["cut_nets"] - row["fm"]["cut_nets"] for row in rows)
    ratio = median(row["fm"]["seconds"] / row["kl"]["seconds"] for row in rows)
    minimum, maximum = rows[0]["cells"], rows[-1]["cells"]
    seeds = ", ".join(map(str, sorted({row["seed"] for row in rows})))
    by_batch = defaultdict(list)
    for row in rows:
        by_batch[row["batch"]].append(row)
    batch_lines = []
    for batch, cases in sorted(by_batch.items()):
        quality = Counter(winner(row, "cut_nets", "kl", "KL") for row in cases)
        runtime = Counter(winner(row, "seconds", "kl", "KL") for row in cases)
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
    rows = load_rows(RESULTS)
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
