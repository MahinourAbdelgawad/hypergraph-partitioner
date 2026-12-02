#!/usr/bin/env python3
"""Check your run.py `part` (and `draw`) against the generated suite.

  python3 check_fm.py --sub /path/to/your/repo [--tests fm_tests]
                      [--only substring] [--skip-draw] [--timeout 120]
                      [--log fm_logs]

Logs (folder given by --log, default fm_logs/, overwritten each run):
  summary.log   the full table printed to the terminal
  failed.txt    names of failing cases, one per line
  <case>.txt    status, reason, rerun command, full stdout and stderr
  <case>.part   raw stdout of your `part` run (feed it to `draw` to inspect)

Per case: runs `python3 run.py part FILE` from the repo root and checks
  - exit code, time limit
  - output format: CUT k / PART0 ... / PART1 ...
  - names sorted (plain string order), no duplicates, exactly the .cells set
  - balance in [floor(0.4n), ceil(0.6n)]
  - printed k == true number of cut nets
  - cut <= allowed (bound + max(1, floor(0.15*bound)))  [if a bound exists]
Then runs `draw` on a few cases and checks well-formed SVG with every cell
and net name as <text>, and the cut in the title.
"""
import argparse, json, os, subprocess, sys, tempfile, time
import xml.etree.ElementTree as ET

class Tee:
    """Send everything printed to the terminal AND to summary.log."""
    def __init__(self, *streams):
        self.streams = streams
    def write(self, s):
        for st in self.streams:
            st.write(s)
            st.flush()
    def flush(self):
        for st in self.streams:
            st.flush()

def tokens(path):
    cells, nets = [], {}
    for line in open(path):
        t = line.split("#", 1)[0].split()
        if not t:
            continue
        if t[0] == ".cells":
            cells += t[1:]
        elif t[0] == ".net":
            nets[t[1]] = t[2:]
    return cells, nets

def validate(out, cells, nets):
    lines = [l.rstrip() for l in out.splitlines()]
    while lines and not lines[-1]:
        lines.pop()
    if len(lines) != 3:
        return None, "expected exactly 3 lines, got %d" % len(lines)
    h = lines[0].split()
    if len(h) != 2 or h[0] != "CUT" or not h[1].lstrip("-").isdigit():
        return None, "bad CUT line: %r" % lines[0]
    k = int(h[1])
    p0 = lines[1].split()
    p1 = lines[2].split()
    if not p0 or p0[0] != "PART0" or not p1 or p1[0] != "PART1":
        return None, "bad PART0/PART1 lines (a side with 0 cells must still print its tag)"
    a, b = p0[1:], p1[1:]
    if a != sorted(a) or b != sorted(b):
        return None, "names not in plain string order"
    if len(set(a + b)) != len(a + b):
        return None, "a cell appears twice"
    if set(a + b) != set(cells):
        return None, "cell set differs from .cells (missing %d, extra %d)" % (
            len(set(cells) - set(a + b)), len(set(a + b) - set(cells)))
    n = len(cells)
    lo, hi = (4 * n) // 10, (6 * n + 9) // 10
    if not (lo <= len(a) <= hi and lo <= len(b) <= hi):
        return None, "unbalanced: sizes %d/%d, allowed [%d,%d]" % (len(a), len(b), lo, hi)
    s0 = set(a)
    true = sum(1 for pins in nets.values() if 0 < sum(p in s0 for p in pins) < len(pins))
    if true != k:
        return None, "CUT line says %d but true cut is %d" % (k, true)
    return k, "ok"

def check_svg(svg, cells, nets, cut):
    try:
        root = ET.fromstring(svg)
    except ET.ParseError as e:
        return "not well-formed XML: %s" % e
    texts = {("".join(e.itertext())).strip() for e in root.iter() if e.tag.endswith("text")}
    alltext = " ".join(texts)
    miss = [c for c in cells if c not in texts]
    if miss:
        return "%d cell names missing as <text> (e.g. %s)" % (len(miss), miss[0])
    missn = [n for n in nets if n not in texts]
    if missn:
        return "%d net names missing as <text> (e.g. %s)" % (len(missn), missn[0])
    if str(cut) not in alltext:
        return "cut value %d not found in any <text>" % cut
    return "ok"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sub", required=True)
    ap.add_argument("--tests", default="fm_tests")
    ap.add_argument("--only", default="")
    ap.add_argument("--skip-draw", action="store_true")
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--log", default="fm_logs", help="folder name under logs/ (default fm_logs)")
    a = ap.parse_args()
    a.log = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", a.log)
    os.makedirs(a.log, exist_ok=True)

    t_start = time.time()
    sys.stdout = Tee(sys.stdout, open(os.path.join(a.log, "summary.log"), "w"))

    def save(name, path, status, detail, dt, stdout="", stderr=""):
        """Write <log>/<name>.txt (everything) and <name>.part (raw stdout, usable with `draw`)."""
        with open(os.path.join(a.log, name + ".txt"), "w") as f:
            f.write("case:    %s\nstatus:  %s\ndetail:  %s\ntime:    %.2fs\n" % (name, status, detail, dt))
            f.write("rerun:   cd %s && python3 run.py part %s\n" % (os.path.abspath(a.sub), path))
            f.write("\n===== STDOUT =====\n%s\n===== STDERR =====\n%s\n" % (stdout, stderr))
        with open(os.path.join(a.log, name + ".part"), "w") as f:
            f.write(stdout)

    meta = json.load(open(os.path.join(a.tests, "bounds.json")))
    names = [n for n in sorted(meta) if a.only in n]
    ok_cnt = 0
    results = []
    drawn = 0
    print("%-24s %5s %6s %6s %7s  %s" % ("case", "n", "cut", "allow", "time", "result"))
    for name in names:
        path = os.path.abspath(os.path.join(a.tests, name + ".txt"))
        cells, nets = tokens(path)
        m = meta[name]
        t0 = time.time()
        try:
            r = subprocess.run([sys.executable, "run.py", "part", path], cwd=a.sub,
                               capture_output=True, text=True, timeout=a.timeout)
        except subprocess.TimeoutExpired as e:
            print("%-24s %5d %6s %6s %7s  FAIL timeout" % (name, m["n"], "-", m["allowed"], ">%d" % a.timeout))
            dec = lambda x: x.decode(errors="replace") if isinstance(x, bytes) else (x or "")
            save(name, path, "FAIL", "timeout after %ds" % a.timeout, a.timeout, dec(e.stdout), dec(e.stderr))
            results.append((name, False))
            continue
        dt = time.time() - t0
        if r.returncode != 0:
            msg = r.stderr.strip().splitlines()[-1:] or ["?"]
            print("%-24s %5d %6s %6s %6.1fs  FAIL crash: %s" % (name, m["n"], "-", m["allowed"], dt, msg[0]))
            save(name, path, "FAIL", "crash (exit %d): %s" % (r.returncode, msg[0]), dt, r.stdout, r.stderr)
            results.append((name, False))
            continue
        k, why = validate(r.stdout, cells, nets)
        if k is None:
            print("%-24s %5d %6s %6s %6.1fs  FAIL %s" % (name, m["n"], "-", m["allowed"], dt, why))
            save(name, path, "FAIL", why, dt, r.stdout, r.stderr)
            results.append((name, False))
            continue
        allowed = m["allowed"]
        if allowed is not None and k > allowed:
            verdict = "FAIL cut %d > allowed %d (%s bound %d)" % (k, allowed, m["kind"], m["bound"])
            good = False
        else:
            verdict = "PASS" + ("" if allowed is not None else " (legal; no bound, compare to your best)")
            if m["bound"] is not None and k < m["bound"]:
                verdict += " [beats %s bound %d]" % (m["kind"], m["bound"])
            good = True
        ok_cnt += good
        results.append((name, good))
        save(name, path, "PASS" if good else "FAIL", verdict, dt, r.stdout, r.stderr)
        print("%-24s %5d %6d %6s %6.1fs  %s" % (name, m["n"], k, allowed if allowed is not None else "-", dt, verdict))

        # draw check on a spread of cases
        if not a.skip_draw and good and (name.startswith(("t12", "h55_unbal_skew", "h200_two", "k100_grid10")) or m["n"] == 16 and drawn < 1):
            drawn += 1
            with tempfile.NamedTemporaryFile("w", suffix=".part", delete=False) as f:
                f.write(r.stdout)
            try:
                d = subprocess.run([sys.executable, "run.py", "draw", path, f.name], cwd=a.sub,
                                   capture_output=True, text=True, timeout=a.timeout)
                if d.returncode != 0:
                    print("    draw: FAIL crash: %s" % (d.stderr.strip().splitlines() or ["?"])[-1])
                else:
                    svg = d.stdout[d.stdout.find("<"):] if "<" in d.stdout else d.stdout
                    print("    draw: %s" % check_svg(svg, cells, nets, k))
            except subprocess.TimeoutExpired:
                print("    draw: FAIL timeout")
            finally:
                os.unlink(f.name)
    print("\n%d/%d cases pass (legal and within tolerance)" % (ok_cnt, len(names)))
    print("total runtime: %.1fs" % (time.time() - t_start))
    bad = [n for n, g in results if not g]
    if bad:
        print("failing:", " ".join(bad))
        with open(os.path.join(a.log, "failed.txt"), "w") as f:
            f.write("\n".join(bad) + "\n")
        print("logs in %s/  (failed.txt lists failures; <case>.txt has details, <case>.part the raw output)" % a.log)
        print("rerun only failures, e.g.: python3 check_fm.py --sub %s --only %s" % (a.sub, bad[0]))

if __name__ == "__main__":
    main()
