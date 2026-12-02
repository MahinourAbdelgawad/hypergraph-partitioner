from copy import copy

import numpy as np
from scipy.spatial.distance import pdist, squareform
from sklearn.cluster import AgglomerativeClustering
from sklearn.manifold import TSNE

from modules.fm import FM


def fm_from_start(netlist, start):
    """Initialize FM from a balanced list of sides in cell ID order."""
    if len(start) != len(netlist.cell_names) or any(side not in (0, 1) for side in start):
        raise ValueError("supply one side (0 or 1) per cell")
    candidate = copy(netlist)
    candidate.init_part0 = {cell for cell, side in enumerate(start) if side == 0}
    fm = FM(candidate)
    fm.set_partition(candidate)
    if not fm.is_balanced():
        raise ValueError("starting split violates the FM balance bounds")
    return fm


def preview(netlist, start, steps=5):
    """Return the sides after up to 'steps' legal moves in the first FM pass."""
    if steps < 0:
        raise ValueError("steps must be nonnegative")
    fm = fm_from_start(netlist, start)
    fm.set_buckets()
    for _ in range(steps):
        cell = fm.select_base_cell()
        if cell is None:
            break
        fm.move_cell(cell)
    return fm.cell_parts.copy()


def select_starts(netlist, candidates, rng, clusters=5, steps=5):
    """Return original starts represented by central points of the preview clusters."""
    if not 1 <= clusters <= len(candidates):
        raise ValueError("clusters must be between one and the candidate count")

    samples = [preview(netlist, start, steps) for start in candidates]
    if len(candidates) == clusters:
        return list(candidates)
    if all(sample == samples[0] for sample in samples):
        return [candidates[0]]

    # Hamming distance from scipy is a fraction. The paper counts differing cells.
    distances = squareform(pdist(samples, metric="hamming")) * len(samples[0])
    points = TSNE(
        n_components=2, metric="precomputed", init="random", method="exact",
        perplexity=min(10, len(samples) - 1), learning_rate="auto",
        random_state=rng.randrange(2**32),
    ).fit_transform(distances)
    labels = AgglomerativeClustering(n_clusters=clusters, linkage="ward").fit_predict(points)

    representatives = []
    for label in range(clusters):
        members = np.flatnonzero(labels == label)
        center = points[members].mean(axis=0)
        nearest = np.argmin(np.sum((points[members] - center) ** 2, axis=1))
        representatives.append(candidates[members[nearest]])
    return representatives


def partition(netlist, initial_side, *, rng, candidate_count=50, clusters=5, steps=5):
    """Sample balanced starts, select representatives, and refine them with FM."""
    if candidate_count < 1:
        raise ValueError("candidate_count must be positive")
    candidates = [list(initial_side)]
    template = sorted(initial_side)
    for _ in range(candidate_count - 1):
        candidate = template.copy()
        rng.shuffle(candidate)
        candidates.append(candidate)

    best_cut = float("inf")
    for start in select_starts(netlist, candidates, rng, clusters, steps):
        fm = fm_from_start(netlist, start)
        fm.run()
        if fm.cutset < best_cut:
            best_cut = fm.cutset
            best_side = fm.cell_parts.copy()
        if best_cut == 0:
            break
    return best_side
