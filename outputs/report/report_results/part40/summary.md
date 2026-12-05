# FM report for part40.txt

Random seed: 123. Starts: 10.

## 1. One pass
Keep the first 17 moves of start 1.

![Cut after every move](first_pass.png)

## 2. Cut after each pass
Starting at pass zero: 64, 12, 5, 5.

## 3. Random balanced starts
Across 10 starts, the best, median and worst final cuts were 5, 6 and 7. Total FM time was 0.010293 s; median time per start was 0.001150 s. Timing includes FM initialization and refinement.

## 4. Clique expansion
Both models used the same starting splits and kept their lowest native cut.

| Partition | Start | Original cut nets | Crossing clique edges |
|---|---:|---:|---:|
| Hypergraph FM | 1 | 5 | 10 |
| Clique FM | 1 | 5 | 10 |

Clique minus hypergraph, measured on original nets: +0.
A net split across both sides contributes one cut net. With a pins on one side
and b on the other, its clique contributes a × b crossing edges. This changes
move gains and can change which partition FM keeps.
