# KaHyPar and baseline FM

69 paired runs spanning 1–5000 cells.

- Lower cut: KaHyPar 3, FM 17, ties 49.
- Shorter runtime: KaHyPar 60, FM 9, ties 0.

Median paired KaHyPar / FM runtime ratio: 0.16×.

Both outputs are scored by counting cut nets in the original hypergraph. Each comparison times one KaHyPar invocation and the existing FM pipeline.

![Cut by input size](quality.png)

![Runtime by input size](runtime.png)

![Per-size medians](size_table.png)

[Case table (CSV)](case_table.csv)
