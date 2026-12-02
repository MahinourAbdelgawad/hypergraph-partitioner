# FM test suite

    python3 gen_tests.py fm_tests                      # regenerate (deterministic)
    python3 check_fm.py --sub /path/to/your/repo       # run everything
    python3 check_fm.py --sub /path/to/repo --only h55 # filter by name substring

Bounds (bounds.json) are UPPER bounds on the optimum:
brute = exact optimum (n<=16); planted = best whole-cluster split; known = analytic
(chain 1, ring 2, grid = shorter side); repair = planted split that broke balance,
then greedily fixed (loose: a good FM should often beat it); none = no bound.
allowed = bound + max(1, floor(0.15*bound)). The instructor's reference may be lower
than these proxies on planted cases, so also compare to your own multi-start best.

 python check_fm.py --sub ../../ --timeout 120 --log logs2

 python check_fm.py --sub ../../ --tests hidden_style --log logs_guess_hidden