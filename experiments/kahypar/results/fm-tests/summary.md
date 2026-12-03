# KaHyPar and baseline FM

65 paired runs spanning 1–5000 cells.

- Lower cut: KaHyPar 3, FM 16, ties 46.
- Shorter runtime: KaHyPar 58, FM 7, ties 0.

Median paired KaHyPar / FM runtime ratio: 0.16×.

Both outputs are scored by counting cut nets in the original hypergraph. Each comparison times one KaHyPar invocation and the existing FM pipeline.

![Cut by input size](quality.png)

![Runtime by input size](runtime.png)

![Per-size medians](size_table.png)

[Case table (CSV)](case_table.csv)
