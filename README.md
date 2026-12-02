# Hypergraph Partitioner Using Fiduccia–Mattheyses

**Python version:** 3.12.3

**Current state:** All cases pass.

**Whats left:** check on run time, slides, presentation, alternatives study, non-goals, locked cells from start?, 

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




