The presentation is given in class on December 6 or 9, from presentation.pdf as committed by the
deadline. It is a reduced version of the full deck that fits 10 minutes, including about 2 minutes for
questions; I stop the talk at 10 minutes. A suggested plan:
1. The problem (about 1 minute).
2. Your approach (about 3 minutes).
3. Demo results (about 3 minutes). Show what your submitted run.py produces on at least one public
case: its output, its draw picture, and your numbers next to the reference bound. You may run a small
case live; otherwise show output made with the code you submitted.
4. Your alternatives study: what won and why (about 1 minute).

---
Report (in your slides). On part40.txt :
1. Plot the cut after every move of one pass, and mark the prefix you keep.
2. Give the cut after each pass of one run, until it stops improving.
3. Run from at least 10 random balanced starts. Give the best, median and worst cut, and the run time.
4. Partition again with each net replaced by graph edges between all its cells, then count the cut nets of
that partition. Compare with your hypergraph cut and explain the difference.
5. Time your pass on a netlist of your own with at least 1,000 cells. Explain how you find the highest-gain
cell (gain buckets, for example) and how the cost of that grows with the netlist.