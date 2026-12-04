# Kernighan–Lin and Fiduccia–Mattheyses

69 saved comparisons spanning 1–5000 cells. Seeds used are 0.

- **Cut nets.** FM wins 40, KL wins 0, and 29 tie.
  The median paired cut difference (KL minus FM) is +1 nets.
- **Runtime.** FM wins 17, KL wins 52, and 0 tie.
  The median paired FM-to-KL elapsed time ratio is 4.56×.

- **fm-tests** (65 comparisons). FM had the lower cut in 37, KL in 0, with 28 ties. FM was faster in 17, KL in 48, with 0 ties.
- **visible** (4 comparisons). FM had the lower cut in 3, KL in 0, with 1 ties. FM was faster in 0, KL in 4, with 0 ties.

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
