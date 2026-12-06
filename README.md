# Hypergraph Partitioner Using Fiduccia–Mattheyses

**Python version:** 3.12.3

## Project tree

```text
├── run.py                   
├── modules/
│   ├── fm.py                  
│   ├── parser.py             
│   └── draw.py              
├── option3_fm/
├── tests/
├── experiments/
│   ├── README.md
│   ├── run_experiment.py        
│   ├── report_assets.py       
│   ├── report_script.py     
│   ├── kernighan-lin/
│   ├── improve-init-part/
│   └── kahypar/              
├── outputs/
├── slides.pdf               
├── presentation.pdf         
└── AI_USE.md
```

## Run the Grader
```bash
cd option3_fm
python3 grade.py fm --sub .. --only core
```

## Run One FM Pass
```bash
python3 run.py pass FILE
```

## Run the Full FM Algorithm
```bash
python3 run.py part FILE
```

## Draw a Partition as SVG
```bash
python3 run.py draw NETLIST_FILE PARTITION_FILE
```

## Run Unit Tests
```bash
python3 -m unittest discover -s tests -v
```

## Run Generated cases and supplemental hidden-style cases
```bash
cd tests/fm_tests/
python check_fm.py --sub ../.. --tests fm_tests --timeout 120
python check_fm.py --sub ../.. --tests hidden_style --timeout 120 --log hidden_style
python check_fm.py --sub ../.. --tests fm_tests --only h55
```

The local checker writes logs under `tests/fm_tests/logs/`. Its generated
bounds are test-specific and can differ from the course grader’s bounds.

To generate fresh copies of the suites or a sample partition for draw testing:

```bash
python3 tests/fm_tests/gen_tests.py /tmp/fm-generated-tests
python3 tests/fm_tests/gen_hidden_style.py /tmp/fm-hidden-style
PYTHONPATH=. python3 tests/tools/generate_partitions.py \
  --netlist option3_fm/tests/fm/visible/part12.txt \
  --out /tmp/fm-sample-partition.out --strategy balanced
```

## Alternatives study

- **Kernighan–Lin** expands each hyperedge into a clique and swaps cells across the split.
- **Improved FM initialization** groups short FM previews and refines representative starting splits.
- **KaHyPar** partitions the original hypergraph using multilevel coarsening and refinement.

Set up the experiment environment once. KaHyPar uses the installed Python
binding and an INI from the KaHyPar submodule. Set `KAHYPAR_CONFIG` to another
copy of the INI if needed.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install matplotlib numpy scipy 'scikit-learn>=1.2' kahypar
export KAHYPAR_CONFIG="$PWD/experiments/kahypar/kahypar/config/km1_kKaHyPar_sea20.ini"
```

Each alternative supports all three suites and explicit input paths. The
comparison driver measures elapsed time and scores both final partitions on
the original hypergraph. The saved study covers the four public inputs and
65 generated inputs per method at seed 0. The large KL cases can take several
minutes.

```bash
for method in kl improve-init-part kahypar; do
  python experiments/run_experiment.py "$method" --visible --seed 0
  python experiments/run_experiment.py "$method" --fm-tests --seed 0
done

# Optional supplemental suite and single-case runs
for method in kl improve-init-part kahypar; do
  python experiments/run_experiment.py "$method" --hidden-style --seed 0
  python experiments/run_experiment.py "$method" option3_fm/tests/fm/visible/part40.txt --seed 0
done
```

Batch summaries are saved as CSVs under
`experiments/<method-directory>/results/<batch>/`. Each case and seed has a
`comparison.json` and both partition outputs. Running the same method, batch,
case, and seed again replaces that result. See [experiment notes](experiments/README.md)
for setup and search-budget details.

Refresh the combined Markdown reports, CSVs, and Matplotlib figures from saved
measurements:

```bash
python experiments/kernighan-lin/report_kl.py
python experiments/improve-init-part/report_improved_start.py
python experiments/kahypar/report_kahypar.py
```

## Required FM report measurements

```bash
# part40 move trace, kept prefix, pass history, ten starts and clique comparison
python experiments/report_script.py

# Single-pass timings on 100-, 400-, 600- and 2,500-cell grids
python experiments/report_script.py --time-passes
```


## To run draw on all tests
```bash
(
  set -e
  suite=../../tests/tests/fm
  out=../outputs/all-svg
  mkdir -p "$out/visible" "$out/hidden"
  partition=$(mktemp)
  trap 'rm -f "$partition"' EXIT

  shopt -s nullglob
  for group in visible hidden; do
    for input in "$suite/$group/"*.txt; do
      name=$(basename "$input" .txt)
      case "$name" in
        pass1|pass2) mode=pass ;;
        *)           mode=part ;;
      esac

      python3 ../run.py "$mode" "$input" > "$partition"
      python3 ../run.py draw "$input" "$partition" > "$out/$group/$name.svg"
      printf 'Saved %s\n' "$out/$group/$name.svg"
    done
  done
)
```

## Run all
```python
(
  set -e
  shopt -s nullglob

  suite=../../tests/tests/fm
  out=outputs/partitions
  mkdir -p "$out/visible" "$out/hidden"

  for group in visible hidden; do
    for input in "$suite/$group/"*.txt; do
      name=$(basename "$input" .txt)
      case "$name" in
        pass1|pass2) mode=pass ;;
        *)           mode=part ;;
      esac
      python3 ../run.py "$mode" "$input" > "$out/$group/$name.out"
      printf 'Saved %s\n' "$out/$group/$name.out"
    done
  done
)
```