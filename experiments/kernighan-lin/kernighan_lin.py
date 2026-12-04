from itertools import combinations


def clique_graph(netlist):
    """Build undirected adjacency maps, adding one unit per pair per net."""
    graph = [{} for _ in netlist.cell_names]
    for pins in netlist.net_cells:
        for a, b in combinations(pins, 2):
            graph[a][b] = graph[a].get(b, 0) + 1
            graph[b][a] = graph[a][b]
    return graph


def _best_prefix(graph, side):
    """Find the shortest sequence of disjoint swaps with maximum positive gain."""
    left = [cell for cell, part in enumerate(side) if part == 0]
    right = [cell for cell, part in enumerate(side) if part == 1]
    # D is the external edge weight minus the internal edge weight.
    differences = [
        sum(weight if side[cell] != side[neighbor] else -weight
            for neighbor, weight in neighbors.items())
        for cell, neighbors in enumerate(graph)
    ]

    swaps = []
    cumulative_gain = best_gain = best_length = 0
    while left and right:
        # Scan in cell ID order and keep the first pair on equal gains.
        best_pair_gain = float('-inf')
        for a in left:
            for b in right:
                gain = differences[a] + differences[b] - 2 * graph[a].get(b, 0)
                if gain > best_pair_gain:
                    best_pair_gain, pair = gain, (a, b)

        a, b = pair
        left.remove(a)
        right.remove(b)
        swaps.append(pair)
        cumulative_gain += best_pair_gain
        if cumulative_gain > best_gain:
            best_gain = cumulative_gain
            best_length = len(swaps)

        # Account for the tentative swap in the D values of unlocked cells.
        edges_a, edges_b = graph[a], graph[b]
        for cell in left:
            differences[cell] += 2 * (edges_a.get(cell, 0) - edges_b.get(cell, 0))
        for cell in right:
            differences[cell] += 2 * (edges_b.get(cell, 0) - edges_a.get(cell, 0))

    return swaps[:best_length]


def partition(netlist, initial_side):
    """Refine a balanced 0/1 assignment and return a new list in cell ID order.

    The caller chooses the initial partition. Pair swaps preserve its side sizes.
    """
    side = list(initial_side)
    if len(side) != len(netlist.cell_names) or any(part not in (0, 1) for part in side):
        raise ValueError('initial_side must contain one 0 or 1 per cell')

    graph = clique_graph(netlist)
    swaps = _best_prefix(graph, side)
    while swaps:
        for a, b in swaps:
            side[a], side[b] = side[b], side[a]
        swaps = _best_prefix(graph, side)
    return side
