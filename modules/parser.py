class Netlist:
    def __init__(self):
        self.cell_names = []  # sorted
        self.net_names = []
        self.net_cells = []
        self.init_part0 = None


def parse_netlist(path):
    cells = []
    nets = []
    init = None

    with open(path) as f:
        for line in f:
            tokens = line.split("#", 1)[0].split()
            if not tokens:
                continue
            key = tokens[0]
            if key == ".cells":
                cells.extend(tokens[1:])
            elif key == ".net":
                if len(tokens) < 2:
                    raise ValueError("net without a name: " + line.strip())
                nets.append((tokens[1], tokens[2:]))
            elif key == ".init":
                if init is None:
                    init = []
                init.extend(tokens[1:])
            else:
                raise ValueError("unknown directive: " + key)

    netlist = Netlist()
    netlist.cell_names = sorted(set(cells))
    ids = {name: i for i, name in enumerate(netlist.cell_names)}

    for net_name, members in nets:
        seen = set()
        net = []
        for m in members:
            if m not in ids:
                raise ValueError("net %s uses unknown cell %s" % (net_name, m))
            if ids[m] not in seen:
                seen.add(ids[m])
                net.append(ids[m])
        netlist.net_names.append(net_name)
        netlist.net_cells.append(net)

    if init is not None:
        for m in init:
            if m not in ids:
                raise ValueError(".init uses unknown cell " + m)
        netlist.init_part0 = set(ids[m] for m in init)

    return netlist


def parse_partition(path, netlist):
    ids = {name: i for i, name in enumerate(netlist.cell_names)}
    side = [None] * len(netlist.cell_names)

    with open(path) as f:
        for line in f:
            tokens = line.split("#", 1)[0].split()
            if not tokens or tokens[0] == "CUT":
                continue
            if tokens[0] == "PART0":
                s = 0
            elif tokens[0] == "PART1":
                s = 1
            else:
                raise ValueError("unexpected line in partition file: " + line.strip())
            for m in tokens[1:]:
                if m not in ids:
                    raise ValueError("partition uses unknown cell " + m)
                side[ids[m]] = s

    if None in side:
        missing = [netlist.cell_names[i] for i, s in enumerate(side) if s is None]
        raise ValueError("cells missing from partition: " + " ".join(missing))

    return side