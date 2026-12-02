"""Generate reports using the student's saved improved-initialization runs."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from report_assets import load_rows, save_figures_and_tables, winner

ALT = "improve-init-part"
METHODS = {ALT: ("Selected starts + FM", "#a14a18"), "fm": ("Baseline FM", "#135eab")}


def write_report(rows, folder):
    save_figures_and_tables(rows, folder, METHODS, ALT, "Selected")
    cuts = Counter(winner(r, "cut_nets", ALT, "Selected") for r in rows)
    times = Counter(winner(r, "seconds", ALT, "Selected") for r in rows)
    ratio = median(r[ALT]["seconds"] / r["fm"]["seconds"] for r in rows)
    faster_ties = sum(r[ALT]["cut_nets"] == r["fm"]["cut_nets"] and
                      r[ALT]["seconds"] < r["fm"]["seconds"] for r in rows)
    largest = max(rows, key=lambda r: abs(r[ALT]["cut_nets"] - r["fm"]["cut_nets"]))
    size = largest["cells"]
    seeds = ", ".join(str(s) for s in sorted({r["seed"] for r in rows}))
    contents = f"""# Selecting initial partitions for FM

{len(rows)} paired comparisons, {rows[0]['cells']}–{rows[-1]['cells']} cells, seed(s) {seeds}.

## Quality and elapsed time

- Selected starts produced the lower cut in {cuts['Selected']} cases. Baseline FM produced the lower cut in {cuts['FM']}. The methods tied in {cuts['Tie']}.
- Selected starts finished faster in {times['Selected']} cases and baseline FM in {times['FM']}. In {faster_ties} cases, selected starts matched the baseline cut and finished sooner.
- The median paired runtime ratio (selected / baseline) was {ratio:.2f}×. Values above one favor baseline FM.
- The largest absolute cut difference was on `{largest['case']}` ({size} cells): {largest[ALT]['cut_nets']} cut nets with selected starts and {largest['fm']['cut_nets']} with baseline FM.

## Results by input size

![Cut nets versus cells](quality.png)

![Elapsed time versus cells](runtime.png)

![Median cut and time at each size](size_table.png)

[Case-by-case cuts, timings, and winners (CSV)](case_table.csv)

## Interpretation

Both methods refine partitions with the same FM implementation and score the original hypergraph cut.
The selected-start method pays for 50 short previews, t-SNE, and clustering before fully refining up to five representatives.
The baseline can refine up to 50 starts and can stop early at cut zero. Selecting representatives can save refinement time, but can also discard a start that leads to a lower cut.
On inputs with `.init`, baseline FM uses the supplied split. Timings measure the whole pipeline, so they cannot isolate clustering cost.
Each plotted point is a saved case and seed. Cases of different sizes also differ in connectivity and pin count, which limits conclusions about scaling.
"""
    (folder / "summary.md").write_text(contents, encoding="utf-8")


def main():
    results = HERE / "results"
    rows = load_rows(results)
    if not rows:
        raise SystemExit("No saved improved-init comparisons found.")
    write_report(rows, HERE / "improved_init_fm_report")
    batches = defaultdict(list)
    for row in rows:
        batches[row["batch"]].append(row)
    for batch, group in batches.items():
        write_report(group, results / batch)


if __name__ == "__main__":
    main()
