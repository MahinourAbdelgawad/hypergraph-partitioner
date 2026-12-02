#!/usr/bin/env python3
"""Generate synthetic cases based on the three hidden FM input descriptions."""

import argparse
import json
import random
from pathlib import Path

import gen_tests as suite


def build():
    styles = ("num", "mixed", "inst")

    # Small cases can be scored against the exact balanced optimum.
    for variant in range(6):
        seed = 16000 + variant
        rng = random.Random(seed)
        style = styles[variant % len(styles)]
        for density in (12, 24, 48):
            nets = [rng.sample(range(16), rng.randint(3, 6)) for _ in range(density)]
            suite.small_exact(
                f"m16_random_{density}_{variant}", 16, nets,
                f"{density} random multi-pin nets", seed, style=style,
                fmt="stress" if variant == 0 else "plain",
            )
        nets = [
            [cell, cell + 1, cell + 2]
            for start, end in ((0, 8), (8, 16))
            for cell in range(start, end - 2)
        ]
        for _ in range(variant):
            nets.append(rng.sample(range(8), 3) + rng.sample(range(8, 16), 3))
        suite.small_exact(
            f"m16_bridge_{variant}", 16, nets,
            f"Two clusters joined by {variant} six-pin nets", seed, style=style,
        )

    # Each pair's natural split exceeds the legal 22–33 cells per side.
    for skew, sizes in enumerate(([34, 21], [37, 18], [42, 13], [47, 8], [52, 3])):
        for variant, bridges in enumerate((2, 10, 24)):
            suite.clusters(
                f"m55_skew{sizes[0]}_bridges{bridges}", sizes,
                f"Natural split {sizes[0]}/{sizes[1]}, {bridges} bridge nets",
                55000 + 10 * skew + variant, density=1.0 + 0.5 * variant,
                inter=bridges, maxpin=6, style=styles[variant],
            )

    # Vary how many clusters FM must group, and how noisy those groups are.
    families = {
        "pair": ([100, 100], (1, 12, 60)),
        "near_limit": ([120, 80], (4, 24, 80)),
        "skew": ([135, 65], (4, 24, 80)),
        "uneven": ([63, 57, 41, 39], (8, 40, 100)),
        "eight": ([25] * 8, (16, 50, 100)),
        "ten": ([20] * 10, (16, 50, 100)),
    }
    for family, (label, (sizes, bridge_counts)) in enumerate(families.items()):
        for variant, bridges in enumerate(bridge_counts):
            for sample in range(2):
                suite.clusters(
                    f"m200_{label}_bridges{bridges}_{sample}", sizes,
                    f"Six-pin maximum, cluster sizes {sizes}, {bridges} bridge nets",
                    200000 + 100 * family + 10 * variant + sample,
                    density=1.0 + 0.5 * sample, inter=bridges,
                    maxpin=6, style=styles[(variant + sample) % len(styles)],
                )

    # Even with no planted structure, a known balanced split gives a valid
    # comparison cut and the ring backbone keeps every cell connected.
    for variant, extra_nets in enumerate((100, 300, 600)):
        rng = random.Random(201000 + variant)
        nets = [[cell, (cell + 1) % 200] for cell in range(200)]
        nets.extend(rng.sample(range(200), rng.randint(3, 6)) for _ in range(extra_nets))
        bound = suite.cut_of(nets, [0] * 100 + [1] * 100)
        suite.emit(
            f"m200_unstructured_{extra_nets}", 200, nets,
            suite.make_names(200, styles[variant], rng), bound, "known",
            "Ring with random multi-pin nets; bound from a feasible 100/100 split", rng,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "outdir", nargs="?", type=Path,
        default=Path(__file__).resolve().parent / "hidden_style",
    )
    args = parser.parse_args()
    build()
    args.outdir.mkdir(parents=True, exist_ok=True)
    bounds = {}
    for name, netlist, metadata in suite.CASES:
        (args.outdir / f"{name}.txt").write_text(netlist, encoding="utf-8")
        bounds[name] = metadata
    (args.outdir / "bounds.json").write_text(
        json.dumps(bounds, indent=2, sort_keys=True) + "\n", encoding="utf-8",
    )
    print(f"Wrote {len(bounds)} cases to {args.outdir}")


if __name__ == "__main__":
    main()
