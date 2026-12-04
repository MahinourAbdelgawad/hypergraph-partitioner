"""Build batch and combined reports from saved KaHyPar vs FM comparisons."""

from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from report_assets import load_rows, save_figures_and_tables, winner

METHODS = {"kahypar": ("KaHyPar", "#a14a18"), "fm": ("Baseline FM", "#135eab")}


def write_report(rows, folder):
    save_figures_and_tables(rows, folder, METHODS, "kahypar", "KaHyPar")
    lines = ["# KaHyPar and baseline FM", "",
             f"{len(rows)} paired runs spanning {rows[0]['cells']}–{rows[-1]['cells']} cells.", ""]
    for metric, title in (("cut_nets", "Lower cut"), ("seconds", "Shorter runtime")):
        counts = Counter(winner(row, metric, "kahypar", "KaHyPar") for row in rows)
        lines.append(f"- {title}: KaHyPar {counts['KaHyPar']}, FM {counts['FM']}, ties {counts['Tie']}.")
    ratio = median(row["kahypar"]["seconds"] / row["fm"]["seconds"] for row in rows)
    lines.extend(["", f"Median paired KaHyPar / FM runtime ratio: {ratio:.2f}×.", "",
                  "Both outputs are scored by counting cut nets in the original hypergraph. "
                  "Each comparison times one KaHyPar invocation and the existing FM pipeline.",
                  "", "![Cut by input size](quality.png)", "", "![Runtime by input size](runtime.png)",
                  "", "![Per-size medians](size_table.png)", "", "[Case table (CSV)](case_table.csv)"])
    (folder / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    results = HERE / "results"
    rows = load_rows(results)
    if not rows:
        raise SystemExit("No saved KaHyPar comparisons found.")
    write_report(rows, HERE / "kahypar_fm_report")
    batches = defaultdict(list)
    for row in rows:
        batches[row["batch"]].append(row)
    for batch, group in batches.items():
        write_report(group, results / batch)
