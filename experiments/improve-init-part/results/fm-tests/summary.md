# Selecting initial partitions for FM

65 paired comparisons, 1–5000 cells, seed(s) 0.

## Quality and elapsed time

- Selected starts produced the lower cut in 0 cases. Baseline FM produced the lower cut in 8. The methods tied in 57.
- Selected starts finished faster in 18 cases and baseline FM in 47. In 12 cases, selected starts matched the baseline cut and finished sooner.
- The median paired runtime ratio (selected / baseline) was 3.07×. Values above one favor baseline FM.
- The largest absolute cut difference was on `z5000_unbal` (5000 cells): 1267 cut nets with selected starts and 1250 with baseline FM.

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
