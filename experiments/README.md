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

### Running the improved initial partition experiment

Install its dependencies in the project environment once:

```bash
python -m pip install numpy scipy 'scikit-learn>=1.2'
```

Run from the repository root:

```bash
python experiments/run_experiment.py improve-init-part --visible --seed 0
python experiments/run_experiment.py improve-init-part --fm-tests
python experiments/run_experiment.py improve-init-part --hidden-style
```

The same command accepts explicit input files, `--fm-tests`, or `--hidden-style`.
Results and the per-seed CSV go under `experiments/improve-init-part/results/<batch>/`.

The experiment samples 50 balanced starts, previews five legal FM moves from
each, and embeds their pairwise Hamming distances in two dimensions using
t-SNE. Ward hierarchical clustering selects five groups by default. The
original start whose preview is closest to each group's center gets a full FM
run. Identical previews across the entire pool yield a single representative.
The experiment returns the lowest cut found. Five clusters and the centroid
selection rule are implementation choices. Runtime includes previewing,
embedding, clustering, and FM refinement. The baseline uses the existing FM
pipeline, including its supplied-start behavior on inputs with `.init`.

### Running KaHyPar

Use the environment containing the KaHyPar Python binding. Select an existing
KaHyPar configuration once per shell. For the standard checkout layout:

```bash
export KAHYPAR_CONFIG="$PWD/experiments/kahypar/kahypar/config/km1_kKaHyPar_sea20.ini"
python experiments/run_experiment.py kahypar option3_fm/tests/fm/visible/part40.txt
python experiments/run_experiment.py kahypar --visible
python experiments/run_experiment.py kahypar --fm-tests
python experiments/run_experiment.py kahypar --hidden-style
python experiments/kahypar/report_kahypar.py
```

All four driver variants accept `--seed`. Any external path to the INI also
works. The wrapper imports the installed binding and reads only the selected
configuration. With two blocks, each cut net contributes exactly one to the
connectivity-minus-one objective. Cells and nets have unit weight. Each block
has capacity ceil(0.6 × cells). The original FM pipeline supplies the baseline.
Batch results live in `experiments/kahypar/results/` and the combined Markdown,
CSV and Matplotlib report in `experiments/kahypar/kahypar_fm_report/`.
