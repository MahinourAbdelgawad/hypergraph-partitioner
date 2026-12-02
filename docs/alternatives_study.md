Alternatives study

The method each option describes is one way to solve the problem. I want you to find out how else it is
done, try some of those methods yourself, and show in your slides how they compare with yours.

Start by reading. Find at least three published approaches to your problem (papers, book chapters or opensource tools); the reading list in your option is only a starting point. In the slides, explain how each one works and give a full citation.

Then implement and run at least two alternatives to the method in this handout. In a pair, each of you does
at least one, on your own module. An alternative can be a different algorithm for the same step (Kernighan–
Lin instead of FM, say), a substantial variant of your own method (a different cost function, move set,
schedule or data structure), or an existing open-source tool run on the same inputs if you can convert them.
A tool counts as an alternative only if you also explain how it works.

Run the alternatives on the same inputs as your main solution: the public cases, plus larger inputs you
generate. Compare quality (your option's metric) and run time, and how both grow with input size, in a
table or a plot. Then explain why the better method wins and where it loses.

Keep this code in an experiments/ folder, with a short experiments/README.md that says how to run each
experiment. The grader only runs run.py , which must still produce exactly the outputs your option asks for.
The Non-goals list and the standard-library rule apply to run.py only, so in experiments/ you may build
something from the Non-goals list and use any Python library or open-source tool, as long as you name and
cite it. The integrity rules still apply: the code you write must be your own, and the limits on language
models stay the same. Commits to experiments/ count toward your GitHub history like any other work.
Each option ends with some alternatives to research and try. These are suggestions; you may pick others.


Alternatives to research and try. Kernighan–Lin on the graph you get by splitting every net into edges;
spectral bisection with the Fiedler vector (power iteration is enough); simulated annealing over single-cell
moves; multilevel coarsening and refinement as in hMETIS (Karypis et al., DAC 1997); or an open-source
partitioner such as KaHyPar or hMETIS, run on your converted inputs. Inside FM itself, you can compare
gain buckets with a plain scan, or several random starts with one.

B. W. Kernighan and S. Lin, "An efficient heuristic procedure for partitioning graphs," Bell System
Technical Journal, 1970 (for the problem)