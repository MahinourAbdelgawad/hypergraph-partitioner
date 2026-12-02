The full deck has 20 to 30 slides and should cover:
1. The problem: what is being solved, the inputs, outputs and rules, and why it matters in chip design.
2. Your solution: data structures, algorithms, the choices you made and why, and complexity where it
matters.
3. Research and alternatives, as described under Alternatives study below: what you read, what you built
and what you measured.
4. Results: every number, plot and picture listed under "Report" in your option, your run times, and what
does not work yet.


---
Report (in your slides). On part40.txt :
1. Plot the cut after every move of one pass, and mark the prefix you keep.
2. Give the cut after each pass of one run, until it stops improving.
3. Run from at least 10 random balanced starts. Give the best, median and worst cut, and the run time.
4. Partition again with each net replaced by graph edges between all its cells, then count the cut nets of
that partition. Compare with your hypergraph cut and explain the difference.
5. Time your pass on a netlist of your own with at least 1,000 cells. Explain how you find the highest-gain
cell (gain buckets, for example) and how the cost of that grows with the netlist.