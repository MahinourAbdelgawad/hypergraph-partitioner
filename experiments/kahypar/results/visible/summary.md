# KaHyPar and baseline FM

4 paired runs spanning 8–40 cells.

- Lower cut: KaHyPar 0, FM 1, ties 3.
- Shorter runtime: KaHyPar 2, FM 2, ties 0.

Median paired KaHyPar / FM runtime ratio: 4.47×.

Both outputs are scored by counting cut nets in the original hypergraph. Each comparison times one KaHyPar invocation and the existing FM pipeline.

![Cut by input size](quality.png)

![Runtime by input size](runtime.png)

![Per-size medians](size_table.png)

[Case table (CSV)](case_table.csv)
