# Experiments for Alternative Studies

Keep each experiment's solver, report generator, combined report, and
`results/` in its own experiment folder. `run_experiment.py` is the shared
driver. Inside `results/`, each batch folder holds its summary and case
outputs.

## 1.  Kernighan–Lin

From the repository root, run:

```bash
python experiments/run_experiment.py kl option3_fm/tests/fm/visible/part40.txt --seed 0
python experiments/run_experiment.py kl --visible
python experiments/run_experiment.py kl --fm-tests
python experiments/run_experiment.py kl --hidden-style
```

Pass one or more input files, or select one suite. `--visible` runs
`option3_fm/tests/fm/visible`, `--fm-tests` runs `tests/fm_tests/fm_tests`, and
`--hidden-style` runs `tests/fm_tests/hidden_style`. Each suite runs every
`.txt` input in filename order. All four variants accept `--seed`. For each
input, the driver saves `kl.out`, `fm.out` and `comparison.json` under
`experiments/kernighan-lin/results/<batch>/<input-stem>/seed-<seed>/`. The batch
folder is `visible`, `fm-tests`, `hidden-style`, or `files` for explicit paths.
The driver writes `summary-seed-<seed>.csv` beside the case folders. The JSON records
the input size, seed, cut, partition sizes and elapsed seconds for each method.
Repeating a run with the same batch, input stem and seed replaces those files.

KL refines one shuffled, near-equal starting partition. FM calls the existing
`run_part` pipeline with its default search budget. On inputs without
`.init`, FM begins with the same seeded assignment as KL and can try
additional starts. If the input has `.init`, FM follows the existing
pipeline's handling of it. The comparison measures the complete methods with
these settings. Timings include parsing, initialization, solving and output
formatting, and exclude writing result files.

The KL solver lives in `kernighan-lin/kernighan_lin.py`. Each net contributes
one unit of edge weight between every pair of its pins. Shared pairs accumulate
weight. KL chooses disjoint cross-side pairs and commits the prefix that most
reduces graph cut. FM moves one cell at a time within the balance bounds. The
reported cut for both methods counts cut nets in the original hypergraph.

Install Matplotlib in the Python environment you use for reporting
(`python -m pip install matplotlib`), then run
`python experiments/kernighan-lin/report_kl.py`.
Open `experiments/kernighan-lin/kl_fm_report/summary.md` for the combined report, or
`summary.md` in a batch folder for that batch. Each report includes
Matplotlib cut and runtime plots, a per-size table image, and a case table
CSV. Regenerate after each batch to include the new results.

## 2. KaHyPar (Karlsruhe Hypergraph Partitioning)

## 3. A Method of Improving Initial Partition
