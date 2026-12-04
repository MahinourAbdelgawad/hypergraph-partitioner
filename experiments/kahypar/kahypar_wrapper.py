"""Bipartition a project netlist with the installed KaHyPar Python binding."""

import os
from pathlib import Path

import kahypar


def partition(netlist, *, seed):
    n = len(netlist.cell_names)
    pins = []
    offsets = [0]
    for net in netlist.net_cells:
        if len(net) >= 2:  # Empty and singleton nets cannot cross a partition.
            pins.extend(net)
            offsets.append(len(pins))

    if not pins:
        return [0] * (n // 2) + [1] * (n - n // 2)

    config = Path(os.environ.get("KAHYPAR_CONFIG", Path(__file__).with_name("km1_kKaHyPar_sea20.ini"))).expanduser()
    if not config.is_file():
        raise FileNotFoundError(f"Set KAHYPAR_CONFIG to an existing KaHyPar INI file (looked for {config}).")

    graph = kahypar.Hypergraph(n, len(offsets) - 1, offsets, pins, 2)
    ctx = kahypar.Context()
    ctx.loadINIconfiguration(str(config))
    ctx.setK(2)
    ctx.setSeed(seed % (2**31))
    ctx.setEpsilon(0.2)
    # Unit cells and two blocks: this cap also enforces the lower size bound.
    max_size = (3 * n + 4) // 5
    ctx.setCustomTargetBlockWeights([max_size, max_size])
    ctx.suppressOutput(True)
    ctx.writePartitionFile(False)
    kahypar.partition(graph, ctx)
    side = [graph.blockID(i) for i in range(n)]
    if any(s not in (0, 1) for s in side) or max(side.count(0), side.count(1)) > max_size:
        raise ValueError("KaHyPar returned an invalid or unbalanced bipartition")
    return side
