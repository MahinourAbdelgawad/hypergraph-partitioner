# top module
from modules.draw import draw_svg
from modules.fm import FM
from modules.parser import parse_netlist, parse_partition
import random
import sys 
from time import monotonic

USE_INIT = True

def format_output(fm):
    part0, part1 = fm.get_partitions()
    return "CUT %d\nPART0 %s\nPART1 %s\n" % (fm.cutset, " ".join(part0), " ".join(part1))


def setup_fm(path, use_init = True):
    netlist = parse_netlist(path)

    # if netlist.init_part0 is None:
    #     sys.exit("no .init line in " + path)

    # part = [0 if c in netlist.init_part0 else 1 for c in range(len(netlist.cell_names))]

    fm = FM(netlist)
    # fm.set_partition(part)
    fm.set_partition(netlist, use_init)

    return fm

        
def run_pass(path):
    fm = setup_fm(path)
    fm.run_pass()

    sys.stdout.write(format_output(fm))


def run_part(path, starts=50): 
    # random.seed()
    deadline = monotonic() + 115 
    fm = setup_fm(path)

    best_cut = fm.cutset
    best_output = format_output(fm)

    if fm.has_initial_partition == True:
        fm.set_partition(fm.netlist, use_init = USE_INIT)
        fm.run()
        best_cut = fm.cutset
        best_output = format_output(fm)

    #try several different starting partitions (if not given) and return the best cut
    else:
        for start in range(starts):
            if monotonic() >= deadline or best_cut == 0:
                break 

            if start > 0:
                fm.set_partition(fm.netlist, use_init = False)

            fm.run(deadline=deadline)

            if fm.cutset < best_cut:
                best_cut = fm.cutset
                best_output = format_output(fm)

    sys.stdout.write(best_output)


def run_draw(netlist_path, partition_path):
    netlist = parse_netlist(netlist_path)

    part = parse_partition(partition_path, netlist)

    sys.stdout.write(draw_svg(netlist, part))

def main(argv):
    if len(argv) == 2 and argv[0] == "pass":
        run_pass(argv[1])
    elif len(argv) == 2 and argv[0] == "part":
        global USE_INIT 
        USE_INIT = False # full partitioner, ignoring any .init (full cases)
        run_part(argv[1])
    elif len(argv) == 3 and argv[0] == "draw":
        run_draw(argv[1], argv[2])
    else:
        sys.stderr.write("usage: run.py pass FILE | part FILE | draw FILE PARTITION\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))