#!/usr/bin/env python3
"""Generate legal partition output files from a netlist for draw testing."""

import argparse
from pathlib import Path

from modules import parser as parser_mod


def compute_cut(netlist, side):
    cut = 0
    for cells in netlist.net_cells:
        has0 = any(side[cid] == 0 for cid in cells)
        has1 = any(side[cid] == 1 for cid in cells)
        if has0 and has1:
            cut += 1
    return cut


def build_side(n: int, strategy: str):
    if strategy == "alternating":
        return [i % 2 for i in range(n)]

    # Balanced-first strategy: first half PART0, second half PART1.
    part0_count = n // 2
    return [0] * part0_count + [1] * (n - part0_count)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--netlist", required=True, help="Path to .cells/.net input file")
    ap.add_argument("--out", required=True, help="Path to output partition file")
    ap.add_argument(
        "--strategy",
        choices=["balanced", "alternating"],
        default="balanced",
        help="Partition construction strategy",
    )
    args = ap.parse_args()

    netlist = parser_mod.parse_netlist(args.netlist)
    side = build_side(len(netlist.cell_names), args.strategy)
    cut = compute_cut(netlist, side)

    part0 = sorted(
        netlist.cell_names[i] for i, s in enumerate(side) if s == 0
    )
    part1 = sorted(
        netlist.cell_names[i] for i, s in enumerate(side) if s == 1
    )

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "\n".join(
            [
                f"CUT {cut}",
                "PART0 " + " ".join(part0),
                "PART1 " + " ".join(part1),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
